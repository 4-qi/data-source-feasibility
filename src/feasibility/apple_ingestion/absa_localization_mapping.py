"""Development-only source localization and canonical mapping study."""

import argparse
from collections import Counter
import importlib.metadata
import json
import mmap
import os
from pathlib import Path
import re
import sys
import time
import unicodedata

from .absa_baseline import prf, target_key, tuple_scores
from .absa_baseline_run import (
    HYPOTHESES, LocalNLI, NEGATIVE, POSITIVE, REQUEST, SPLIT_SHA,
    file_sha, polarity, sentiment_queries, text_parts, write_private,
)
from .absa_target_study import segments


VERSION = "apple-absa-localization-mapping/v1"
BUDGET = 3
STRUCTURE = re.compile(rb'"(?:\\.|[^"\\])*"|[{}\[\]]', re.S)
WORD = re.compile(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*")
BREAK = set("""a an the this that it they i you we he she my our their your its of
to for with on at from in by and or but as than if when after before then not
no very really always never can could would should will do does did is are was
were be been being have has had get got make made use used using work works
worked want need find found add adding new old another also so all just more
less only too much many here there me us them what how which who out up down
doesn't don't didn't isn't wasn't can't won't couldn't wouldn't isn't aren't
update updates updated disappear disappears failed fails arrive arrives""".split())
SOFTWARE = {"functionality", "usability", "reliability", "performance"}
DOMAINS = {
    "app": r"\b(?:app|software|screen|interface|menus?|sync(?:ing)?|crashes?|settings)\b",
    "learning": r"\b(?:learn\w*|lessons?|exercises?|practice|courses?)\b",
    "product": r"\b(?:sizes?|sizing|materials?|physical product|workmanship)\b",
    "marketplace": r"\b(?:seller\w*|listing\w*|marketplace|product (?:photo|image)\w*)\b",
    "transport": r"\b(?:ride\w*|driver\w*|car|vehicle\w*|fare\w*|pickup)\b",
    "transaction": r"\b(?:refund\w*|subscription\w*|payment\w*|order\w*|fee\w*|delivery|booking)\b",
}
MAPPINGS = (
    ("reliability", "app", "shared list synchronization",
     (r"\bshared\b", r"\blists?\b", r"\b(?:sync\w*|updat\w*)\b"),
     r"\b(?:shared|lists?|sync\w*)\b"),
    ("usability", "app", "order history navigation",
     (r"\borders?\b", r"\b(?:history|previous|past)\b", r"\b(?:find|locat\w*|navigat\w*|access)\b"),
     r"\b(?:history|orders?)\b"),
    ("pricing", "transport", "ride affordability",
     (r"\b(?:ride\w*|fares?)\b", r"\b(?:cost\w*|prices?|fares?|expensive|cheap\w*|afford\w*)\b"),
     r"\b(?:ride\w*|fare\w*|cost\w*|prices?)\b"),
)


def selected_json(path, indices):
    """Decode selected records only; skip other top-level objects structurally."""
    with path.open("rb") as file, mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ) as raw:
        yield from selected_objects(raw,indices)


def selected_objects(raw, indices):
    first = re.compile(rb"\s*\[").match(raw)
    if first is None:
        raise ValueError("Expected JSON array")
    depth, index, start = 0, 0, None
    for match in STRUCTURE.finditer(raw):
        token = match[0]
        if token in (b"{", b"["):
            if depth == 1:
                if token != b"{":
                    raise ValueError("Expected object entries")
                start = match.start()
            depth += 1
        elif token in (b"}", b"]"):
            depth -= 1
            if depth == 1:
                if token != b"}" or start is None:
                    raise ValueError("Unexpected object boundary")
                if index in indices:
                    yield index, json.loads(raw[start:match.end()])
                start = None
                index += 1
    if depth or indices - set(range(index)):
        raise ValueError("Missing selected object or incomplete array")


def development(root):
    split = root / "absa-baseline-split-v1.json"
    if file_sha(split) != SPLIT_SHA:
        raise ValueError("Frozen split digest differs")
    manifest = json.loads((root / "manifest-private.json").read_bytes())
    entries = json.loads(split.read_bytes())
    eligible = {(e["source_application_id"],e["review_id"],e["version_id"])
                for e in entries["entries"] if e["partition"] == "development" and e["english_eligible"]}
    order = [tuple(key) for key in manifest["review_version_keys"]]
    selected = {i for i,key in enumerate(order) if key in eligible}
    source = root / "sample-private.json"
    gold = root / "adjudication-v1/gold-v1/annotations.json"
    if (len(selected) != 61 or len(eligible) != 61 or file_sha(source) != manifest["sample_sha256"]
            or file_sha(gold) != entries["gold_annotations_sha256"]):
        raise ValueError("Development input binding differs")
    def key(row):
        return tuple(row[k] for k in ("source_application_id", "review_id", "version_id"))
    rows = []
    for (i,s),(j,g) in zip(selected_json(source,selected),selected_json(gold,selected),strict=True):
        if i != j or key(s) != order[i] or key(g) != order[i] or s["source_review_id"] != g["source_review_id"]:
            raise ValueError("Development record version differs")
        rows.append((s,g))
    return rows


def phrases(source):
    """Shallow content chunks with exact Unicode source offsets."""
    found = []
    for field in ("title","body"):
        for offset, clause in segments(source[field] or ""):
            words = list(WORD.finditer(clause))
            cues = [m.start() for pattern in (POSITIVE,NEGATIVE,REQUEST) for m in pattern.finditer(clause)]
            unit = []
            def emit():
                if not unit:
                    return
                start,end = unit[0].start(),unit[-1].end()
                phrase = clause[start:end]
                found.append(dict(field=field,start=offset+start,end=offset+end,phrase=phrase,
                                  context=clause.strip(),words=len(unit),
                                  cue_distance=min((abs(start-x) for x in cues),default=999)))
                unit.clear()
            for word in words:
                token = word[0].casefold().replace("’","'")
                if unit and not clause[unit[-1].end():word.start()].isspace():
                    emit()
                if token in BREAK or POSITIVE.fullmatch(token) or NEGATIVE.fullmatch(token):
                    emit()
                else:
                    unit.append(word)
                    if len(unit) == 4:
                        emit()
            emit()
    return found


def hypothesis(phrase, aspect):
    return (f"The reviewer discusses {HYPOTHESES[aspect]} specifically in relation to "
            f"{json.dumps(phrase,ensure_ascii=False)}.")


def assign_domain(aspect, phrase, context):
    if aspect in SOFTWARE:
        # Software category alone does not establish a software cause.
        return "app" if aspect in {"usability","functionality"} or re.search(
            DOMAINS["app"],f"{phrase} {context}",re.I) else "unclear"
    allowed = {
        "pricing": {"transport","transaction"}, "fulfillment": {"transport","transaction"},
        "quality": {"product","marketplace","learning"},
        "personnel_service": {"transport","marketplace"},
        "customer_support": {"transport","transaction","marketplace"},
        "privacy": {"app","transaction","marketplace"},
    }.get(aspect, set())
    for text in (phrase,context):
        matches = [d for d,p in DOMAINS.items() if d in allowed and re.search(p,text,re.I)]
        if matches:
            return matches[0] if len(matches)==1 else "unclear"
    return "unclear"


def normalize(phrase):
    return " ".join(unicodedata.normalize("NFC",phrase.casefold()).split())


def map_target(row):
    if row["aspect"] is None or row["target_domain"] == "unclear":
        return dict(canonical=None,confidence="abstained",rationale="Unresolved aspect or target domain")
    possible = [concept for a,d,concept,patterns,anchor in MAPPINGS
                if (a,d)==(row["aspect"],row["target_domain"])
                and re.search(anchor,row["phrase"],re.I)
                and all(re.search(p,row["context"],re.I) for p in patterns)]
    if len(possible)==1:
        return dict(canonical=possible[0],confidence="rule_supported",rationale="One scoped concept; all context cues passed")
    return dict(canonical=None,confidence="abstained",
                rationale="Competing scoped concepts" if possible else "No scoped mapping rule")


def run(sources, category_sets, nli, cutoffs):
    pools = [phrases(s) for s in sources]
    tests = [(e["context"],hypothesis(e["phrase"],a)) for pool in pools for e in pool
             for a in HYPOTHESES if a not in {"other","unclear"}]
    scores = nli.scores(tests)
    methods = {"linguistic": [], "context": [], "conditioned": []}
    for pool,categories in zip(pools,category_sets,strict=True):
        ranked = []
        for e in pool:
            values = {a:scores[e["context"],hypothesis(e["phrase"],a)]
                      for a in HYPOTHESES if a not in {"other","unclear"}}
            def label(allowed):
                options = sorted(((-v,a) for a,v in values.items() if a in allowed))
                if not options or -options[0][0] < cutoffs["aspect_cutoff"]:
                    return dict(e,aspect=None,target_domain="unclear",aspect_score=None)
                v,a = options[0]
                if len(options)>1 and options[1][0]-v < 0.05:
                    return dict(e,aspect=None,target_domain="unclear",aspect_score=-v)
                return dict(e,aspect=a,target_domain=assign_domain(a,e["phrase"],e["context"]),aspect_score=-v)
            ranked.append((label(values),label(categories)))
        def source_order(e):
            return e["field"]!="title",e["start"]
        methods["linguistic"].append(sorted((a for a,_ in ranked),
                                           key=lambda e:(-e["words"],*source_order(e)))[:BUDGET])
        methods["context"].append(sorted((a for a,_ in ranked),
                                        key=lambda e:(e["cue_distance"],-e["words"],*source_order(e)))[:BUDGET])
        methods["conditioned"].append(sorted((b for _,b in ranked if b["aspect"] is not None),
                                            key=lambda e:(-e["aspect_score"],e["cue_distance"],*source_order(e)))[:BUDGET])
    queries = []
    texts = [text_parts(s) for s in sources]
    for selected in methods.values():
        for text,group in zip(texts,selected,strict=True):
            for e in group:
                if e["aspect"] is not None:
                    queries.extend((text,h) for h in sentiment_queries(dict(e,target=e["phrase"])))
    sentiments = nli.scores(queries)
    for selected in methods.values():
        for text,group in zip(texts,selected,strict=True):
            for e in group:
                e["normalized"] = normalize(e["phrase"])
                e["mapping"] = map_target(e)
                e["sentiment"] = (polarity([sentiments[text,h] for h in sentiment_queries(dict(e,target=e["phrase"]))],
                                           cutoffs["sentiment_cutoff"]) if e["aspect"] else None)
    return pools,methods,scores,sentiments


def proxy_stats(gold, candidates):
    def overlaps(entry, mention):
        return any(span["field"]==mention["field"] and span["start"]<mention["end"]
                   and mention["start"]<span["end"] for span in entry["evidence"])
    neighbors = [[j for j,g in enumerate(gold) if overlaps(g,e)] for e in candidates]
    assigned = {}
    def claim(i,visited):
        for j in neighbors[i]:
            if j not in visited:
                visited.add(j)
                if j not in assigned or claim(assigned[j],visited):
                    assigned[j] = i
                    return True
        return False
    for i in range(len(candidates)):
        claim(i,set())
    result = Counter(candidates=len(candidates), denominator=len(gold),
                     overlap=sum(bool(n) for n in neighbors), unique_count=len(assigned),
                     union=len(set(j for n in neighbors for j in n)),
                     no_overlap=sum(not n for n in neighbors), ambiguous_overlap=sum(len(n)>1 for n in neighbors))
    if len(gold)>1:
        result.update(multi_reviews=1,multi_complete=int(len(assigned)==len(gold)),multi_entries=len(gold),
                      multi_matched=len(assigned))
    conflicts = Counter()
    for e,ns in zip(candidates,neighbors,strict=True):
        if len(ns)!=1:
            continue
        g = gold[ns[0]]
        result["association_eligible"] += 1
        result["category_correct"] += e.get("aspect")==g["aspect"]
        result["domain_correct"] += e.get("target_domain")==g["target_domain"]
        result["both_correct"] += (e.get("aspect"),e.get("target_domain"))==(g["aspect"],g["target_domain"])
        if e.get("aspect") and e["aspect"]!=g["aspect"]:
            conflicts[f"{g['aspect']} -> {e['aspect']}"] += 1
        elif not e.get("aspect"):
            result["category_abstained"] += 1
    return result,conflicts


def evaluate(rows, selected):
    overlap, conflicts = Counter(),Counter()
    strict, counts = {}, Counter()
    for (_,g),group in zip(rows,selected,strict=True):
        stats,errors = proxy_stats(g["aspects"],group)
        overlap.update(stats)
        conflicts.update(errors)
    for method in ("normalization","scoped_rules"):
        pairs = []
        total = Counter()
        for (_,g),group in zip(rows,selected,strict=True):
            predictions = {}
            for e in group:
                if e.get("aspect") is None:
                    total["abstained"] += 1
                    continue
                value = e["normalized"]
                if method=="scoped_rules":
                    value = e["mapping"]["canonical"]
                    total["rule_supported" if value else "abstained"] += 1
                if not value:
                    continue
                record = dict(aspect=e["aspect"],target_domain=e["target_domain"],target=value,sentiment=e["sentiment"])
                predictions.setdefault(target_key(record),record)
            gold = {target_key(e) for e in g["aspects"]}
            total.update(tp=len(gold & predictions.keys()),fn=len(gold-predictions.keys()),
                         fp=len(predictions.keys()-gold))
            pairs.append((g["aspects"],list(predictions.values())))
        strict[method] = dict(counts=dict(total),targets=prf(total["tp"],total["fp"],total["fn"]),
                              joint=tuple_scores(pairs))
    return dict(overlap=dict(overlap),conflicts=dict(conflicts),strict=strict)


def local_scorer(model_dir, device):
    nli = LocalNLI(model_dir)
    torch = nli.torch
    if device == "cuda":
        if not torch.cuda.is_available():
            raise ValueError("CUDA was requested but is unavailable")
        torch.backends.cuda.matmul.allow_tf32 = False
        nli.model.to("cuda")

        def move_inputs(_module, args, kwargs):
            return args, {k: v.to("cuda") for k,v in kwargs.items()}

        nli.model.register_forward_pre_hook(move_inputs, with_kwargs=True)
    return nli


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root",required=True,type=Path)
    parser.add_argument("--model-dir",required=True,type=Path)
    parser.add_argument("--device",choices=("cpu","cuda"),default="cpu")
    args = parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",TOKENIZERS_PARALLELISM="false")
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    root = args.private_root.resolve(strict=True)
    if root.stat().st_mode & 0o077 or any((p/".git").exists() for p in (root,*root.parents)):
        raise ValueError("Expected owner-only storage outside Git")
    baseline = root/"absa-baseline-v1"
    config = json.loads((baseline/"configuration.json").read_bytes())
    binding = config["binding"]
    if (binding["python"]!=sys.version
            or any(file_sha(args.model_dir/k)!=v for k,v in binding["artifacts"].items())
            or any(importlib.metadata.version(k)!=v for k,v in binding["dependencies"].items())
            or any(file_sha(Path(__file__).with_name(k))!=v for k,v in binding["code"].items())):
        raise ValueError("Frozen inference binding differs")
    pred_path = baseline/"development.json"
    if file_sha(pred_path)!=config["development_sha256"]:
        raise ValueError("Frozen development prediction differs")
    saved = json.loads(pred_path.read_bytes())
    rows = development(root)
    ids = [{k:s[k] for k in ("review_id","version_id")} for s,_ in rows]
    if ids!=saved["identities"]:
        raise ValueError("Development prediction order differs")
    sources = [{k:s[k] for k in ("title","body")} for s,_ in rows]
    category_sets = [p["aspects"] for p in saved["results"]["nli"]["predictions"]]
    nli = local_scorer(args.model_dir,args.device)
    runtime = dict(device=args.device,torch_build=nli.torch.__version__)
    if args.device == "cuda":
        runtime.update(gpu=nli.torch.cuda.get_device_name(), cuda=nli.torch.version.cuda,
                       tf32=False, cublas_workspace_config=os.environ["CUBLAS_WORKSPACE_CONFIG"])
    times = []
    for pass_index in range(2):
        start = time.monotonic()
        value = run(sources,category_sets,nli,config["thresholds"])
        times.append(round(time.monotonic()-start,2))
        if pass_index==0:
            first = value
        elif first!=value:
            raise ValueError("Repeated development predictions differ")
    pools,methods,categories,sentiments = first
    metrics = {name:evaluate(rows,group) for name,group in methods.items()}
    pool_stats = Counter()
    for (s,g),group in zip(rows,pools,strict=True):
        for e in g["aspects"]:
            for span in e["evidence"]:
                original = s[span["field"]]
                if original is None or original[span["start"]:span["end"]]!=span["text"]:
                    raise ValueError("Gold diagnostic span does not match source")
        pool_stats.update(proxy_stats(g["aspects"],group)[0])
    out = root/"absa-localization-mapping-v1"
    out.mkdir(mode=0o700)
    write_private(out/"results.json",dict(version=VERSION,identities=ids,pool=dict(pool_stats),
                                         methods=methods,metrics=metrics))
    write_private(out/"configuration.json",dict(version=VERSION,binding=binding,runtime=runtime,budget=BUDGET,
                       thresholds=config["thresholds"],source_sha256=file_sha(root/"sample-private.json"),
                       gold_sha256=file_sha(root/"adjudication-v1/gold-v1/annotations.json"),
                       runner_sha256=file_sha(Path(__file__)),
                       segmentation_sha256=file_sha(Path(__file__).with_name("absa_target_study.py")),
                       development_sha256=file_sha(pred_path),results_sha256=file_sha(out/"results.json"),
                       pairs=[len(categories),len(sentiments)],seconds=times,replay_equal=True))
    print(json.dumps(dict(pool=dict(pool_stats),metrics=metrics,pairs=[len(categories),len(sentiments)],
                          seconds=times,output_hash=file_sha(out/"results.json"),
                          configuration_hash=file_sha(out/"configuration.json")),indent=2))


if __name__=="__main__":
    main()
