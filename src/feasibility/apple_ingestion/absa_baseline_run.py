"""Local, partitioned experiment runner for the frozen Apple ABSA sample."""

import argparse
from collections import Counter
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import sys

from .absa_baseline import label_scores, review_key, split_reviews, target_key, tuple_scores


REVISION = "613e8c52c33e2bc0677ada4ad760f693e5e0f581"
SPLIT_SHA = "8ee5778efdd14ad11ff8e08b62b471567f68c4d6bd476a82776f7bebf78688be"
HYPOTHESES = {
    "functionality": "an available or missing software feature or capability",
    "usability": "ease of using the software interface or navigating it",
    "reliability": "a software malfunction, crash, or incorrect software state",
    "performance": "software speed, lag, or responsiveness",
    "pricing": "prices, fees, subscription cost, or monetary value",
    "customer_support": "help or responsiveness from customer support",
    "quality": "quality of a product, listing, or educational content",
    "fulfillment": "execution of a delivery, ride booking, cancellation, payment, or refund",
    "personnel_service": "conduct of a driver or seller, or ride cleanliness or comfort",
    "privacy": "handling, exposure, or control of personal data",
    "other": "a specific issue outside software, product, or service experience",
    "unclear": "an identifiable evaluation whose aspect category is ambiguous",
}
SENTIMENTS = ("positive", "negative", "neutral", "mixed", "unclear")
RULES = (
    ("functionality", "app", r"\b(?:feature|integration|reminders?|widgets?|time management|stay on schedule|on time)\b"),
    ("usability", "app", r"\b(?:interface|menus?|navigation|layout|easy to use|hard to find|user[- ]friendly)\b"),
    ("reliability", "app", r"\b(?:crash(?:es|ed|ing)?|bugs?|glitch(?:es)?|incorrect date|won't sync|not syncing|freezes)\b"),
    ("performance", "app", r"\b(?:lag(?:gy|ging)?|slow loading|loads slowly|slow app|unresponsive)\b"),
    ("pricing", "transaction", r"\b(?:prices?|pricing|fees?|subscriptions?|expensive|cheaper|affordable|costly)\b"),
    ("customer_support", "transaction", r"\b(?:customer (?:support|service)|support (?:team|agent)|contacted support)\b"),
    ("quality", "learning", r"\b(?:lessons?|exercises?|explanations?|learning experience)\b"),
    ("quality", "marketplace", r"\b(?:listing photos?|product images?|AI (?:pictures|photography))\b"),
    ("quality", "product", r"\b(?:product quality|workmanship|sizing|too small|poor quality)\b"),
    ("fulfillment", "transaction", r"\b(?:refund|delivery|parcel|shipment|cancellations?|late pickup)\b"),
    ("personnel_service", "transport", r"\b(?:drivers?|ride comfort|clean car|vehicle cleanliness)\b"),
    ("personnel_service", "marketplace", r"\b(?:sellers?)\b"),
    ("privacy", "app", r"\b(?:privacy|personal data|tracking|data collection)\b"),
)
CLAUSES = re.compile(r"[.!?;\n]+|\b(?:but|whereas|however)\b", re.I)
POSITIVE = re.compile(r"\b(?:good|great|excellent|love|help(?:ful|s|ed)?|easy|clear|cheap|affordable|clean|kind|comfortable|courteous|friendly|solved|recommend)\b", re.I)
NEGATIVE = re.compile(r"\b(?:bad|poor|hate|hard|difficult|slow|expensive|overpriced|broken|crash(?:es|ed|ing)?|fail(?:ed|s)?|dirty|rude|ignored|missing|wrong|late|too small)\b", re.I)
NEGATOR = re.compile(r"\b(?:not|never|no|cannot|can't|isn't|wasn't|don't|doesn't|didn't)\b(?:[\s]+\w+){0,2}\s+$", re.I)
REQUEST = re.compile(r"\b(?:please add|would like|could you add|feature request)\b", re.I)


def sha(data):
    return sha256(data).hexdigest()


def text_parts(row):
    return "\n".join(row[k] or "" for k in ("title", "body"))


def targets(text):
    found = {}
    for clause in filter(str.strip, CLAUSES.split(text)):
        for aspect, domain, pattern in RULES:
            for match in re.finditer(pattern, clause, re.I):
                entry = dict(aspect=aspect, target_domain=domain, target=match[0])
                found[target_key(entry)] = entry
    return list(found.values())


def lexical_sentiment(text, target):
    pattern = re.compile(r"(?<!\w)" + re.escape(target.strip()) + r"(?!\w)", re.I)
    clauses = [c for c in CLAUSES.split(text) if pattern.search(c)]
    directions = set()
    for clause in clauses:
        for polarity, lexicon in (("positive", POSITIVE), ("negative", NEGATIVE)):
            for match in lexicon.finditer(clause):
                negated = bool(NEGATOR.search(clause[:match.start()]))
                directions.add(
                    ("negative" if polarity == "positive" else "positive") if negated else polarity
                )
    if len(directions) == 2:
        return "mixed"
    if directions:
        return next(iter(directions))
    return "neutral" if any(REQUEST.search(c) for c in clauses) else "unclear"


class LocalNLI:
    def __init__(self, model_dir):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.torch = torch
        torch.set_num_threads(4)
        torch.manual_seed(0)
        torch.use_deterministic_algorithms(True)
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True, use_fast=True)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            model_dir, local_files_only=True, use_safetensors=True, torch_dtype=torch.float32
        ).eval()
        labels = self.model.config.label2id
        if set(labels) != {"entailment", "not_entailment"}:
            raise ValueError("Unexpected binary NLI labels")
        self.index = labels["entailment"]

    def scores(self, requests):
        result = {}
        pairs = list(dict.fromkeys(requests))
        with self.torch.inference_mode():
            for start in range(0, len(pairs), 16):
                batch = pairs[start:start + 16]
                texts, hypotheses = zip(*batch)
                encoded = self.tokenizer(list(texts), list(hypotheses), truncation="only_first",
                                         max_length=256, padding=True, return_tensors="pt")
                values = self.model(**encoded).logits.softmax(-1)[:, self.index].tolist()
                result.update(zip(batch, (round(score, 6) for score in values)))
        return result


def aspect_query(aspect):
    return "The reviewer specifically discusses " + HYPOTHESES[aspect] + "."


def sentiment_queries(entry):
    name = json.dumps(entry["target"], ensure_ascii=False)
    context = f"the target {name} ({entry['aspect'].replace('_', ' ')})"
    return (f"The reviewer evaluates {context} favorably.",
            f"The reviewer evaluates {context} unfavorably.",
            f"The reviewer makes a factual mention or an unevaluated request about {context}.")


def polarity(scores, threshold):
    positive, negative, neutral = (score >= threshold for score in scores)
    if positive and negative:
        return "mixed"
    if positive:
        return "positive"
    if negative:
        return "negative"
    return "neutral" if neutral else "unclear"


def prepare(rows, nli):
    items = []
    queries = []
    for source, annotation in rows:
        text = text_parts(source)
        extracted = targets(text)
        gold = annotation["aspects"]
        items.append((text, extracted, gold))
        queries.extend((text, aspect_query(a)) for a in HYPOTHESES)
        for entry in (*extracted, *gold):
            queries.extend((text, h) for h in sentiment_queries(entry))
    return items, nli.scores(queries)


def predict(items, scores, method, aspect_cutoff=None, sentiment_cutoff=None):
    predictions = []
    for text, extracted, gold in items:
        if method == "lexical":
            aspects = sorted({e["aspect"] for e in extracted})

            def sentiment(entry):
                return lexical_sentiment(text, entry["target"])
        else:
            aspects = [a for a in HYPOTHESES if scores[text, aspect_query(a)] >= aspect_cutoff]

            def sentiment(entry):
                return polarity([scores[text, h] for h in sentiment_queries(entry)], sentiment_cutoff)

        oracle = [sentiment(e) for e in gold]
        tuples = [dict(e, sentiment=sentiment(e)) for e in extracted if e["aspect"] in aspects]
        predictions.append(dict(aspects=aspects, oracle=oracle, tuples=tuples))
    return predictions


def score(items, predictions):
    a, b, c = [], [], []
    confusion = Counter()
    polarity_confusion = Counter()
    multi = Counter(reviews=0, missed_any_category=0)
    for (_, _, gold), pred in zip(items, predictions, strict=True):
        expected = {e["aspect"] for e in gold}
        actual = set(pred["aspects"])
        a.append((expected, actual))
        if len(expected) > 1:
            multi["reviews"] += 1
            multi["missed_any_category"] += bool(expected - actual)
        confusion.update(f"{missed} -> {extra}" for missed in expected - actual for extra in actual - expected)
        for entry, inferred in zip(gold, pred["oracle"], strict=True):
            b.append(({entry["sentiment"]}, {inferred}))
            if entry["sentiment"] != inferred:
                polarity_confusion[f"{entry['sentiment']} -> {inferred}"] += 1
        c.append((gold, pred["tuples"]))
    return dict(aspect=label_scores(a, HYPOTHESES), oracle=label_scores(b, SENTIMENTS),
                joint=tuple_scores(c), aspect_co_errors=dict(confusion),
                polarity_errors=dict(polarity_confusion), multi_aspect=dict(multi))


def select(items, scores):
    grid = (0.35, 0.50, 0.65, 0.80, 0.90)
    # Pick independent cutoffs using development only; ties prefer abstention.
    trials = {x: score(items, predict(items, scores, "nli", x, x)) for x in grid}
    aspect = max(grid, key=lambda x: (trials[x]["aspect"]["micro"]["f1"] or 0, x))
    sentiment = max(grid, key=lambda x: (trials[x]["oracle"]["macro_supported"]["f1"] or 0, x))
    return dict(aspect_cutoff=aspect, sentiment_cutoff=sentiment), trials


def read_inputs(root, partition):
    split_raw = (root / "absa-baseline-split-v1.json").read_bytes()
    if sha(split_raw) != SPLIT_SHA:
        raise ValueError("Locked split checksum mismatch")
    split = json.loads(split_raw)
    gold = (root / "adjudication-v1/gold-v1/annotations.json").read_bytes()
    sample = (root / "sample-private.json").read_bytes()
    manifest = json.loads((root / "adjudication-v1/gold-v1/manifest.json").read_bytes())
    if sha(gold) != split["gold_annotations_sha256"] or sha(sample) != manifest["binding"]["sample_sha256"]:
        raise ValueError("Frozen input checksum mismatch")
    records = json.loads(gold)
    allocation = split_reviews(records)
    selected = {review_key(e): e for e in split["entries"] if e["partition"] == partition}
    if len(selected) != {"development": 64, "holdout": 16}[partition]:
        raise ValueError("Unexpected selected review count")
    sources = {review_key(r): r for r in json.loads(sample) if review_key(r) in selected}
    output = []
    for r in records:
        key = review_key(r)
        if key not in selected:
            continue
        e = selected[key]
        if allocation[key] != partition or any(
            r[k] != e[k] or r[k] != sources[key][k] for k in ("review_id", "version_id")
        ):
            raise ValueError("Frozen parent version mismatch")
        if e["english_eligible"]:
            output.append((sources[key], r))
    if len(output) != {"development": 61, "holdout": 16}[partition]:
        raise ValueError("Unexpected English review count")
    return output


def file_sha(path):
    with path.open("rb") as file:
        return sha256(file.read()).hexdigest()


def write_private(path, value):
    data = (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)
    with os.fdopen(fd, "wb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partition", choices=("development", "holdout"))
    parser.add_argument("--private-root", required=True, type=Path)
    parser.add_argument("--model-dir", required=True, type=Path)
    args = parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    root = args.private_root.resolve(strict=True)
    if root.stat().st_mode & 0o077 or any((p / ".git").exists() for p in (root, *root.parents)):
        raise ValueError("Use an owner-only directory outside Git")
    run = root / "absa-baseline-v1"
    run.mkdir(mode=0o700, exist_ok=True)
    if run.is_symlink() or run.stat().st_mode & 0o077:
        raise ValueError("Run directory must be private")
    models = ("config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json",
              "special_tokens_map.json", "added_tokens.json", "spm.model")
    binding = dict(model_revision=REVISION, split_sha256=SPLIT_SHA, python=sys.version,
                   platform=platform.platform(), dtype="float32", device="CPU", seed=0,
                   threads=4, batch_size=16, max_length=256, truncation="only_first",
                   dependencies={name: importlib.metadata.version(name) for name in
                                 ("torch", "transformers", "tokenizers", "safetensors",
                                  "sentencepiece", "numpy", "huggingface-hub")},
                   artifacts={name: file_sha(args.model_dir / name) for name in models},
                   code={name: file_sha(Path(__file__).with_name(name)) for name in
                         ("absa_baseline.py", "absa_baseline_run.py")})
    freeze_path = run / "configuration.json"
    if args.partition == "holdout":
        frozen = json.loads(freeze_path.read_bytes())
        if frozen["binding"] != binding or frozen["development_sha256"] != file_sha(run / "development.json"):
            raise ValueError("Development configuration or artifacts changed")
        (run / "holdout-attempt").mkdir(mode=0o700)
        settings = frozen["thresholds"]
    elif freeze_path.exists() or (run / "holdout-attempt").exists():
        raise ValueError("Experiment already frozen")
    rows = read_inputs(root, args.partition)
    nli = LocalNLI(args.model_dir)
    items, scores = prepare(rows, nli)
    if args.partition == "development":
        settings, trials = select(items, scores)

    def results(work, values):
        return {method: dict(metrics=score(work, predictions), predictions=predictions)
                for method in ("lexical", "nli")
                for predictions in [predict(work, values, method, **settings)]}

    outputs = results(items, scores)
    if args.partition == "development":
        replay_items, replay_scores = prepare(rows, nli)
        if outputs != results(replay_items, replay_scores) or scores != replay_scores:
            raise ValueError("Development replay differed; refusing to freeze")
    identities = [{k: source[k] for k in ("review_id", "version_id")} for source, _ in rows]
    output_path = run / (args.partition + ".json")
    write_private(output_path, dict(identities=identities, results=outputs))
    if args.partition == "development":
        write_private(run / "development-grid.json", trials)
        write_private(freeze_path, dict(binding=binding, thresholds=settings,
                                       development_sha256=file_sha(output_path), replay_equal=True))
    print(args.partition, len(rows), "reviews; private output SHA-256", file_sha(output_path))


if __name__ == "__main__":
    main()
