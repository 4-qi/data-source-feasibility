"""Offline split and scoring primitives for the internal ABSA baseline."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
import unicodedata


SEED = "apple-absa-baseline-split/v1"


def review_key(record):
    return tuple(record[k] for k in ("source", "source_application_id", "source_review_id"))


def split_reviews(records):
    """Assign two whole reviews per app without reading labels or text."""
    groups = defaultdict(list)
    seen = set()
    for record in records:
        key = review_key(record)
        if key in seen:
            raise ValueError("Duplicate stable review identity")
        seen.add(key)
        groups[key[:2]].append(key)
    if len(groups) != 8 or any(len(group) != 10 for group in groups.values()):
        raise ValueError("Expected eight groups of ten reviews")

    def rank(key):
        encoded = json.dumps([SEED, *key], ensure_ascii=False, separators=(",", ":"))
        return sha256(encoded.encode("utf-8")).digest(), key

    holdout = {key for group in groups.values() for key in sorted(group, key=rank)[:2]}
    return {key: "holdout" if key in holdout else "development" for key in sorted(seen)}


def prf(tp, fp, fn):
    return dict(tp=tp, fp=fp, fn=fn, support=tp + fn,
                precision=tp / (tp + fp) if tp + fp else None,
                recall=tp / (tp + fn) if tp + fn else None,
                f1=2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None)


def label_scores(pairs, labels):
    """Score aligned pairs of Gold/predicted label sets."""
    counts = {label: [0, 0, 0] for label in labels}
    exact = total = empty = empty_predicted = empty_correct = 0
    for gold, predicted in pairs:
        if (gold | predicted) - counts.keys():
            raise ValueError("Label outside the scoring vocabulary")
        total += 1
        exact += gold == predicted
        empty += not gold
        empty_predicted += not predicted
        empty_correct += not gold and not predicted
        for i, labels_at_index in enumerate((gold & predicted, predicted - gold, gold - predicted)):
            for label in labels_at_index:
                counts[label][i] += 1
    by_label = {label: prf(*values) for label, values in counts.items()}
    macro = {}
    for metric in ("precision", "recall", "f1"):
        supported = [row[metric] or 0.0 for row in by_label.values() if row["support"]]
        macro[metric] = sum(supported) / len(supported) if supported else None
    return dict(by_label=by_label, micro=prf(*(sum(v[i] for v in counts.values())
                                             for i in range(3))),
                macro_supported=macro, exact_match=exact / total if total else None,
                examples=total, zero_aspect=prf(empty_correct, empty_predicted - empty_correct,
                                               empty - empty_correct))


def target_key(entry):
    target = " ".join(unicodedata.normalize("NFC", entry["target"].casefold()).split())
    if not target:
        raise ValueError("Targets must be nonempty")
    return entry["aspect"], entry["target_domain"], target


def tuple_scores(pairs):
    """Score joint tuples and separate target misses from polarity errors."""
    errors = Counter(missing_target=0, extra_target=0, wrong_sentiment=0)
    tp = fp = fn = 0
    for gold, predicted in pairs:
        def index(entries):
            result = {}
            for entry in entries:
                key = target_key(entry)
                if key in result:
                    raise ValueError("Duplicate normalized target in one review")
                result[key] = entry["sentiment"]
            return result

        g, p = index(gold), index(predicted)
        missing, extra = len(g.keys() - p.keys()), len(p.keys() - g.keys())
        shared = g.keys() & p.keys()
        wrong = sum(g[key] != p[key] for key in shared)
        errors.update(missing_target=missing, extra_target=extra, wrong_sentiment=wrong)
        tp += len(shared) - wrong
        fp += extra + wrong
        fn += missing + wrong
    return dict(tuples=prf(tp, fp, fn), errors=dict(errors))
