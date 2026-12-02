"""Synthetic regressions for review-level calibration decisions."""

import unittest

from feasibility.apple_ingestion.absa_calibration_study import (
    check_promotion, decide, detector_queries, folds, head_queries, overrides_for,
)


class CalibrationTests(unittest.TestCase):
    def test_folds_block_by_app_and_ignore_labels_and_order(self):
        rows = [dict(source="synthetic",source_application_id=str(a),source_review_id=str(r))
                for a in range(8) for r in range(7)]
        partition = folds(rows)
        self.assertEqual(sorted(i for fold in partition for i in fold),list(range(len(rows))))
        self.assertLessEqual(max(map(len,partition))-min(map(len,partition)),1)
        reversed_rows = [dict(row,label="irrelevant") for row in reversed(rows)]
        def keys(records, bins):
            return [{(records[i]["source_application_id"],records[i]["source_review_id"]) for i in b}
                    for b in bins]
        self.assertEqual(keys(rows,partition),keys(reversed_rows,folds(reversed_rows)))
        with self.assertRaises(ValueError):
            folds([*rows,rows[0]])

    def test_neutral_guard_retains_neutral_without_polarity(self):
        self.assertEqual(decide("guarded",{"neutral":0.95,"positive":0.2},0.9),{"neutral"})
        self.assertEqual(decide("guarded",{"neutral":0.99,"positive":0.95},0.9),{"positive"})
        self.assertEqual(decide("specific",{"request":0.91,"negative":0.2},0.9),{"neutral"})
        self.assertEqual(decide("specific",{"positive":0.95,"negative":0.94,"factual":0.92},0.9),
                         {"positive","negative"})
        self.assertEqual(decide("specific",{"request":0.2},0.9),set())

    def test_hypotheses_are_category_only_and_request_not_a_negative_branch(self):
        qs = detector_queries("experience","functionality")
        self.assertEqual(len(qs),3)
        self.assertTrue(qs[1].startswith("The reviewer describes a problem"))
        self.assertTrue(qs[2].startswith("The reviewer factually mentions or requests"))
        self.assertIn("request",head_queries("specific","functionality"))
        self.assertNotIn("mixed",head_queries("specific","functionality"))

    def test_category_threshold_support_gate(self):
        # Threshold search must never look at a category without adequate support.
        self.assertEqual(overrides_for([{}]*8,list(range(8)),[{"quality":set()}]*4+[{}]*4,
                                       "original",0.35),{})

    def test_promotion_is_not_joint_f1_only(self):
        def metrics(fp, precision, neutral, joint):
            return dict(aspect=dict(micro=dict(fp=fp,precision=precision),zero_aspect=dict(f1=0.5)),
                        oracle=dict(by_label=dict(neutral=dict(fp=neutral))),
                        joint=dict(micro=dict(f1=joint)))
        old,new = metrics(5,0.7,3,0.4),metrics(14,0.5,0,0.5)
        checks = check_promotion(old,new,[old]*5,[new]*5)
        self.assertTrue(checks["pair_gain"])
        self.assertFalse(checks["extra_categories"])
        self.assertFalse(checks["precision"])
