"""Synthetic segmentation, pooling, and fold-isolation checks."""

import unittest

from feasibility.apple_ingestion.absa_alternative_detection import (
    GRID, METHODS, aggregate, choose, clauses, evaluate_oof, sentences,
)
from feasibility.apple_ingestion.absa_category_v1 import CATEGORIES


class AlternativeDetectionTests(unittest.TestCase):
    def test_original_negation_and_conjunction_are_retained(self):
        source = dict(title=None, body="The menus are not clear, but subscription fees are affordable.")
        units = sentences(source)
        self.assertEqual(units,[source["body"]])
        self.assertEqual(clauses(units),["The menus are not clear", "but subscription fees are affordable."])
        self.assertEqual(clauses(["The refund was late and the refund amount was wrong."]),
                         ["The refund was late and the refund amount was wrong."])

    def test_context_dependent_and_short_passages_are_not_split(self):
        self.assertEqual(clauses(["My order arrived very late, but it was still missing parts."]),
                         ["My order arrived very late, but it was still missing parts."])
        self.assertEqual(clauses(["Love it; not today."]),["Love it; not today."])
        self.assertEqual(sentences(dict(title="",body="Fine!")),["Fine!"])
        self.assertEqual(sentences(dict(title="",body="Dr. Bell helped. The fee was too high.")),
                         ["Dr. Bell helped.", "The fee was too high."])

    def test_pooling_rules_keep_single_unit_and_dampen_isolated_peaks(self):
        self.assertEqual(aggregate(0.2,[]),(0.2,0.2,0.2))
        self.assertEqual(aggregate(0.2,[0.8]),(0.8,0.8,0.5))
        self.assertEqual(aggregate(0.2,[0.8,0.1]),(0.8,0.2,0.5))

    def test_validation_labels_do_not_change_their_fold_threshold(self):
        rows = [dict(source="apple_app_store",source_application_id="test",source_review_id=str(i),
                     review_id=str(i+1),version_id=str(i+2),version_number="1") for i in range(3)]
        det = [{m:{a:v if a=="quality" else 0.0 for a in CATEGORIES} for m in METHODS}
               for v in (0.3,0.8,0.5)]
        heads = [{"guarded":{a:{"positive":1.0} for a in CATEGORIES}} for _ in rows]
        one = [{"quality":{"positive"}},{},{"quality":{"positive"}}]
        two = [{},*one[1:]]
        split = [[0],[1],[2]]
        _,f1,_ = evaluate_oof(rows,one,(det,heads,0),split,"sentence_max")
        _,f2,_ = evaluate_oof(rows,two,(det,heads,0),split,"sentence_max")
        self.assertEqual(f1[0]["cutoff"],f2[0]["cutoff"])
        self.assertIn(choose(one,det,[1,2],"sentence_max"),GRID)
