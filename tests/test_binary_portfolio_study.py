"""WSD018 authored evaluation-contract tests, no publisher gold access."""

import copy
import inspect
import unittest

from experiments.swewic_binary_portfolio import benchmark as study
from tokenizer_engine.binary_vote_portfolio import BinaryVote


def dev_metric(*, tp=65, fp=30):
    """Fictional 250/250 development confusion table."""
    tn=250-fp
    return {
        "n":500,"positive":250,"negative":250,
        "tp":tp,"fp":fp,"tn":tn,"fn":250-tp,
        "selected":500,"abstained":0,
        "correct":tp+tn,
    }


def all_dev_metrics(**updates):
    original=dev_metric()
    return {name:dict(updates.get(name,original))
            for name in study.PORTFOLIOS}


class PortfolioStudyContractTests(unittest.TestCase):
    def test_exact_predeclared_eight_policies(self):
        self.assertEqual(study.PORTFOLIOS,(
            "word_reference","char_reference","blend_reference",
            "positive_union","positive_intersection","majority",
            "unanimous","word_char_agreement",
        ))
        self.assertEqual(set(study.NAME_TO_POLICY),set(study.PORTFOLIOS))
        self.assertEqual(study.GATE_CORRECT,5)
        self.assertEqual(study.GATE_SAME_TP,10)
        self.assertEqual(study.GATE_FP_ADDITIONAL,10)
        self.assertEqual(study.FROZEN_DUPLICATE_ID,"test:455")

    def test_never_select_from_test_or_by_selected_only_precision(self):
        metrics=all_dev_metrics()
        selected=study.select_dev_only(metrics)
        self.assertEqual(selected["selected"],"char_reference")
        self.assertFalse(selected["dev_gate_passed"])
        self.assertEqual(set(inspect.signature(study.select_dev_only).parameters),
                         {"dev_metrics"})

    def test_dev_only_gain_passes_exact_three_guards(self):
        metrics=all_dev_metrics(majority=dev_metric(tp=80,fp=35))
        selected=study.select_dev_only(metrics)
        self.assertEqual(selected["selected"],"majority")
        self.assertEqual(selected["eligible"],["majority"])
        self.assertTrue(selected["dev_gate_passed"])

    def test_large_positive_recall_with_excess_false_positives_fails(self):
        metrics=all_dev_metrics(positive_union=dev_metric(tp=93,fp=45))
        result=study.select_dev_only(metrics)
        self.assertEqual(result["selected"],"char_reference")
        self.assertFalse(result["eligible"])

    def test_better_total_with_same_recall_regression_fails(self):
        metrics=all_dev_metrics(positive_intersection=dev_metric(tp=67,fp=20))
        result=study.select_dev_only(metrics)
        self.assertEqual(result["selected"],"char_reference")

    def test_candidate_exact_tie_break_is_predeclared(self):
        good=dev_metric(tp=81,fp=39)
        metrics=all_dev_metrics(
            majority=good,positive_union=good,
            positive_intersection=good,
        )
        result=study.select_dev_only(metrics)
        self.assertEqual(result["selected"],"majority")

    def test_incomplete_or_forged_development_score_fail_closed(self):
        metrics=all_dev_metrics()
        del metrics["word_char_agreement"]
        with self.assertRaises(ValueError):
            study.select_dev_only(metrics)
        metrics=all_dev_metrics()
        metrics["char_reference"]["correct"]=500
        with self.assertRaises(ValueError):
            study.select_dev_only(metrics)
        metrics=all_dev_metrics()
        metrics["majority"]["selected"]=490
        with self.assertRaises(ValueError):
            study.select_dev_only(metrics)

    def test_vote_only_predictor_does_not_accept_gold_labels(self):
        self.assertEqual(
            set(inspect.signature(study.predict).parameters),
            {"case_id","original_votes"},
        )
        inputs={"word_idf":False,"char_idf":True,"blend_50_50":False}
        got=study.predict("synthetic:1",inputs)
        self.assertEqual(got["votes"],[False,True,False])
        names=study.PORTFOLIOS
        self.assertEqual(got["predictions"][names.index("char_reference")],True)
        self.assertEqual(got["predictions"][names.index("majority")],False)
        self.assertIsNone(got["predictions"][names.index("unanimous")])
        self.assertIsNone(got["predictions"][names.index("word_char_agreement")])
        self.assertNotIn("gold_same",got)
        self.assertNotIn("text",got)
        self.assertNotIn("case_group",got)

    def test_source_rows_score_correctness_and_selective_coverage(self):
        rows=[]
        for i,(gold,votes) in enumerate((
            (True,{"word_idf":True,"char_idf":True,"blend_50_50":False}),
            (True,{"word_idf":False,"char_idf":False,"blend_50_50":False}),
            (False,{"word_idf":True,"char_idf":False,"blend_50_50":False}),
            (False,{"word_idf":False,"char_idf":False,"blend_50_50":False}),
        ),1):
            rows.append({**study.predict(f"fake:{i}",votes),"gold_same":gold})
        expected=study._score(rows,"char_reference")
        self.assertEqual((expected["tp"],expected["tn"],
                          expected["fp"],expected["fn"]),(1,2,0,1))
        self.assertEqual(expected["correct"],3)
        self.assertEqual(expected["full_accuracy"],0.75)
        self.assertEqual(expected["same_recall_full"],0.5)
        self.assertEqual(expected["different_specificity_full"],1.0)
        self.assertEqual(expected["full_coverage"],1.0)
        unanimity=study._score(rows,"unanimous")
        self.assertEqual(unanimity["selected"],2)
        self.assertEqual(unanimity["abstained"],2)
        self.assertEqual(unanimity["same_coverage"],0.5)
        self.assertEqual(unanimity["different_coverage"],0.5)
        self.assertEqual(unanimity["correct"],1)
        self.assertEqual(unanimity["full_accuracy"],0.25)
        self.assertEqual(unanimity["selected_accuracy"],0.5)

    def test_original_input_is_never_mutated_or_normalized(self):
        original={"word_idf":False,"char_idf":True,"blend_50_50":True}
        untouched=copy.deepcopy(original)
        a=study.predict("Å:🧪",original)
        b=study.predict("Å:🧪",untouched)
        self.assertEqual(original,untouched)
        self.assertEqual(a,b)
        self.assertEqual(len(a["vote_source_sha256"]),64)

    def test_missing_and_invented_source_model_predictions_rejected(self):
        for bad in (
            {"word_idf":True,"char_idf":True},
            {"word_idf":True,"char_idf":True,"blend_50_50":True,"oracle":True},
            {"word_idf":True,"char_idf":True,"blend_50_50":1},
        ):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                study.predict("source:1",bad)


if __name__=="__main__":
    unittest.main()
