"""Development-only comparison of whole-review and segmented aspect detection."""

import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import re
import sys
import time

from .absa_baseline import label_scores
from .absa_baseline_run import aspect_query, file_sha, sha, text_parts, write_private
from .absa_calibration_study import (
    ORIGINAL, apply, balance, decide, folds, head_queries, verify_nested,
)
from .absa_category_v1 import CATEGORIES, project_gold, score
from .absa_localization_mapping import development, local_scorer


VERSION = "apple-absa-alternative-detection/v1"
REFERENCE = dict(ORIGINAL, head="guarded", sentiment_cutoff=0.95)
CALIBRATION_MANIFEST_SHA = "fc0cf57f1c14672f1415972abdd592c1e49056d658ec797fe0c4819695a8bd10"
GRID = (0.25, 0.35, 0.45, 0.55, 0.70, 0.85, 0.95)
METHODS = ("reference", "sentence_max", "clause_max", "clause_consensus", "review_clause_mean")
PRIORITY = ("functionality", "personnel_service", "fulfillment")
SENTENCE = re.compile(r"[!?]+(?=\s)|[.]+(?=\s+[A-Z])|\n+")
CLAUSE = re.compile(r";+|,?\s+(?=(?:but|however|whereas|yet)\b)", re.I)
DEPENDENT = re.compile(
    r"^(?:(?:but|however|whereas|yet)\b[\s,]*)?(?:it|they|this|that|these|those|which|because)\b", re.I
)
ABBREVIATION = re.compile(r"\b(?:mr|mrs|ms|dr|vs|etc|e\.g|i\.e|[A-Z])$", re.I)
WORDS = re.compile(r"\b[\w]+(?:['’-][\w]+)*\b")


def fields(source):
    return [source[k] for k in ("title","body") if source[k] and source[k].strip()]


def sentences(source):
    units = []
    for text in fields(source):
        start = 0
        for match in SENTENCE.finditer(text):
            if match[0].startswith(".") and ABBREVIATION.search(text[start:match.start()]):
                continue
            cut = match.end()
            if text[start:cut].strip():
                units.append(text[start:cut].strip())
            start = cut
        if text[start:].strip():
            units.append(text[start:].strip())
    return units


def clauses(units):
    output = []
    for w in units:
        parts = []
        start = 0
        for match in CLAUSE.finditer(w):
            parts.append(w[start:match.start()].strip())
            start = match.end()
        parts.append(w[start:].strip())
        parts = [p for p in parts if p]
        if len(parts)<2 or any(len(WORDS.findall(p))<4 for p in parts) or any(
                DEPENDENT.search(p) for p in parts[1:]):
            output.append(w)
        else:
            output.extend(parts)
    return output


def aggregate(full, local):
    if not local:
        return full, full, full
    ordered = sorted(local,reverse=True)
    peak = ordered[0]
    # A second distinct scoring unit must supply half the threshold when available.
    consensus = min(peak,2*ordered[1]) if len(ordered)>1 else peak
    return peak,consensus,(full+peak)/2


def infer(sources,nli):
    texts = [text_parts(s) for s in sources]
    sentence_units = [sentences(s) for s in sources]
    clause_units = [clauses(u) for u in sentence_units]
    cache = {}
    costs = {}
    def stage(name,requests):
        requests = list(dict.fromkeys(requests))
        missing = [r for r in requests if r not in cache]
        start = time.monotonic()
        cache.update(nli.scores(missing))
        costs[name] = dict(distinct_pairs=len(requests),new_pairs=len(missing),
                           seconds=round(time.monotonic()-start,3))
    for name,units in (("whole",[[t] for t in texts]),("sentences",sentence_units),("clauses",clause_units)):
        stage(name,((u,aspect_query(a)) for group in units for u in group for a in CATEGORIES))
    stage("sentiment",((t,q) for t in texts for a in CATEGORIES for q in head_queries("guarded",a).values()))
    detectors,heads = [],[]
    for t,s,c in zip(texts,sentence_units,clause_units,strict=True):
        d = {f:{} for f in METHODS}
        h = {}
        for a in CATEGORIES:
            q = aspect_query(a)
            full = cache[t,q]
            sp,_,_ = aggregate(full,[cache[u,q] for u in dict.fromkeys(s)])
            cp,cc,mean = aggregate(full,[cache[u,q] for u in dict.fromkeys(c)])
            for method,value in zip(METHODS,(full,sp,cp,cc,mean),strict=True):
                d[method][a] = value
            h[a] = {label:cache[t,q] for label,q in head_queries("guarded",a).items()}
        detectors.append(d)
        heads.append({"guarded":h})
    return (detectors,heads,len(cache)),costs,{"sentences":sum(map(len,sentence_units)),
        "clauses":sum(map(len,clause_units)),
        "reviews_split_into_clauses":sum(len(c)>len(s) for s,c in zip(sentence_units,clause_units,strict=True))}


def cfg(method,cutoff):
    return dict(REFERENCE,detector=method,aspect_cutoff=cutoff)


def aspect_scores(golds,det,idcs,method,cutoff):
    return label_scores([(set(golds[i]),{a for a in CATEGORIES if det[i][method][a]>=cutoff})
                         for i in idcs],CATEGORIES)


def choose(golds,det,idcs,method):
    if method=="reference":
        return 0.35
    ref = aspect_scores(golds,det,idcs,"reference",0.35)
    def order(threshold):
        m = aspect_scores(golds,det,idcs,method,threshold)
        fp = m["micro"]["fp"]
        def v(field):
            return field or 0.0
        valid = (fp<=ref["micro"]["fp"]+2
                 and v(m["micro"]["precision"])>=v(ref["micro"]["precision"])-0.03
                 and v(m["zero_aspect"]["f1"])>=v(ref["zero_aspect"]["f1"])-0.03)
        # If no fit passes, retain the best observable operating point for comparison,
        # not a fallback that silently relabels the original detector as an alternative.
        return (valid,balance(m),-fp,threshold)
    return max(GRID,key=order)


def evaluate_oof(sources,golds,scores,partitions,method):
    all_indices = set(range(len(sources)))
    outputs = {}
    records = []
    for validation in partitions:
        training = sorted(all_indices-set(validation))
        cutoff = choose(golds,scores[0],training,method)
        pred = apply(cfg(method,cutoff),validation,sources,golds,scores)
        records.append(dict(validation=validation,cutoff=cutoff,
                            metrics=score([golds[i] for i in validation],pred)))
        outputs.update(zip(validation,pred,strict=True))
    ordered = [outputs[i] for i in range(len(sources))]
    return score(golds,ordered),records,ordered


def gates(ref,m,ref_folds,method_folds):
    a,b = ref["aspect"],m["aspect"]
    ra,rb = a["by_label"],b["by_label"]
    base_folds = [f["metrics"]["aspect"]["micro"]["f1"] or 0.0 for f in ref_folds]
    next_folds = [f["metrics"]["aspect"]["micro"]["f1"] or 0.0 for f in method_folds]
    gaps = [k-j for j,k in zip(base_folds,next_folds,strict=True)]
    return dict(
        micro_gain=b["micro"]["f1"]>=a["micro"]["f1"]+0.03,
        macro_or_priority=(b["macro_supported"]["f1"]>a["macro_supported"]["f1"] or
            (sum(rb[k]["tp"]-ra[k]["tp"] for k in PRIORITY)>=2
             and sum(rb[k]["tp"]>ra[k]["tp"] for k in PRIORITY)>=2)),
        precision=(b["micro"]["precision"] or 0)>=(a["micro"]["precision"] or 0)-0.03,
        zero_f1=b["zero_aspect"]["f1"]>=a["zero_aspect"]["f1"]-0.03,
        extra_categories=b["micro"]["fp"]<=a["micro"]["fp"]+2,
        three_folds=sum(d>0 for d in gaps)>=3,
        stable=min(gaps)>=-0.10 and max(next_folds)-min(next_folds)<=max(base_folds)-min(base_folds)+0.10,
        downstream=m["joint"]["micro"]["f1"]>ref["joint"]["micro"]["f1"],
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",required=True,type=Path)
    p.add_argument("--model-dir",required=True,type=Path)
    args = p.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",TOKENIZERS_PARALLELISM="false",
                      CUBLAS_WORKSPACE_CONFIG=":4096:8")
    root = args.private_root.resolve(strict=True)
    if root.stat().st_mode&0o077 or any((p/".git").exists() for p in (root,*root.parents)):
        raise ValueError("Expected owner-only storage outside Git")
    out = root/"absa-alternative-detection-v1"
    if out.exists():
        raise ValueError("Study output already exists")
    calibrated = root/"absa-calibration-v1"
    manifest_file = calibrated/"manifest.json"
    if file_sha(manifest_file)!=CALIBRATION_MANIFEST_SHA:
        raise ValueError("Calibrated manifest differs")
    manifest = json.loads(manifest_file.read_bytes())
    historical = manifest["configuration"]
    binding = historical["model"]
    if (historical["final"]!=REFERENCE or sys.version!=binding["python"]
            or any(importlib.metadata.version(k)!=v for k,v in binding["dependencies"].items())
            or any(file_sha(args.model_dir/k)!=v for k,v in binding["artifacts"].items())
            or any(file_sha(calibrated/k)!=v for k,v in manifest["output_sha256"].items())
            or file_sha(Path(__file__).with_name("absa_calibration_study.py"))!=historical["study_sha256"]):
        raise ValueError("Frozen configuration or artifacts differ")
    v1_manifest = root/"absa-category-v1/manifest.json"
    if file_sha(v1_manifest)!=historical["baseline_manifest_sha256"]:
        raise ValueError("Historical V1 manifest differs")
    v1 = json.loads(v1_manifest.read_bytes())["configuration"]
    if any(file_sha(Path(__file__).with_name(k))!=v for k,v in v1["code"].items()):
        raise ValueError("Frozen scoring or inference code differs")
    rows = development(root)
    sources = [s for s,_ in rows]
    projected = [project_gold(*r)[0] for r in rows]
    stored = json.loads((calibrated/"metrics-private.json").read_bytes())
    saved = json.loads((calibrated/"development-private.json").read_bytes())["final"]
    for s,pred in zip(sources,saved,strict=True):
        if any(pred["joint"][k]!=s[k] for k in ("source_application_id","source_review_id","review_id","version_id")):
            raise ValueError("Reference parent mismatch")
    verify_nested(score(projected,saved),stored["final"])
    split = folds(sources)
    if split!=[f["validation"] for f in stored["folds"]["original"]]:
        raise ValueError("Original fold allocation differs")
    start = time.monotonic()
    nli = local_scorer(args.model_dir,historical["runtime"]["device"])
    runtime = dict(model_load_seconds=round(time.monotonic()-start,3),
                   inherited=historical["runtime"])
    first,timings,units = infer(sources,nli)
    second,replay_times,replay_units = infer(sources,nli)
    if first!=second or units!=replay_units:
        raise ValueError("Detector replay differs")
    if nli.torch.cuda.is_available():
        runtime["cuda_peak_allocated_mib"] = round(nli.torch.cuda.max_memory_allocated()/2**20,1)
    predictions,metrics,fold_metrics = {},{},{}
    for method in METHODS:
        m,f,pred = evaluate_oof(sources,projected,first,split,method)
        _,_,repeated = evaluate_oof(sources,projected,second,split,method)
        if pred!=repeated:
            raise ValueError("Fold decisions did not reproduce")
        predictions[method],metrics[method],fold_metrics[method] = pred,m,f
    verify_nested(metrics["reference"],stored["final"])
    # Baseline replay must preserve every decision, not just aggregate counts.
    for actual,expected in zip(predictions["reference"],saved,strict=True):
        if actual["joint"]["aspects"]!=expected["joint"]["aspects"] or actual["oracle"]!=expected["oracle"]:
            raise ValueError("Frozen reference decisions differ")
    checks = {m:gates(metrics["reference"],metrics[m],fold_metrics["reference"],fold_metrics[m])
              for m in METHODS[1:]}
    eligible = [m for m in checks if all(checks[m].values())]
    selected = max(eligible,key=lambda m:metrics[m]["joint"]["micro"]["f1"],default="reference")
    cutoff = choose(projected,first[0],list(range(len(sources))),selected)
    configuration = dict(version=VERSION,code_sha256=file_sha(Path(__file__)),
                         calibration_manifest_sha256=CALIBRATION_MANIFEST_SHA,
                         model=binding,reference=REFERENCE,grid=GRID,selected=cfg(selected,cutoff),
                         gold_sha256=historical["gold_sha256"],split_sha256=historical["split_sha256"],
                         source_sha256=historical["sample_sha256"],folds=split)
    run_id = sha(json.dumps(configuration,sort_keys=True,separators=(",",":")).encode())
    for method,outputs in predictions.items():
        for row in outputs:
            row["joint"]["run_id"] = run_id+"/"+method
    out.mkdir(mode=0o700)
    write_private(out/"oof-predictions.json",predictions)
    write_private(out/"metrics.json",dict(metrics=metrics,folds=fold_metrics,promotion=checks,
                  selected=selected,units=units))
    write_private(out/"manifest.json",dict(run_id=run_id,configuration=configuration,
                  runtime=runtime,pass_one=timings,pass_two=replay_times,replay_equal=True,
                  output_sha256={p.name:file_sha(p) for p in sorted(out.iterdir())}))
    print(json.dumps(dict(selected=selected,units=units,promotion=checks,runtime=runtime,
                          first=timings,second=replay_times,manifest_sha256=file_sha(out/"manifest.json")),
                     indent=2))


if __name__=="__main__":
    main()
