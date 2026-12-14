"""EXP008 independent fixture and metric invariants; no test-informed fitting."""
import unittest

from fixture import make_fixture
from benchmark import ARMS, greedy_exact, summarize
from tokenizer_engine.compounds import CompoundTokenizer


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lexicon,cls.splits=make_fixture()

    def test_disjoint_forms_and_nonempty_categories(self):
        seen=set()
        for split,rows in self.splits.items():
            self.assertGreater(len(rows),0)
            for row in rows:
                self.assertNotIn(row.word,seen)
                seen.add(row.word)
                self.assertEqual(row.word,''.join(row.surfaces))
                self.assertEqual(len(row.surfaces),len(row.lexemes))
                if row.group!='known_simplex':self.assertNotIn(row.word,self.lexicon)
        self.assertEqual(len(seen),sum(len(rows) for rows in self.splits.values()))

    def test_linked_edit_and_three_part_categories_are_present_in_test(self):
        groups={r.group for r in self.splits['test']}
        self.assertEqual(groups, {'concat2','link_s2','drop_e_s2',
                                  'concat3','link_s3','known_simplex'})

    def test_greedy_can_only_use_exact_lexemes(self):
        p=greedy_exact('skogsväg',self.lexicon)
        self.assertFalse(p.is_compound)
        self.assertTrue(p.verify_round_trip())

    def test_numerical_metric_counts_and_byte_roundtrip(self):
        rows=self.splits['test']
        t=CompoundTokenizer(self.lexicon)
        preds=[t.analyze(r.word)[0] for r in rows]
        s=summarize(rows,preds)
        self.assertEqual(s['n'],len(rows))
        self.assertEqual(s['utf8_roundtrips'],len(rows))
        self.assertEqual(s['exact'],sum(v['exact'] for v in s['by_group'].values()))
        self.assertGreaterEqual(s['tp']+s['fn'],0)
        self.assertEqual(set(ARMS),{'no_split','greedy_exact','dp_exact','dp_s','dp_s_edit','dp_s_edit_e'})


if __name__=='__main__':unittest.main()
