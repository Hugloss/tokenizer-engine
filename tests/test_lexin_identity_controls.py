import unittest
from types import SimpleNamespace
from experiments.lexin_identity_controls import LexicalEntry,freeze_pairs,score_pairs


class TestIdentity(unittest.TestCase):
    def test_pairs_require_separate_same_category_source_ids(self):
        rows=(LexicalEntry("zzxqkarl","n","1","1","1"),
              LexicalEntry("zzxqkarn","n","2","2","2"),
              LexicalEntry("zzxqkarp","n","3","3","2"),
              LexicalEntry("zzxqkars","adj","4","4","4"),
              LexicalEntry("zzxqkarm","n","5","5","5"))
        primary=SimpleNamespace(partition_of=lambda w:"heldout" if w=="zzxqkarm" else None)
        pairs,strata,report=freeze_pairs(rows,exposure=(),primary=primary)
        self.assertEqual(len(pairs),1)
        self.assertEqual(strata,("edit_one",))
        self.assertEqual(report["dispositions"]["primary_graph"],1)
        entries={w:"noun" for p in pairs for w in p}
        result=score_pairs(pairs,strata,entries)
        self.assertEqual(result["productive"]["all"]["resolved"],1)
        self.assertEqual(result["productive"]["all"]["false_merges"],0)
