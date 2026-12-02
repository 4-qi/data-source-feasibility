"""Synthetic checks for the development-only target study."""

import unittest

from feasibility.apple_ingestion.absa_target_study import diagnostic, extract, occurrences, unique


def entry(target, aspect="usability", domain="app"):
    return dict(target=target, aspect=aspect, target_domain=domain, sentiment="positive")


class TargetStudyTests(unittest.TestCase):
    def test_spans_are_original_and_distinct_across_contrast(self):
        row = dict(title=None, body="👍 The search bar is easy, but the ride fare is expensive.")
        found = occurrences(row, True)
        self.assertTrue(any(e["target"] == "search bar" for e in found))
        self.assertTrue(any(e["target"] == "ride fare" for e in found))
        for e in found:
            self.assertEqual(row[e["field"]][e["start"]:e["end"]], e["target"])

    def test_equivalence_is_unique_and_never_crosses_a_domain(self):
        gold = [dict(entry("the menu"), evidence=[])]
        self.assertEqual(diagnostic(gold, [entry("menus")], [])["normalized"], 1)
        self.assertEqual(diagnostic(gold, [entry("menus", domain="transaction")], [])["normalized"], 0)
        self.assertEqual(diagnostic(gold, [entry("menus"), entry("menu")], [])["normalized"], 0)

    def test_exact_claim_has_priority_and_evidence_conflict_is_not_credit(self):
        gold = [dict(entry("menu"), evidence=[dict(field="title", start=0, end=4)])]
        wrong = dict(entry("layout", "functionality"), field="title", start=0, end=4)
        self.assertEqual(diagnostic(gold, [wrong], [wrong])["gold_events"][0][1],
                         "aspect_or_domain_conflict")
        self.assertEqual(diagnostic(gold, [entry("menu"), entry("menus")], [])["exact"], 1)

    def test_clause_screening_uses_no_gold_and_does_not_change_polarity(self):
        source = dict(title="", body="The search bar is easy.")
        class Scorer:
            def scores(self, pairs):
                self.pairs = pairs
                return dict.fromkeys(pairs, 0.1)
        scorer = Scorer()
        expanded, methods, _, _ = extract([source], scorer, 0.35, 0.90)
        self.assertEqual(len(methods["phrases"][0]), len(unique(expanded[0])))
        self.assertEqual(methods["clause_nli"], [[]])
        self.assertTrue(all(e["sentiment"] == "unclear" for e in methods["phrases"][0]))
        self.assertTrue(all(premise.strip() in source["body"] for premise, _ in scorer.pairs))
