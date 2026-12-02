"""Synthetic-only tests for the localization and canonical mapping study."""

import json
import unittest
from unittest.mock import patch

from feasibility.apple_ingestion.absa_localization_mapping import (
    map_target, phrases, proxy_stats, run, selected_objects,
)


class LocalizationTests(unittest.TestCase):
    def test_excluded_objects_are_not_decoded(self):
        raw = json.dumps([{"nested": [{"s": '} \\" [{'}]}, {"selected": "yes"}, {"skip": 1}]).encode()
        with patch("feasibility.apple_ingestion.absa_localization_mapping.json.loads",
                   wraps=json.loads) as decode:
            self.assertEqual(list(selected_objects(raw, {1})), [(1, {"selected": "yes"})])
            decode.assert_called_once_with(b'{"selected": "yes"}')

    def test_phrase_offsets_and_contrast(self):
        body = "👍 The navigation menu is clear, but ride fares are not affordable."
        found = phrases(dict(title=None, body=body))
        self.assertIn("navigation menu", {e["phrase"] for e in found})
        self.assertIn("ride fares", {e["phrase"] for e in found})
        for e in found:
            self.assertEqual(body[e["start"]:e["end"]], e["phrase"])

    def test_rule_requires_context_and_matching_association(self):
        row = dict(aspect="reliability", target_domain="app", phrase="shared list",
                   context="The shared list does not update.")
        self.assertEqual(map_target(row)["canonical"], "shared list synchronization")
        self.assertIsNone(map_target(dict(row, context="The shared list."))["canonical"])
        self.assertIsNone(map_target(dict(row, target_domain="transaction"))["canonical"])

    def test_shared_evidence_does_not_double_credit_one_phrase(self):
        span = dict(field="body", start=0, end=12)
        gold = [dict(evidence=[span]), dict(evidence=[span])]
        counts, _ = proxy_stats(gold, [dict(field="body", start=4, end=8)])
        self.assertEqual((counts["union"], counts["unique_count"], counts["ambiguous_overlap"]),
                         (2, 1, 1))
        self.assertEqual(counts["association_eligible"], 0)

    def test_prediction_accepts_only_source_and_predicted_categories(self):
        class Scorer:
            def scores(self, pairs):
                return {p: 0.8 if "navigation" in p[1] and "ease of using" in p[1] else 0.01
                        for p in pairs}

        row = dict(title="", body="The navigation menu is clear.")
        _, methods, _, _ = run([row], [{"usability"}], Scorer(),
                               dict(aspect_cutoff=0.35, sentiment_cutoff=0.90))
        self.assertEqual(methods["conditioned"][0][0]["aspect"], "usability")
        self.assertEqual(methods["conditioned"][0][0]["sentiment"], "unclear")
