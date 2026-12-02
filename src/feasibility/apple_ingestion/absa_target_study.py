"""Development-only target extraction study; never opens hold-out outputs."""

import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import sys
import time
import unicodedata

from .absa_baseline import prf, target_key, tuple_scores
from .absa_baseline_run import (
    CLAUSES, NEGATIVE, POSITIVE, RULES, LocalNLI, aspect_query, file_sha,
    polarity, read_inputs, sentiment_queries, targets, text_parts, write_private,
)

VERSION = "apple-absa-target-study/v1"
TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?|\d+", re.I)
BOUNDARY = re.compile(
    CLAUSES.pattern + r"|,|\band\b(?=\s+(?:(?:the|my|our|its|their|a)\b|\w+\s+(?:is|are|was|were|has|have)\b))",
    re.I,
)
MODIFIER = re.compile(r"\b(?:shared|saved|search|order|account|checkout|monthly|annual|delivery|ride|"
                      r"pickup|return|practice|video|lesson|product|listing|booking|payment|support)"
                      r"(?:\s+[\w-]+)?\s+$", re.I)
# Taxonomy anchors, not learned aliases for private Gold target strings.
PHRASES = (
    ("functionality", "app", r"\b(?:shared lists?|calendar integration|search filters?|saved lists?|notifications?)\b"),
    ("usability", "app", r"\b(?:order history|return interface|checkout screen|search bar|buttons?|menus?|navigation)\b"),
    ("reliability", "app", r"\b(?:sync(?:ing)?|saved lists?|booking dates?|updates?)\b"),
    ("performance", "app", r"\b(?:loading times?|response times?|loading|latency)\b"),
    ("pricing", "transport", r"\b(?:ride fares?|fares?|ride prices?)\b"),
    ("pricing", "transaction", r"\b(?:subscription cost|delivery fees?|correction fees?|monthly plans?)\b"),
    ("customer_support", "transaction", r"\b(?:support responses?|customer support|support agents?|help desk)\b"),
    ("quality", "learning", r"\b(?:learning materials?|lessons?|practice exercises?|educational content|explanations?)\b"),
    ("quality", "marketplace", r"\b(?:listing imagery|listing photos?|product photos?|product images?)\b"),
    ("quality", "product", r"\b(?:product quality|product sizing|workmanship|materials?|sizing)\b"),
    ("fulfillment", "transaction", r"\b(?:refunds?|deliver(?:y|ies)|return shipments?|orders?|parcels?)\b"),
    ("fulfillment", "transport", r"\b(?:ride cancellations?|scheduled pickup|pickups?)\b"),
    ("personnel_service", "transport", r"\b(?:drivers?|vehicles?|cars?|ride comfort|vehicle cleanliness)\b"),
    ("personnel_service", "marketplace", r"\b(?:seller communication|sellers?)\b"),
    ("privacy", "app", r"\b(?:personal information|search history|tracking permissions?|personal data)\b"),
)
SIGNALS = {
    "reliability": re.compile(r"\b(?:not|never|fails?|wrong|incorrect|missing|disappears?|broken|won't|can't|stops?|crash\w*|lost)\b", re.I),
    "performance": re.compile(r"\b(?:fast|slow|quick|takes?|seconds|wait|lag\w*)\b", re.I),
    "fulfillment": re.compile(r"\b(?:arriv\w*|deliver\w*|late|missing|received|cancel\w*|refund\w*|never|paid|returned)\b", re.I),
}


def segments(text):
    start = 0
    for match in BOUNDARY.finditer(text):
        yield start, text[start:match.start()]
        start = match.end()
    yield start, text[start:]


def occurrences(source, expanded):
    """Return indexed source phrases and clauses without annotation input."""
    output = []
    for field in ("title", "body"):
        text = source[field] or ""
        if not expanded:
            for entry in targets(text):
                for match in re.finditer(r"(?<!\w)" + re.escape(entry["target"]) + r"(?!\w)", text, re.I):
                    output.append(dict(entry, field=field, start=match.start(), end=match.end()))
            continue
        for offset, clause in segments(text):
            matches = []
            for aspect, domain, pattern in (*PHRASES, *RULES):
                for match in re.finditer(pattern, clause, re.I):
                    if (aspect, domain, pattern) in PHRASES:
                        signal = SIGNALS.get(aspect)
                        if signal and not signal.search(clause):
                            continue
                        if not signal and not (POSITIVE.search(clause) or NEGATIVE.search(clause)):
                            # Multiword anchors are informative even without explicit polarity.
                            if len(TOKEN.findall(match[0])) == 1:
                                continue
                    start, end = match.span()
                    prefix = MODIFIER.search(clause[:start])
                    if prefix and len(TOKEN.findall(clause[prefix.start():end])) <= 4:
                        start = prefix.start()
                    matches.append(dict(aspect=aspect, target_domain=domain, target=clause[start:end],
                                        field=field, start=offset+start, end=offset+end, clause=clause))
            order = sorted(matches, key=lambda e: (-(e["end"]-e["start"]), e["start"]))
            kept = []
            for entry in order:
                if any(old["aspect"] == entry["aspect"] and old["target_domain"] == entry["target_domain"]
                       and old["start"] <= entry["start"] < entry["end"] <= old["end"] for old in kept):
                    continue
                kept.append(entry)
            output.extend(kept)
    return output


def unique(entries):
    return list({target_key(entry): entry for entry in entries}.values())


def normal_form(text):
    words = TOKEN.findall(unicodedata.normalize("NFC", text.casefold()))
    if words and words[0] in {"a", "an", "the"}:
        words = words[1:]
    # Conservative, explicitly enumerated inflections only.
    plural = {"menus": "menu", "buttons": "button", "drivers": "driver", "sellers": "seller",
              "refunds": "refund", "fees": "fee", "fares": "fare", "lessons": "lesson",
              "exercises": "exercise", "lists": "list", "photos": "photo", "vehicles": "vehicle"}
    return tuple(plural.get(word, word) for word in words)


def diagnostic(gold, predicted, positions):
    """Exact and reciprocal-unique normalization; unresolved is never credit."""
    g = {target_key(e): e for e in gold}
    p = {target_key(e): e for e in predicted}
    exact = g.keys() & p.keys()
    left, right = g.keys()-exact, p.keys()-exact
    edges = {k: {q for q in right if k[:2] == q[:2] and normal_form(k[2])
                 and normal_form(k[2]) == normal_form(q[2])} for k in left}
    degree = Counter(q for qs in edges.values() for q in qs)
    equivalent = {(k,q) for k,qs in edges.items() if len(qs)==1 for q in qs if degree[q]==1}
    left -= {k for k,_ in equivalent}
    right -= {q for _,q in equivalent}
    evidence = defaultdict(list)
    for e in positions:
        evidence[target_key(e)].append(e)
    def overlap(k, q):
        return any(s["field"] == e["field"] and s["start"] < e["end"] and e["start"] < s["end"]
                   for s in g[k]["evidence"] for e in evidence[q])

    gold_events, pred_events = {}, {}
    for k in sorted(left):
        same_aspect = [q for q in right if q[0] == k[0]]
        adjacent = [q for q in right if overlap(k,q)]
        token_related = [q for q in same_aspect if set(normal_form(k[2])) & set(normal_form(q[2]))]
        if not same_aspect and not adjacent:
            status = "omission"
        elif adjacent and not any(q[:2] == k[:2] for q in adjacent):
            status = "aspect_or_domain_conflict"
        elif len([q for q in adjacent if q[:2] == k[:2]]) > 1:
            status = "possible_fragmentation_or_multiple_targets"
        elif token_related:
            status = "possible_granularity"
        else:
            status = "unresolved_semantics"
        gold_events[k] = status
    for q in sorted(right):
        compatible = any(k[0]==q[0] or overlap(k,q) for k in left)
        pred_events[q] = "unresolved_semantics" if compatible else "no_reference_counterpart"
    return dict(exact=len(exact), normalized=len(equivalent),
                gold_events=[[list(k),v] for k,v in gold_events.items()],
                pred_events=[[list(q),v] for q,v in pred_events.items()])


def extract(sources, nli, aspect_cutoff, sentiment_cutoff):
    groups = [occurrences(source, True) for source in sources]
    texts = [text_parts(source) for source in sources]
    category_pairs = [(e["clause"], aspect_query(e["aspect"])) for group in groups for e in group]
    sentiment_pairs = [(text, h) for text, group in zip(texts, groups, strict=True)
                       for e in unique(group) for h in sentiment_queries(e)]
    scores = nli.scores(category_pairs + sentiment_pairs)
    methods = {"phrases": [], "clause_nli": []}
    for text, group in zip(texts, groups, strict=True):
        screened = [e for e in group if scores[e["clause"], aspect_query(e["aspect"])] >= aspect_cutoff]
        for name, selected in (("phrases", group), ("clause_nli", screened)):
            predicted = []
            for e in unique(selected):
                sentiment = polarity([scores[text,h] for h in sentiment_queries(e)], sentiment_cutoff)
                predicted.append({**{k:e[k] for k in ("aspect", "target_domain", "target")},
                                  "sentiment": sentiment})
            methods[name].append(predicted)
    return groups, methods, len(scores), scores


def evaluate(rows, predicted, candidates, output_positions):
    total = Counter()
    gold_events, pred_events = Counter(), Counter()
    private_events = []
    for (_, annotation), pred, cand, pos in zip(rows,predicted,candidates,output_positions,strict=True):
        gold = annotation["aspects"]
        g, p, c = ({target_key(e) for e in group} for group in (gold, pred, cand))
        total.update(exact=len(g&p), gold=len(g), predicted=len(p), candidate_hits=len(g&c),
                     candidates=len(c), candidate_missing_category=sum(not any(q[0]==k[0] for q in c) for k in g),
                     output_missing_category=sum(not any(q[0]==k[0] for q in p) for k in g))
        if len(g)>1:
            total.update(multi_reviews=1, multi_exact_complete=int(g <= p),
                         multi_partial_or_missing=int(not g <= p), multi_exact_targets=len(g&p),
                         multi_gold_targets=len(g))
        d = diagnostic(gold,pred,pos)
        private_events.append(d)
        total["normalized"] += d["normalized"]
        gold_events.update(v for _,v in d["gold_events"])
        pred_events.update(v for _,v in d["pred_events"])
    n = total["exact"]
    summary = dict(targets=prf(n,total["predicted"]-n,total["gold"]-n),
                   counts=dict(total), gold_events=dict(gold_events), pred_events=dict(pred_events),
                   joint=tuple_scores((r["aspects"], p) for (_,r),p in zip(rows,predicted,strict=True)))
    return summary, private_events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", required=True, type=Path)
    parser.add_argument("--model-dir", required=True, type=Path)
    args = parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    root = args.private_root.resolve(strict=True)
    if root.stat().st_mode & 0o077 or any((p/".git").exists() for p in (root,*root.parents)):
        raise ValueError("Expected owner-only inputs outside Git")
    baseline = root/"absa-baseline-v1"
    config = json.loads((baseline/"configuration.json").read_bytes())
    from importlib.metadata import version

    binding = config["binding"]
    if (binding["python"] != sys.version
            or any(file_sha(args.model_dir/name)!=digest for name,digest in binding["artifacts"].items())
            or any(version(name)!=v for name,v in binding["dependencies"].items())
            or any(file_sha(Path(__file__).with_name(name))!=digest for name,digest in binding["code"].items())):
        raise ValueError("Original model, runtime or scoring code differs from frozen configuration")
    saved = baseline/"development.json"
    if file_sha(saved) != config["development_sha256"]:
        raise ValueError("Development outputs do not match their frozen checksum")
    prior = json.loads(saved.read_bytes())
    rows = read_inputs(root,"development")
    identities = [{k:s[k] for k in ("review_id","version_id")} for s,_ in rows]
    if identities != prior["identities"]:
        raise ValueError("Development source/version order differs from baseline")
    sources = [s for s,_ in rows]
    original = [occurrences(s,False) for s in sources]
    thresholds = config["thresholds"]
    nli = LocalNLI(args.model_dir)
    start = time.monotonic()
    expanded, methods, pair_count, first_scores = extract(sources,nli,**thresholds)
    elapsed = time.monotonic()-start
    replay_start = time.monotonic()
    if (expanded,methods,pair_count,first_scores) != extract(sources,nli,**thresholds):
        raise ValueError("Development inference was not repeatable")
    replay_seconds = time.monotonic()-replay_start
    replay = {}
    summaries = {}
    for name in ("original_lexical","original_nli","phrases","clause_nli"):
        old = name.startswith("original_")
        predictions = [r["tuples"] for r in prior["results"][name.removeprefix("original_")]["predictions"]] if old else methods[name]
        candidates = original if old else expanded
        summary, events = evaluate(rows,predictions,candidates,candidates)
        if old and summary["joint"] != prior["results"][name.removeprefix("original_")]["metrics"]["joint"]:
            raise ValueError("Original strict metrics changed")
        summaries[name] = summary
        replay[name] = dict(predictions=predictions,diagnostics=events)
    run = root/"absa-target-study-v1"
    run.mkdir(mode=0o700)
    write_private(run/"results.json",dict(version=VERSION,identities=identities,methods=replay,metrics=summaries,
                                         oracle={k:v["metrics"]["oracle"] for k,v in prior["results"].items()}))
    write_private(run/"configuration.json",dict(version=VERSION, binding=binding, thresholds=thresholds,
                                              extractor_sha256=file_sha(Path(__file__)),
                                              gold_sha256=file_sha(root/"adjudication-v1/gold-v1/annotations.json"),
                                              sample_sha256=file_sha(root/"sample-private.json"),
                                              baseline_development_sha256=file_sha(saved),
                                              results_sha256=file_sha(run/"results.json"),
                                              repeated_inference_equal=True, distinct_pairs=pair_count,
                                              first_seconds=round(elapsed,2), replay_seconds=round(replay_seconds,2)))
    print(json.dumps(dict(metrics=summaries, pairs=pair_count,
                          seconds=[round(elapsed,2),round(replay_seconds,2)],
                          results_sha256=file_sha(run/"results.json"),
                          configuration_sha256=file_sha(run/"configuration.json")), indent=2))


if __name__ == "__main__":
    main()
