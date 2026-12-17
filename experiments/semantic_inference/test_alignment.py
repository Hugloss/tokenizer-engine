import itertools
import unittest
from alignment import evaluate_cases, paired_cases

class AlignmentTests(unittest.TestCase):
    def test_permutations(self):
        gold = (("a",0),("b",1),("c",2))
        baseline = (("a",1),("b",1),("c",2))
        challenger = (("a",0),("b",0),("c",2))
        labels = (0,1,2)
        expected = paired_cases(gold,baseline,challenger,labels)
        self.assertEqual(expected, dict(n=3,both_correct=1,corrected=1,regressed=1,both_wrong=0,net_correct=0))
        for g,b,c in itertools.product(*(itertools.permutations(x) for x in (gold,baseline,challenger))):
            self.assertEqual(paired_cases(g,b,c,labels),expected)
            self.assertEqual(evaluate_cases(g,b,labels),evaluate_cases(gold,baseline,labels))
    def test_invalid(self):
        gold = (("a",0),("b",1))
        for bad in ((), (("a",0),), (("a",0),("c",1)), (("a",0),("a",1)), (("",0),("b",1)), ((1,0),("b",1)), (("a",2),("b",1))):
            with self.assertRaises(ValueError):
                evaluate_cases(gold,bad,(0,1))
            with self.assertRaises(ValueError):
                paired_cases(gold,gold,bad,(0,1))
            with self.assertRaises(ValueError):
                paired_cases(gold,bad,gold,(0,1))
    def test_duplicate_reference(self):
        with self.assertRaises(ValueError):
            evaluate_cases((("a",0),("a",1)),(("a",0),),(0,1))
