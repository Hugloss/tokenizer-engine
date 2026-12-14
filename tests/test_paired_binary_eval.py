"""WSD007: independent finite paired-oracle, no rescan and integrity tests."""
from dataclasses import FrozenInstanceError
from fractions import Fraction
from itertools import product
import math
import unittest

from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    BinaryEvaluationSnapshot, BinaryPairedComparison,
    prepare_binary_evaluation, compare_binary_evaluations,
)


def wrap(values, scope="fictional-version-1"):
    return prepare_binary_evaluation(
        (PairOutcome(f"case:{i}", gold, predicted)
         for i, (gold, predicted) in enumerate(values)), scope
    )


class SingleRead:
    def __init__(self, rows):
        self.rows=tuple(rows)
        self.calls=0

    def __iter__(self):
        self.calls+=1
        if self.calls!=1:
            raise AssertionError("source read twice")
        yield from self.rows


class ExactPairedEvidenceControls(unittest.TestCase):
    def test_exact_paired_small_oracle_with_selected_and_abstained(self):
        decisions=(True,False,None)
        possible=tuple(product((False,True),decisions,decisions))
        compared=0
        for a,b in product(possible,repeat=2):
            first=wrap(((a[0],a[1]),(b[0],b[1])))
            second=wrap(((a[0],a[2]),(b[0],b[2])))
            result=compare_binary_evaluations(first,second)
            both=sum(x[1] is not None and x[2] is not None for x in (a,b))
            left=sum(x[1] is not None and x[1] is x[0] for x in (a,b))
            right=sum(x[2] is not None and x[2] is x[0] for x in (a,b))
            a_only=sum(x[1] is x[0] and x[2] is not x[0] and
                       x[2] is not None for x in (a,b))
            b_only=sum(x[2] is x[0] and x[1] is not x[0] and
                       x[1] is not None for x in (a,b))
            self.assertEqual((result.total,result.both_selected,
                              result.first_correct_total,result.second_correct_total,
                              result.first_only_correct,result.second_only_correct),
                             (2,both,left,right,a_only,b_only))
            self.assertEqual(result.exact_two_sided_p,
                             Fraction(min(2*sum(math.comb(a_only+b_only,k)
                                 for k in range(min(a_only,b_only)+1)),
                                 2**(a_only+b_only)),2**(a_only+b_only)))
            compared+=1
        self.assertEqual(compared,len(possible)**2)  # 324 independent small cases

    def test_one_source_iteration_and_reusable_public_lookup(self):
        originals=SingleRead((PairOutcome("å:1",True,True),
                              PairOutcome("🐎:2",False,None)))
        other=SingleRead((PairOutcome("🐎:2",False,False),
                          PairOutcome("å:1",True,False)))
        first=prepare_binary_evaluation(originals,"source-v1")
        second=prepare_binary_evaluation(other,"source-v1")
        self.assertEqual((originals.calls,other.calls),(1,1))
        self.assertIsInstance(first,BinaryEvaluationSnapshot)
        self.assertEqual(first.case_ids,("å:1","🐎:2"))
        self.assertEqual(first.by_case_id["å:1"].gold_same,True)
        with self.assertRaises(TypeError):
            first.by_case_id["å:1"]=PairOutcome("å:1",True,False)
        for _ in range(10):
            result=compare_binary_evaluations(first,second)
            self.assertEqual(result.net_second_minus_first,0)
        self.assertEqual((originals.calls,other.calls),(1,1))

    def test_same_case_diff_model_pair_numbers_and_exact_p(self):
        gold=(True,False,True,False,True,False,True,False)
        first=(True,False,True,True,False,False,True,True)
        second=(False,False,True,False,True,True,False,False)
        a=wrap(tuple(zip(gold,first)))
        b=wrap(tuple(zip(gold,second)))
        outcome=compare_binary_evaluations(a,b)
        swapped=compare_binary_evaluations(b,a)
        self.assertEqual(outcome.both_selected,8)
        self.assertEqual(outcome.exact_two_sided_p,swapped.exact_two_sided_p)
        self.assertEqual(outcome.first_only_correct,swapped.second_only_correct)
        self.assertEqual(outcome.second_only_correct,swapped.first_only_correct)
        self.assertEqual(outcome.net_second_minus_first,
                         -swapped.net_second_minus_first)
        self.assertEqual(sum((outcome.both_correct,outcome.first_only_correct,
                              outcome.second_only_correct,outcome.both_wrong)),8)

    def test_all_abstain_has_full_denominator_no_quality_win(self):
        a=wrap(((True,None),(False,None),(True,None)))
        b=wrap(((True,None),(False,None),(True,None)))
        result=compare_binary_evaluations(a,b)
        self.assertEqual((result.total,result.both_selected,result.both_abstained),
                         (3,0,3))
        self.assertEqual(result.first_correct_total,0)
        self.assertEqual(result.second_correct_total,0)
        self.assertEqual(result.exact_two_sided_p,Fraction(1,1))

    def test_one_sided_coverage_not_silently_discarded(self):
        a=wrap(((True,True),(False,None),(True,False),(False,None)))
        b=wrap(((True,None),(False,False),(True,None),(False,None)))
        result=compare_binary_evaluations(a,b)
        self.assertEqual((result.both_selected,result.first_only_selected,
                          result.second_only_selected,result.both_abstained),
                         (0,2,1,1))
        self.assertEqual(result.first_correct_total,1)
        self.assertEqual(result.second_correct_total,1)
        self.assertEqual(result.exact_two_sided_p,Fraction(1,1))

    def test_scope_case_id_and_original_gold_drift_rejected(self):
        left=wrap(((True,True),(False,False)),scope="source-v1")
        for right in (
            wrap(((True,True),(False,False)),scope="other-source"),
            wrap(((False,True),(False,False)),scope="source-v1"),
            prepare_binary_evaluation((PairOutcome("case:0",True,True),
                                       PairOutcome("different-case",False,False)),"source-v1"),
            wrap(((True,True),),scope="source-v1"),
        ):
            with self.subTest(diff=right),self.assertRaises(ValueError):
                compare_binary_evaluations(left,right)

    def test_invalid_budget_ids_types_and_duplicate_rejected(self):
        for rows in (
            (), (PairOutcome("a",True,True),PairOutcome("a",False,False)),
            (PairOutcome("",True,True),), (PairOutcome("bad\ud800",True,True),),
            (PairOutcome("a",1,True),), (PairOutcome("a",True,0),),
            (object(),),
        ):
            with self.subTest(rows=repr(rows)),self.assertRaises(ValueError):
                prepare_binary_evaluation(rows,"source-v1")
        for value in (0,-1,True,1000001):
            with self.assertRaises(ValueError):
                prepare_binary_evaluation((PairOutcome("a",True,True),),
                                          "source-v1",max_rows=value)
        with self.assertRaises(TypeError):
            prepare_binary_evaluation(123,"source-v1")
        with self.assertRaises(ValueError):
            prepare_binary_evaluation((PairOutcome("a",True,True),)," ")
        with self.assertRaises(ValueError):
            prepare_binary_evaluation((PairOutcome("a"*50,True,True),),
                                      "source-v1",max_case_id_utf8_bytes=10)

    def test_exact_discordance_budget_rejected_without_faking_p(self):
        gold=tuple(i%2==0 for i in range(100))
        left=wrap(tuple((g,g) for g in gold))
        right=wrap(tuple((g,not g) for g in gold))
        with self.assertRaisesRegex(ValueError,"budget_exceeded"):
            compare_binary_evaluations(left,right,max_exact_discordants=99)
        result=compare_binary_evaluations(left,right,max_exact_discordants=100)
        self.assertEqual(result.exact_two_sided_p,Fraction(1,2**99))
        self.assertEqual((result.first_only_correct,result.second_only_correct),
                         (100,0))

    def test_hash_and_frozen_dataclasses_preserve_public_evidence(self):
        a=wrap(((True,True),(False,None)))
        b=wrap(((False,None),(True,True)))
        self.assertNotEqual(a.gold_sha256,b.gold_sha256)
        self.assertEqual(len(a.decision_sha256),64)
        with self.assertRaises(FrozenInstanceError):
            a.scope="changed"
        result=compare_binary_evaluations(a,a)
        self.assertIsInstance(result,BinaryPairedComparison)
        with self.assertRaises(FrozenInstanceError):
            result.total=100

    def test_plain_bools_not_confused_with_integer_probabilities(self):
        with self.assertRaises(ValueError):
            prepare_binary_evaluation((PairOutcome("a",True,1),),"scope")
        with self.assertRaises(ValueError):
            prepare_binary_evaluation((PairOutcome("a",0,False),),"scope")


if __name__=="__main__":
    unittest.main()
