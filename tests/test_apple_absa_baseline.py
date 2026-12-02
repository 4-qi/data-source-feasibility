"""Synthetic-only tests for split and ABSA scoring contracts."""

import unittest

from feasibility.apple_ingestion.absa_baseline import label_scores, split_reviews, tuple_scores
from feasibility.apple_ingestion.absa_baseline_run import (
    lexical_sentiment, polarity, sentiment_queries, targets, text_parts,
)


class BaselineTests(unittest.TestCase):
    def test_local_rules_abstain_and_separate_clause_polarity(self):
        self.assertEqual(targets("Fantastic!"), [])
        self.assertEqual(lexical_sentiment("Not easy to use.", "easy to use"), "negative")
        text = "The menu is easy to use, but the subscription is expensive."
        found = targets(text)
        self.assertEqual({entry["aspect"] for entry in found}, {"usability", "pricing"})
        self.assertEqual(lexical_sentiment(text, "menu"), "positive")
        self.assertEqual(lexical_sentiment(text, "subscription"), "negative")
        self.assertEqual(lexical_sentiment(text, "delivery"), "unclear")

    def test_model_payloads_omit_metadata_and_gold_judgment(self):
        row = dict(title=None, body="Easy menus.", rating=1, version_id="1")
        self.assertEqual(text_parts(row), text_parts(dict(row, rating=5, version_id="2")))
        entry = dict(aspect="usability", target="menus")
        self.assertEqual(sentiment_queries(entry), sentiment_queries(
            dict(entry, sentiment="negative", evidence=["secret"], reason="secret")
        ))
        self.assertEqual(polarity((0.9, 0.9, 0.1), 0.8), "mixed")
        self.assertEqual(polarity((0.1, 0.1, 0.9), 0.8), "neutral")
        self.assertEqual(polarity((0.1, 0.1, 0.1), 0.8), "unclear")

    def test_split_is_order_independent_and_rating_blind(self):
        rows = [
            dict(source="synthetic", source_application_id=str(app),
                 source_review_id=str(review), rating=1, version_id="1")
            for app in range(8) for review in range(10)
        ]
        split = split_reviews(rows)
        changed = [dict(row, rating=5, version_id="2") for row in reversed(rows)]
        self.assertEqual(split, split_reviews(changed))
        self.assertEqual(list(split.values()).count("holdout"), 16)
        for app in range(8):
            self.assertEqual(sum(part == "holdout" for key, part in split.items()
                                 if key[1] == str(app)), 2)
        with self.assertRaises(ValueError):
            split_reviews([*rows, changed[0]])

    def test_aspect_scoring_preserves_empty_and_multi_aspect_reviews(self):
        result = label_scores([
            ({"usability", "reliability"}, {"usability"}),
            (set(), {"pricing"}), ({"pricing"}, set()), (set(), set()),
        ], ("usability", "reliability", "pricing", "other"))
        self.assertEqual(result["exact_match"], 0.25)
        self.assertEqual((result["micro"]["tp"], result["micro"]["fp"], result["micro"]["fn"]),
                         (1, 1, 2))
        self.assertEqual(result["zero_aspect"]["f1"], 0.5)
        self.assertIsNone(result["by_label"]["other"]["f1"])

    def test_oracle_sentiment_scores_entries_and_tracks_unsupported_classes(self):
        result = label_scores([
            ({"positive"}, {"positive"}), ({"negative"}, {"mixed"}),
        ], ("positive", "negative", "neutral", "mixed", "unclear"))
        self.assertEqual(result["macro_supported"]["f1"], 0.5)
        self.assertEqual(result["by_label"]["mixed"]["fp"], 1)
        self.assertIsNone(result["by_label"]["mixed"]["recall"])
        with self.assertRaises(ValueError):
            label_scores([({"positive"}, {"wrong"})], ("positive",))

    def test_joint_scoring_does_not_merge_targets(self):
        def entry(target, sentiment):
            return dict(aspect="quality", target_domain="product", target=target,
                        sentiment=sentiment)

        gold = [entry("screen size", "negative"), entry("speakers", "positive"),
                entry("case", "positive")]
        predictions = [entry(" SCREEN  SIZE ", "negative"),
                       entry("speakers", "negative"), entry("battery", "positive")]
        result = tuple_scores([(gold, predictions)])
        self.assertEqual(result["errors"],
                         dict(missing_target=1, extra_target=1, wrong_sentiment=1))
        self.assertEqual(result["tuples"]["f1"], 1 / 3)
        with self.assertRaises(ValueError):
            tuple_scores([(gold, [predictions[0], gold[0]])])
