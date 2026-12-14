"""EXP009 frozen adversarial collision and scoring controls."""
import unittest
from fixture import make_fixture
from benchmark import ARMS, run
from tokenizer_engine.compounds import CompoundTokenizer


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vocab,cls.splits=make_fixture()

    def test_exact_group_counts_and_surface_partition(self):
        self.assertEqual({name:len(rows) for name,rows in self.splits.items()},
                         {"train":104,"validation":104,"test":104})
        seen=set()
        for rows in self.splits.values():
            for row in rows:
                self.assertNotIn(row.word,seen)
                seen.add(row.word)
            self.assertEqual(sum(r.group=="collision_simplex" for r in rows),24)
            self.assertEqual(sum(r.group=="collision_compound" for r in rows),24)
            self.assertEqual(sum(r.group=="novel_s_compound" for r in rows),48)
        self.assertEqual(len(seen),312)

    def test_known_collision_word_is_equally_splittable_in_both_groups(self):
        tokenizer=CompoundTokenizer(self.vocab)
        for group in ("collision_simplex","collision_compound"):
            rows=[r for r in self.splits["test"] if r.group==group]
            self.assertEqual(len(rows),24)
            self.assertTrue(all(tokenizer.decide(r.word).abstained for r in rows))
            self.assertTrue(all(tokenizer.analyze(r.word)[0].is_compound for r in rows))

    def test_linked_and_controls_have_intended_admission(self):
        t=CompoundTokenizer(self.vocab)
        for r in self.splits["test"]:
            d=t.decide(r.word)
            if r.group=="novel_s_compound":
                self.assertFalse(d.abstained)
                self.assertEqual(d.safe.boundaries,r.cuts)
            elif r.group in ("whole_only","unknown"):
                self.assertFalse(d.abstained)
                self.assertFalse(d.safe.is_compound)

    def test_no_refit_runs_and_all_surfaces_roundtrip(self):
        lexicon,splits,metrics,records=run()
        self.assertEqual(len(records),624)
        self.assertEqual(set(metrics),set(ARMS))
        self.assertTrue(all(r["round_trip"] for r in records))
        self.assertEqual(metrics["ranked"]["test"]["n"],104)
        self.assertEqual(metrics["conservative"]["test"]["n"],104)


if __name__=="__main__":unittest.main()
