"""Synthetic category V1 contract and scoring regressions."""

import unittest

from feasibility.apple_ingestion.absa_baseline_run import aspect_query, text_parts
from feasibility.apple_ingestion.absa_category_v1 import (
    category_queries, grouped_predictions, infer, judge, lexical, prediction,
    project_gold, score, sentiment_nli, validate_prediction,
)


PARENT = dict(source="apple_app_store", source_application_id="synthetic",
              source_review_id="example", review_id="11", version_id="21", version_number="1")


def entry(aspect, sentiment, target):
    return dict(aspect=aspect, sentiment=sentiment, target=target,
                reason="Private rationale", evidence=[{"text": "Private evidence"}])


def gold(*aspects, status=None, language="en"):
    return dict(PARENT, workflow_status="complete", language=language,
                annotation_status=status or ("annotated" if aspects else "no_identifiable_aspect"),
                aspects=list(aspects))


class CategoryV1Tests(unittest.TestCase):
    def test_projection_preserves_opposition_and_explicit_mixed(self):
        annotation = gold(entry("personnel_service","positive","ride comfort"),
                          entry("personnel_service","negative","driver conduct"),
                          entry("personnel_service","positive","vehicle cleanliness"),
                          entry("reliability","mixed","sync"))
        values, collapsed = project_gold(PARENT, annotation)
        self.assertEqual(values, {"personnel_service":{"positive","negative"}, "reliability":{"mixed"}})
        self.assertEqual(collapsed, 1)
        self.assertEqual(len(annotation["aspects"]), 4)

    def test_lexical_multi_aspect_and_negation(self):
        self.assertEqual(lexical("The menu is not easy, but the subscription is affordable."),
                         {"usability":{"negative"}, "pricing":{"positive"}})
        self.assertEqual(lexical("The driver was courteous. The seller was rude."),
                         {"personnel_service":{"negative","positive"}})
        self.assertEqual(lexical("Fantastic!"), {})

    def test_opposing_nli_signals_stay_separate(self):
        hypotheses = category_queries("pricing")
        values = {("review",h): float(s in {"positive","negative","unclear"})
                  for s,h in hypotheses.items()}
        self.assertEqual(sentiment_nli("review","pricing",values,0.5), {"positive","negative"})
        self.assertNotIn("mixed", hypotheses)
        self.assertEqual(sentiment_nli("review","pricing",values,1.1), set())

    def test_abstention_does_not_get_zero_aspect_credit(self):
        outputs = [dict(joint=prediction(PARENT,"run",[judge("pricing",set())]),
                        oracle=[judge("pricing",set())]),
                   dict(joint=prediction(PARENT,"run"),oracle=[])]
        metrics = score([{"pricing":{"negative"}}, {}], outputs)
        self.assertEqual(metrics["aspect"]["zero_aspect"]["tp"], 1)
        self.assertEqual(metrics["aspect"]["zero_aspect"]["fp"], 0)
        self.assertEqual(metrics["joint"]["micro"]["fn"], 1)
        self.assertEqual(metrics["errors"]["abstained_gold_categories"], 1)
        self.assertEqual(metrics["oracle"]["abstention_rate"], 1)

    def test_failed_and_out_of_scope_stay_distinct(self):
        self.assertIsNone(project_gold(PARENT,gold(status="language_out_of_scope",language="ru")))
        excluded = prediction(PARENT,"run",status="language_out_of_scope")
        self.assertEqual(score([None],[dict(joint=excluded,oracle=[])])["aspect"]["examples"], 0)
        with self.assertRaises(ValueError):
            score([{}],[dict(joint=prediction(PARENT,"run",status="failed"),oracle=[])])
        with self.assertRaises(ValueError):
            prediction(PARENT,"run",[judge("pricing",set())],status="failed")

    def test_contract_orders_and_binds_exact_version(self):
        valid = prediction(PARENT,"run",[judge("usability",["negative","positive","positive"]),
                                         judge("pricing",[])])
        self.assertEqual(valid["aspects"][0]["sentiments"], ["positive","negative"])
        with self.assertRaises(ValueError):
            validate_prediction(dict(valid,version_id="22"),PARENT)
        with self.assertRaises(ValueError):
            validate_prediction(dict(valid,aspects=list(reversed(valid["aspects"]))),PARENT)
        with self.assertRaises(ValueError):
            validate_prediction(dict(valid,aspects=[valid["aspects"][0]]*2),PARENT)
        with self.assertRaises(ValueError):
            validate_prediction(dict(valid,target="unwanted"),PARENT)

    def test_no_gold_target_evidence_or_rating_is_used_by_predictor(self):
        source = dict(PARENT,title=None,body="Easy menus.",rating=1)
        altered = dict(source,rating=5)
        annotation = gold(entry("pricing","negative","PRIVATE TARGET"))
        projection,_ = project_gold(source,annotation)
        class NLI:
            def scores(self, requests):
                pairs = list(requests)
                self.pairs.extend(pairs)
                return {p: float(p[1] in {aspect_query("usability"),
                                           category_queries("usability")["positive"]}) for p in pairs}
            pairs = []
        nli = NLI()
        texts = [text_parts(source)]
        self.assertEqual(texts,[text_parts(altered)])
        inferred = infer(texts,[set(projection)],nli,0.35)
        for text,h in nli.pairs:
            self.assertEqual(text,"\nEasy menus.")
            self.assertNotIn("PRIVATE",h)
            self.assertNotIn("Private",h)
        output = grouped_predictions([source],texts,[set(projection)],"nli","run",inferred,0.5)[0]
        self.assertEqual(output["joint"]["aspects"],[judge("usability",["positive"])])
        self.assertEqual(output["oracle"],[judge("pricing",[])])
