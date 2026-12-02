"""Development-only category ABSA, with independent Gold projection and scoring."""

import argparse
from collections import Counter
import importlib.metadata
import json
import os
from pathlib import Path
import re
import sys

from .absa_baseline import label_scores
from .absa_baseline_run import (
    CLAUSES, HYPOTHESES, NEGATIVE, NEGATOR, POSITIVE, REQUEST, RULES, SENTIMENTS,
    SPLIT_SHA, aspect_query, file_sha, sha, text_parts, write_private,
)
from .absa_localization_mapping import development, local_scorer


SCHEMA = "apple-absa-category-prediction/v1"
IDENTITY = ("source", "source_application_id", "source_review_id",
            "review_id", "version_id", "version_number")
CATEGORIES = tuple(HYPOTHESES)
PAIR_LABELS = tuple((a, s) for a in CATEGORIES for s in SENTIMENTS)
GRID = (0.35, 0.50, 0.65, 0.80, 0.90)
# Only category-specific textual support qualifies; mixed is not implemented.
HINTS = {
    "positive": "expresses a favorable judgment or beneficial outcome about",
    "negative": "expresses an unfavorable judgment or adverse outcome about",
    "neutral": "makes a factual mention or unevaluated request about",
    "unclear": "makes an evaluation whose direction is indeterminate about",
}
CATEGORY_RULES = tuple((a, re.compile(pattern, re.I)) for a, _, pattern in RULES)


def ordered(values, order):
    values = set(values)
    if values - set(order):
        raise ValueError("Label outside frozen vocabulary")
    return [v for v in order if v in values]


def judge(aspect, labels):
    values = ordered(labels, SENTIMENTS)
    return dict(aspect=aspect, sentiment_status="classified" if values else "abstained",
                sentiments=values)


def validate_prediction(value, parent):
    fields = {*IDENTITY, "schema_version", "run_id", "prediction_status", "aspects"}
    if set(value) != fields or value["schema_version"] != SCHEMA:
        raise ValueError("Unexpected category prediction schema")
    if any(not isinstance(value[k], str) or not value[k].strip() or value[k] != parent[k]
           for k in IDENTITY):
        raise ValueError("Category prediction parent mismatch")
    if value["source"] != "apple_app_store" or any(
        not re.fullmatch(r"[1-9][0-9]*", value[k]) for k in ("review_id", "version_id", "version_number")
    ):
        raise ValueError("Invalid source or version reference")
    if not isinstance(value["run_id"], str) or not value["run_id"].strip():
        raise ValueError("Missing model/configuration run reference")
    status, aspects = value["prediction_status"], value["aspects"]
    if (status not in ("completed", "language_out_of_scope", "failed")
            or not isinstance(aspects, list) or (status != "completed" and aspects)):
        raise ValueError("Invalid category prediction status")
    if any(not isinstance(row, dict) or set(row) != {"aspect", "sentiment_status", "sentiments"}
           or not isinstance(row["sentiments"], list)
           or row != judge(row["aspect"], row["sentiments"]) for row in aspects):
        raise ValueError("Invalid sentiment decision")
    labels = [row["aspect"] for row in aspects]
    if ordered(labels, CATEGORIES) != labels:
        raise ValueError("Duplicate or unordered categories")


def prediction(parent, run_id, aspects=(), status="completed"):
    value = dict({k: parent[k] for k in IDENTITY}, schema_version=SCHEMA, run_id=run_id,
                 prediction_status=status, aspects=list(aspects))
    validate_prediction(value, parent)
    return value


def project_gold(parent, annotation):
    if any(parent[k] != annotation[k] for k in IDENTITY):
        raise ValueError("Gold parent mismatch")
    if annotation["workflow_status"] != "complete":
        raise ValueError("Unfinished Gold record")
    if annotation["annotation_status"] == "language_out_of_scope":
        if annotation["aspects"]:
            raise ValueError("Out-of-scope Gold must not have aspects")
        return None
    if annotation["language"].split("-")[0] != "en":
        raise ValueError("Expected an English Gold record")
    groups = {}
    for entry in annotation["aspects"]:
        ordered([entry["aspect"]], CATEGORIES)
        ordered([entry["sentiment"]], SENTIMENTS)
        groups.setdefault(entry["aspect"], set()).add(entry["sentiment"])
    return groups, len(annotation["aspects"]) - sum(map(len, groups.values()))


def category_queries(aspect):
    return {label: f"The reviewer {cue} {HYPOTHESES[aspect]}."
            for label, cue in HINTS.items()}


def lexical(text):
    """Use existing anchors per clause without emitting or requiring targets."""
    groups = {}
    for clause in CLAUSES.split(text):
        aspects = {a for a, regex in CATEGORY_RULES if regex.search(clause)}
        for aspect in aspects:
            groups.setdefault(aspect, set())
        # Do not spray the same sentiment across multiple categories in one clause.
        if len(aspects) != 1:
            continue
        labels = groups[next(iter(aspects))]
        found = set()
        for label, pattern, opposite in (("positive", POSITIVE, "negative"),
                                          ("negative", NEGATIVE, "positive")):
            for match in pattern.finditer(clause):
                found.add(opposite if NEGATOR.search(clause[:match.start()]) else label)
        labels.update(found or ({"neutral"} if REQUEST.search(clause) else set()))
    return groups


def sentiment_nli(text, aspect, scores, cutoff):
    passed = {s for s, h in category_queries(aspect).items() if scores[text, h] >= cutoff}
    # Explicit indeterminacy is distinct from low confidence or opposing opinions.
    if len(passed) > 1:
        passed.discard("unclear")
    return passed


def infer(texts, oracle_aspects, nli, aspect_cutoff):
    gates = nli.scores((text, aspect_query(a)) for text in texts for a in CATEGORIES)
    detected = [ordered((a for a in CATEGORIES if gates[text, aspect_query(a)] >= aspect_cutoff),
                        CATEGORIES) for text in texts]
    # Oracle categories initiate independent diagnostic calls; no labels or target text enter.
    queries = [(text, h) for text, detected_aspects, supplied in zip(
        texts, detected, oracle_aspects, strict=True)
               for a in ordered(set(detected_aspects) | set(supplied), CATEGORIES)
               for h in category_queries(a).values()]
    return detected, gates, nli.scores(queries)


def grouped_predictions(sources, texts, oracle_aspects, method, run_id, inferred, cutoff):
    detected, _, scores = inferred
    output = []
    for i, (source, text, supplied) in enumerate(zip(sources, texts, oracle_aspects, strict=True)):
        if method == "lexical":
            values = lexical(text)
            categories = ordered(values, CATEGORIES)
            sentiment = lambda a: values.get(a, set())
        else:
            categories = detected[i]
            sentiment = lambda a: sentiment_nli(text, a, scores, cutoff)
        # Use the same head in both branches and never use oracle results to add categories.
        output.append(dict(joint=prediction(source, run_id, [judge(a, sentiment(a)) for a in categories]),
                           oracle=[judge(a, sentiment(a)) for a in ordered(supplied, CATEGORIES)]))
    return output


def score(golds, outputs):
    a, b, c = [], [], []
    b_slices = {"singleton": [], "multi_sentiment": []}
    c_slices = {"multi_category": [], "heterogeneous": [], "same_category_opposed": []}
    errors = Counter(missing_categories=0, extra_categories=0, missed_pairs_on_missing_categories=0,
                     spurious_pairs_on_extra_categories=0, missed_sentiments_on_detected=0,
                     spurious_sentiments_on_detected=0, abstained_gold_categories=0,
                     missed_sentiments_due_to_abstention=0, detected_categories=0,
                     abstained_detected_categories=0, oracle_abstentions=0)
    details = Counter()
    for g, output in zip(golds, outputs, strict=True):
        row = output["joint"]
        if g is None:
            if row["prediction_status"] != "language_out_of_scope":
                raise ValueError("Invalid status for out-of-scope review")
            continue
        if row["prediction_status"] != "completed":
            raise ValueError("Cannot score incomplete prediction as a completed review")
        p = {e["aspect"]: set(e["sentiments"]) for e in row["aspects"]}
        o = {e["aspect"]: set(e["sentiments"]) for e in output["oracle"]}
        if o.keys() != g.keys():
            raise ValueError("Incomplete oracle category coverage")
        a.append((set(g), set(p)))
        for aspect, sentiments in g.items():
            pair = (sentiments, o[aspect])
            b.append(pair)
            b_slices["singleton" if len(sentiments)==1 else "multi_sentiment"].append(pair)
            errors["oracle_abstentions"] += not o[aspect]
        pair = ({(k,s) for k,vs in g.items() for s in vs}, {(k,s) for k,vs in p.items() for s in vs})
        c.append(pair)
        if len(g)>1:
            c_slices["multi_category"].append(pair)
        if len(set().union(*g.values()))>1:
            c_slices["heterogeneous"].append(pair)
        if any({"positive","negative"} <= v for v in g.values()):
            c_slices["same_category_opposed"].append(pair)
        missing, extra, shared = g.keys()-p.keys(), p.keys()-g.keys(), g.keys()&p.keys()
        errors.update(missing_categories=len(missing), extra_categories=len(extra),
                      missed_pairs_on_missing_categories=sum(len(g[k]) for k in missing),
                      spurious_pairs_on_extra_categories=sum(len(p[k]) for k in extra),
                      missed_sentiments_on_detected=sum(len(g[k]-p[k]) for k in shared),
                      spurious_sentiments_on_detected=sum(len(p[k]-g[k]) for k in shared),
                      abstained_gold_categories=sum(not p[k] for k in shared),
                      missed_sentiments_due_to_abstention=sum(len(g[k]) for k in shared if not p[k]),
                      detected_categories=len(p), abstained_detected_categories=sum(not v for v in p.values()))
        details.update(f"missing category: {k}" for k in missing)
        details.update(f"extra category: {k}" for k in extra)
        details.update(f"missed on detected: {k}/{s}" for k in shared for s in g[k]-p[k])
        details.update(f"spurious on detected: {k}/{s}" for k in shared for s in p[k]-g[k])
    oracle = label_scores(b, SENTIMENTS)
    oracle.pop("zero_aspect")
    oracle["abstention_rate"] = errors["oracle_abstentions"]/len(b) if b else None
    def slices(groups, vocabulary):
        output = {}
        for name, pairs in groups.items():
            scored = label_scores(pairs, vocabulary)
            output[name] = {k: scored[k] for k in ("examples","micro","macro_supported","exact_match")}
            output[name]["reference_labels"] = sum(len(g) for g, _ in pairs)
        return output
    joint = label_scores(c, PAIR_LABELS)
    joint.pop("zero_aspect")
    joint["by_label"] = {a+"/"+s: v for (a,s),v in joint["by_label"].items()}
    return dict(aspect=label_scores(a,CATEGORIES), oracle=oracle, joint=joint,
                oracle_slices=slices(b_slices,SENTIMENTS), joint_slices=slices(c_slices,PAIR_LABELS),
                errors=dict(errors), error_detail=dict(details))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", required=True, type=Path)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--device", choices=("cpu","cuda"), default="cpu")
    args = parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false",
                      CUBLAS_WORKSPACE_CONFIG=":4096:8")
    root = args.private_root.resolve(strict=True)
    if root.stat().st_mode & 0o077 or any((p/".git").exists() for p in (root,*root.parents)):
        raise ValueError("Expected owner-only storage outside Git")
    out = root/"absa-category-v1"
    if out.exists():
        raise ValueError("Category V1 output already exists")
    baseline = root/"absa-baseline-v1"
    prior_config = baseline/"configuration.json"
    old = json.loads(prior_config.read_bytes())
    binding = old["binding"]
    if (binding["python"]!=sys.version
            or any(file_sha(args.model_dir/k)!=v for k,v in binding["artifacts"].items())
            or any(importlib.metadata.version(k)!=v for k,v in binding["dependencies"].items())
            or any(file_sha(Path(__file__).with_name(k))!=v for k,v in binding["code"].items())):
        raise ValueError("Frozen inference binding differs")
    rows = development(root)
    sources = [s for s,_ in rows]
    texts = [text_parts(s) for s in sources]
    projections = [project_gold(s,g) for s,g in rows]
    golds = [g for g,_ in projections]
    oracle_aspects = [set(g) for g in golds]
    ledger = [e for e in json.loads((root/"absa-baseline-split-v1.json").read_bytes())["entries"]
              if e["partition"]=="development"]
    if (len(ledger),sum(e["english_eligible"] for e in ledger))!=(64,61):
        raise ValueError("Development coverage ledger differs")
    nli = local_scorer(args.model_dir,args.device)
    runtime = dict(device=args.device,torch_build=nli.torch.__version__)
    if args.device=="cuda":
        runtime.update(gpu=nli.torch.cuda.get_device_name(),cuda=nli.torch.version.cuda,
                       tf32=False,cublas_workspace_config=os.environ["CUBLAS_WORKSPACE_CONFIG"])
    detector = old["thresholds"]["aspect_cutoff"]
    first = infer(texts,oracle_aspects,nli,detector)
    # Threshold selection uses B only; exact-set accuracy and higher threshold break ties.
    trials = {}
    for cutoff in GRID:
        trials[cutoff] = score(golds,grouped_predictions(
            sources,texts,oracle_aspects,"nli","development-grid",first,cutoff))["oracle"]
    cutoff = max(GRID,key=lambda x:(trials[x]["macro_supported"]["f1"],trials[x]["exact_match"],x))
    config = dict(schema_version=SCHEMA,binding=binding,runtime=runtime,
                  split_sha256=SPLIT_SHA,gold_sha256=file_sha(root/"adjudication-v1/gold-v1/annotations.json"),
                  source_sha256=file_sha(root/"sample-private.json"),previous_config_sha256=file_sha(prior_config),
                  code={name:file_sha(Path(__file__).with_name(name)) for name in (
                      "absa_category_v1.py","absa_localization_mapping.py","absa_baseline_run.py","absa_baseline.py")},
                  aspect_cutoff=detector,sentiment_cutoff=cutoff,grid=GRID,
                  selection="Oracle supported macro-F1, then exact set accuracy, then higher cutoff")
    run_id = sha(json.dumps(config,sort_keys=True,separators=(",",":")).encode())
    def outputs(inferred):
        return {method:grouped_predictions(sources,texts,oracle_aspects,method,run_id,inferred,cutoff)
                for method in ("lexical","nli")}
    predictions = outputs(first)
    second = infer(texts,oracle_aspects,nli,detector)
    if first!=second or predictions!=outputs(second):
        raise ValueError("Development replay differed")
    result = {method:score(golds,output) for method,output in predictions.items()}
    pairs = Counter(s for g in golds for sentiments in g.values() for s in sentiments)
    support = dict(reviews=len(rows),categories=sum(map(len,golds)),pairs=sum(pairs.values()),
                   sentiments=dict(pairs),collapsed=sum(n for _,n in projections),
                   zero_aspect=sum(not g for g in golds))
    out.mkdir(mode=0o700)
    for method, output in predictions.items():
        write_private(out/(method+"-predictions.json"),[row["joint"] for row in output])
    write_private(out/"oracle-private.json",{m:[row["oracle"] for row in p] for m,p in predictions.items()})
    write_private(out/"coverage-private.json",ledger)
    write_private(out/"metrics.json",dict(support=support,methods=result,threshold_trials=trials))
    write_private(out/"manifest.json",dict(run_id=run_id,configuration=config,replay_equal=True,
                  output_sha256={p.name:file_sha(p) for p in sorted(out.iterdir())}))
    print(json.dumps(dict(support=support,cutoff=cutoff,run_id=run_id,
                          manifest_sha256=file_sha(out/"manifest.json"),
                          queries=[len(first[1]),len(first[2])]),indent=2))


if __name__=="__main__":
    main()
