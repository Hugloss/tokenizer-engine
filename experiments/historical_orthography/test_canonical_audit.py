import unittest
from qualify import audit, canonical_audit, evaluate

class CanonicalAuditTests(unittest.TestCase):
    def test_equivalent(self):
        a=[("ä","å")]; b=[("a\u0308","a\u030a")]
        self.assertFalse(audit(a,b)["identical_row_multiset"])
        self.assertTrue(canonical_audit(a,b)["identical_row_multiset"])
        self.assertEqual(b,[("a\u0308","a\u030a")])
        self.assertEqual(evaluate(a,b)["memorizer"]["unseen"]["total"],1)
    def test_not_compatibility_folded(self):
        self.assertFalse(canonical_audit([("ﬁ","fi")],[("fi","fi")])["identical_row_multiset"])
    def test_not_case_folded(self):
        self.assertFalse(canonical_audit([("Å","Å")],[("å","å")])["identical_row_multiset"])

if __name__=="__main__": unittest.main()
