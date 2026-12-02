"""Fixed-grid, review-level internal calibration study for category ABSA."""

import argparse
from collections import defaultdict
from hashlib import sha256
import importlib.metadata
import json
import math
import os
from pathlib import Path
import sys
import time

from .absa_baseline import label_scores, prf, review_key
from .absa_baseline_run import HYPOTHESES, aspect_query, file_sha, text_parts, write_private
from .absa_category_v1 import CATEGORIES, category_queries, judge, prediction, project_gold, score
from .absa_localization_mapping import development, local_scorer


SEED = "apple-absa-calibration-fivefold/v1"
ASPECT_GRID = (0.25, 0.35, 0.45, 0.55, 0.70)
SENTIMENT_GRID = (0.65, 0.80, 0.90, 0.95)
DETECTORS = ("original", "explicit", "experience")
HEADS = ("original", "guarded", "specific")
ORIGINAL = dict(detector="original", aspect_cutoff=0.35, overrides={},
                head="original", sentiment_cutoff=0.90)
EXPLICIT = {
    **HYPOTHESES,
    "functionality": "what the software lets the user do, an absent capability, or a requested feature, regardless of ease of use",
    "usability": "how easily the user can navigate, find controls or complete interface steps, not whether the capability exists",
    "reliability": "software giving a wrong result, losing state, crashing, or failing to perform a software operation",
    "performance": "software responding or loading slowly or quickly while still functioning",
    "personnel_service": "driver or seller conduct, routine communication, professionalism, or the cleanliness or comfort of the ride",
    "fulfillment": "whether and how a booked ride, delivery, return, payment, or refund was actually carried out, not how the app interface works",
    "quality": "quality, usefulness, authenticity, or condition of a product, marketplace listing, or learning material, not routine personnel conduct",
}


def detector_queries(family, aspect):
    if family == "original":
        return (aspect_query(aspect),)
    description = EXPLICIT[aspect]
    if family == "explicit":
        return (f"The reviewer describes a concrete experience concerning {description}.",)
    if family != "experience":
        raise ValueError("Unknown detector")
    return (f"The reviewer describes a benefit or satisfactory experience concerning {description}.",
            f"The reviewer describes a problem or unsatisfactory experience concerning {description}.",
            f"The reviewer factually mentions or requests a specific experience or change concerning {description}.")


def head_queries(head, aspect):
    if head in ("original", "guarded"):
        return category_queries(aspect)
    if head != "specific":
        raise ValueError("Unknown sentiment head")
    subject = HYPOTHESES[aspect]
    return {
        "positive": f"For {subject}, the reviewer evaluates it favorably or explicitly reports a beneficial result.",
        "negative": f"For {subject}, the reviewer expresses dissatisfaction or explicitly reports an adverse result.",
        "factual": f"For {subject}, the reviewer only states a fact without judging it positively or negatively.",
        "request": f"For {subject}, the reviewer asks for a change without expressing approval or dissatisfaction about it.",
        "unclear": f"For {subject}, the reviewer makes an evaluation but its direction cannot be determined from the review.",
    }


def decide(head, values, cutoff):
    selected = {s for s, v in values.items() if v >= cutoff}
    if selected & {"factual", "request"}:
        selected -= {"factual", "request"}
        selected.add("neutral")
    if len(selected) > 1:
        selected.discard("unclear")
    if head != "original" and selected & {"positive", "negative"}:
        selected.discard("neutral")
    return selected


def folds(sources):
    """Application-blocked, deterministic review assignment; no label input."""
    by_app = defaultdict(list)
    seen = set()
    for i, source in enumerate(sources):
        key = review_key(source)
        if key in seen:
            raise ValueError("Review identity occurs more than once")
        seen.add(key)
        rank = sha256(json.dumps([SEED,*key],separators=(",",":")).encode()).hexdigest()
        by_app[key[:2]].append((rank,key,i))
    bins = [[] for _ in range(5)]
    offset = 0
    for key, group in sorted(by_app.items()):
        for n, (_,_,i) in enumerate(sorted(group)):
            bins[(offset+n)%5].append(i)
        offset += len(group)
    return [sorted(b) for b in bins]


def make_scores(texts, nli):
    detector = {(f,a):detector_queries(f,a) for f in DETECTORS for a in CATEGORIES}
    heads = {(h,a):head_queries(h,a) for h in HEADS for a in CATEGORIES}
    requested = [(text,q) for text in texts for qs in detector.values() for q in qs]
    requested.extend((text,q) for text in texts for qs in heads.values() for q in qs.values())
    raw = nli.scores(requested)
    return ([{f:{a:max(raw[text,q] for q in detector[f,a]) for a in CATEGORIES} for f in DETECTORS}
             for text in texts],
            [{h:{a:{s:raw[text,q] for s,q in heads[h,a].items()} for a in CATEGORIES} for h in HEADS}
             for text in texts], len(raw))


def categories(scores, family, cutoff, overrides):
    return [a for a in CATEGORIES if scores[family][a] >= overrides.get(a,cutoff)]


def apply(config, idx, sources, golds, scores, run_id="calibration-study"):
    det, sent, _ = scores
    rows = []
    for i in idx:
        head = config["head"]
        aspect = categories(det[i],config["detector"],config["aspect_cutoff"],config["overrides"])
        def results(labels):
            return [judge(a,decide(head,sent[i][head][a],config["sentiment_cutoff"])) for a in labels]
        rows.append(dict(joint=prediction(sources[i],run_id,results(aspect)),
                         oracle=results(a for a in CATEGORIES if a in golds[i])))
    return rows


def measure(config, idx, sources, golds, scores):
    return score([golds[i] for i in idx],apply(config,idx,sources,golds,scores))


def detector_metrics(det, idx, golds, family, cutoff, overrides=None):
    return label_scores([(set(golds[i]),set(categories(det[i],family,cutoff,overrides or {})))
                         for i in idx],CATEGORIES)


def balance(metrics):
    return (0.50*(metrics["micro"]["f1"] or 0)
            +0.25*(metrics["macro_supported"]["f1"] or 0)
            +0.15*(metrics["exact_match"] or 0)+0.10*(metrics["zero_aspect"]["f1"] or 0))


def overrides_for(det, idx, golds, family, cutoff):
    result = {}
    for a in CATEGORIES:
        gold = [a in golds[i] for i in idx]
        if sum(gold)<5 or len(gold)-sum(gold)<5:
            continue
        def metrics(value):
            preds = [det[i][family][a]>=value for i in idx]
            return prf(sum(g and p for g,p in zip(gold,preds)),
                       sum(not g and p for g,p in zip(gold,preds)),
                       sum(g and not p for g,p in zip(gold,preds)))
        prior = metrics(cutoff)
        k = ASPECT_GRID.index(cutoff)
        eligible = []
        for x in ASPECT_GRID[max(0,k-1):k+2]:
            m = metrics(x)
            if m["fp"]<=prior["fp"] and m["f1"]>=prior["f1"]+0.08:
                eligible.append((m["f1"],-abs(x-cutoff),x))
        if eligible:
            result[a] = max(eligible)[2]
    return result


def choose_detector(det, idx, golds, families, adapt):
    ref = detector_metrics(det,idx,golds,"original",0.35)
    options = []
    for f in families:
        for x in ASPECT_GRID:
            overrides = overrides_for(det,idx,golds,f,x) if adapt else {}
            m = detector_metrics(det,idx,golds,f,x,overrides)
            if m["micro"]["fp"]>ref["micro"]["fp"]+2 or (
                    (m["micro"]["precision"] or 0)<(ref["micro"]["precision"] or 0)-0.05):
                continue
            options.append((balance(m),-m["micro"]["fp"],-abs(x-0.35),
                            -DETECTORS.index(f),f,x,overrides))
    if not options:
        # A restricted family that cannot meet the guard falls back to the original.
        return dict(detector="original",aspect_cutoff=0.35,overrides={})
    _,_,_,_,f,x,o = max(options,key=lambda v:v[:4])
    return dict(detector=f,aspect_cutoff=x,overrides=o)


def choose_head(detector, idx, sources, golds, scores, heads=HEADS):
    variants = []
    for h in heads:
        for x in SENTIMENT_GRID:
            cfg = dict(detector,head=h,sentiment_cutoff=x)
            m = measure(cfg,idx,sources,golds,scores)
            b, c = m["oracle"],m["joint"]
            value = (0.50*(c["micro"]["f1"] or 0)
                     +0.35*(b["macro_supported"]["f1"] or 0)
                     +0.15*(b["exact_match"] or 0))
            variants.append((value,-b["by_label"]["neutral"]["fp"],
                             -m["errors"]["oracle_abstentions"],x,-HEADS.index(h),cfg))
    return max(variants,key=lambda v:v[:-1])[-1]


def fit(name, idx, sources, golds, scores):
    if name=="original":
        return ORIGINAL
    if name=="sentiment_only":
        return choose_head({k:ORIGINAL[k] for k in ("detector","aspect_cutoff","overrides")},
                           idx,sources,golds,scores)
    families = (name,) if name in ("explicit","experience") else DETECTORS
    det = choose_detector(scores[0],idx,golds,families,name=="adaptive")
    return choose_head(det,idx,sources,golds,scores)


def verify_nested(left,right):
    if isinstance(left,dict):
        if left.keys()==right.keys():
            for k in left:
                verify_nested(left[k],right[k])
            return
    elif isinstance(left,float) and isinstance(right,(float,int)):
        if math.isclose(left,right,rel_tol=0,abs_tol=1e-12):
            return
    elif left==right:
        return
    raise ValueError("Historical baseline metric replay differs")


def check_promotion(reference, result, ref_folds, result_folds):
    a,b,c = (result[k] for k in ("aspect","oracle","joint"))
    ra,rb,rc = (reference[k] for k in ("aspect","oracle","joint"))
    stable = sum(r["joint"]["micro"]["f1"] > p["joint"]["micro"]["f1"]
                 for p,r in zip(ref_folds,result_folds,strict=True))
    return dict(
        pair_gain=c["micro"]["f1"]>=rc["micro"]["f1"]+0.02,
        precision=a["micro"]["precision"]>=ra["micro"]["precision"]-0.03,
        extra_categories=a["micro"]["fp"]<=ra["micro"]["fp"]+2,
        zero_aspect=a["zero_aspect"]["f1"]>=ra["zero_aspect"]["f1"]-0.03,
        neutral_fp=b["by_label"]["neutral"]["fp"]<rb["by_label"]["neutral"]["fp"],
        stable_fold_gain=stable>=3,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root",required=True,type=Path)
    parser.add_argument("--model-dir",required=True,type=Path)
    args = parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",TOKENIZERS_PARALLELISM="false",
                      CUBLAS_WORKSPACE_CONFIG=":4096:8")
    root = args.private_root.resolve(strict=True)
    if root.stat().st_mode&0o077 or any((p/".git").exists() for p in (root,*root.parents)):
        raise ValueError("Expected owner-only storage outside Git")
    out = root/"absa-calibration-v1"
    if out.exists():
        raise ValueError("Calibration output already exists")
    baseline = root/"absa-category-v1"
    manifest_path = baseline/"manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    config = manifest["configuration"]
    binding = config["binding"]
    for name,h in manifest["output_sha256"].items():
        if file_sha(baseline/name)!=h:
            raise ValueError("Historical development artifact changed")
    if (binding["python"]!=sys.version or
            any(file_sha(args.model_dir/k)!=v for k,v in binding["artifacts"].items()) or
            any(importlib.metadata.version(k)!=v for k,v in binding["dependencies"].items()) or
            any(file_sha(Path(__file__).with_name(k))!=v for k,v in config["code"].items())):
        raise ValueError("Frozen inference configuration differs")
    rows = development(root)
    sources = [s for s,_ in rows]
    golds = [project_gold(*row)[0] for row in rows]
    texts = [text_parts(s) for s in sources]
    old = json.loads((baseline/"metrics.json").read_bytes())["methods"]
    oracle = json.loads((baseline/"oracle-private.json").read_bytes())
    historical = {}
    for key in ("lexical","nli"):
        raw = json.loads((baseline/(key+"-predictions.json")).read_bytes())
        if any(any(p[k]!=s[k] for k in ("source_application_id","source_review_id","review_id","version_id"))
               for p,s in zip(raw,sources,strict=True)):
            raise ValueError("Historical predictions are not bound to these reviews")
        historical[key] = [dict(joint=j,oracle=o) for j,o in zip(raw,oracle[key],strict=True)]
        verify_nested(score(golds,historical[key]),old[key])
    nli = local_scorer(args.model_dir,config["runtime"]["device"])
    start = time.monotonic()
    scores = make_scores(texts,nli)
    elapsed = round(time.monotonic()-start,2)
    all_indices = list(range(len(rows)))
    reference = measure(ORIGINAL,all_indices,sources,golds,scores)
    verify_nested(reference,old["nli"])
    partitions = folds(sources)
    methods = ("lexical","original","explicit","experience","sentiment_only","global","adaptive")
    records, aggregated, assignments = {},{},{}
    for name in methods:
        combined = {}
        per_fold = []
        for validation in partitions:
            training = sorted(set(all_indices)-set(validation))
            chosen = None if name=="lexical" else fit(name,training,sources,golds,scores)
            outputs = ([historical["lexical"][i] for i in validation] if chosen is None
                       else apply(chosen,validation,sources,golds,scores))
            combined.update(zip(validation,outputs,strict=True))
            per_fold.append(dict(config=chosen,validation=validation,
                                 metrics=score([golds[i] for i in validation],outputs)))
        assignments[name] = [combined[i] for i in all_indices]
        aggregated[name] = score(golds,assignments[name])
        records[name] = per_fold
    comparisons = {n:check_promotion(aggregated["original"],aggregated[n],
                                    [r["metrics"] for r in records["original"]],
                                    [r["metrics"] for r in records[n]]) for n in methods[2:]}
    eligible = [n for n in methods[2:] if all(comparisons[n].values())]
    if "adaptive" in eligible and aggregated["adaptive"]["joint"]["micro"]["f1"] < (
            aggregated["global"]["joint"]["micro"]["f1"]+0.02):
        eligible.remove("adaptive")
    selected = max(eligible,key=lambda n:(aggregated[n]["joint"]["micro"]["f1"],
                                          aggregated[n]["aspect"]["micro"]["precision"],
                                          -methods.index(n)),default="original")
    final = fit(selected,all_indices,sources,golds,scores)
    run_config = dict(final=final,model=binding,runtime=config["runtime"],fold_seed=SEED,
                      aspect_grid=ASPECT_GRID,sentiment_grid=SENTIMENT_GRID,
                      study_sha256=file_sha(Path(__file__)),baseline_manifest_sha256=file_sha(manifest_path),
                      gold_sha256=config["gold_sha256"],split_sha256=config["split_sha256"],
                      sample_sha256=config["source_sha256"])
    run_id = sha256(json.dumps(run_config,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    final_outputs = apply(final,all_indices,sources,golds,scores,run_id)
    start = time.monotonic()
    replay = make_scores(texts,nli)
    repeat_seconds = round(time.monotonic()-start,2)
    if replay!=scores or apply(final,all_indices,sources,golds,replay,run_id)!=final_outputs:
        raise ValueError("Calibration inference replay differs")
    detector_grid = {f:{x:detector_metrics(scores[0],all_indices,golds,f,x) for x in ASPECT_GRID}
                     for f in DETECTORS}
    sentiment_grid = {h:{x:measure(dict(ORIGINAL,head=h,sentiment_cutoff=x),
                                   all_indices,sources,golds,scores)["oracle"] for x in SENTIMENT_GRID}
                      for h in HEADS}
    out.mkdir(mode=0o700)
    write_private(out/"development-private.json",dict(fold_outputs=assignments,final=final_outputs))
    write_private(out/"metrics-private.json",dict(aggregated=aggregated,folds=records,
                  comparisons=comparisons,eligible=eligible,selected=selected,
                  final=score(golds,final_outputs),detector_grid=detector_grid,sentiment_grid=sentiment_grid))
    write_private(out/"manifest.json",dict(run_id=run_id,configuration=run_config,replay_equal=True,
                  elapsed=[elapsed,repeat_seconds],pairs=scores[2],
                  output_sha256={p.name:file_sha(p) for p in sorted(out.iterdir())}))
    print(json.dumps(dict(selected=selected,final=final,comparisons=comparisons,pairs=scores[2],
                          elapsed=[elapsed,repeat_seconds],manifest_sha256=file_sha(out/"manifest.json")),
                     indent=2))


if __name__=="__main__":
    main()
