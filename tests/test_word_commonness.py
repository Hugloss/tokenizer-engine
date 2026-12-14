"""Tests for reusable unlabeled word commonness and privacy boundaries."""
import unittest
from tokenizer_engine.word_commonness import (
    fit_word_commonness, lexical_overlap,
)


class WordCommonnessTests(unittest.TestCase):
    def test_df_vs_tf_one_pass_and_common(self):
        visits = []
        def stream():
            for source in ("Bolaget bolaget målar tak", "Bolaget lagar tak", "Bolaget lagar bilar"):
                visits.append(source)
                yield source
        p = fit_word_commonness(stream())
        self.assertEqual(len(visits), 3)
        self.assertEqual(p.documents, 3)
        self.assertEqual(p.df("BOLAGET"), 3)
        self.assertEqual(p.term_frequency["bolaget"], 4)
        self.assertEqual(p.df("tak"), 2)
        self.assertEqual(p.common(minimum_share=1), ("bolaget",))
        self.assertEqual(p.idf("bolaget"), 0)
        self.assertGreater(p.idf("målar"), p.idf("tak"))
        with self.assertRaises(TypeError):
            p.document_frequency["secret"] = 1

    def test_weighted_overlap_does_not_ignore_unique_evidence(self):
        train = ["bolaget bedriver målning", "bolaget bedriver rörservice",
                 "bolaget bedriver bageri"]
        p = fit_word_commonness(train)
        q = "bolaget bedriver målning"
        self.assertEqual(lexical_overlap(q, train[0], p, weighting="uniform"), 3)
        self.assertEqual(lexical_overlap(q, train[1], p, weighting="uniform"), 2)
        self.assertGreater(lexical_overlap(q, train[0], p),
                           lexical_overlap(q, train[1], p))
        self.assertEqual(lexical_overlap(q, train[1], p), 0.0)

    def test_case_distinction_for_engineering_specs(self):
        rows = ["kondensator 10mF", "kondensator 10MF", "motor 24V"]
        p = fit_word_commonness(rows, fold_case=False)
        self.assertEqual(p.df("10mF"), 1)
        self.assertEqual(p.df("10MF"), 1)
        self.assertEqual(p.df("10mf"), 0)
        self.assertEqual(lexical_overlap("10mF", "10MF", p), 0)
        folded = fit_word_commonness(rows, fold_case=True)
        self.assertEqual(folded.df("10mf"), 2)
        self.assertGreater(lexical_overlap("10mF", "10MF", folded), 0)

    def test_compounds_are_not_split_or_misrepresented_as_synonyms(self):
        p = fit_word_commonness(["lager", "kullager", "däcklager"])
        self.assertEqual(lexical_overlap("lager", "kullager", p), 0)
        self.assertEqual(lexical_overlap("lager", "däcklager", p), 0)

    def test_utf8_offsets_remain_out_of_scope_and_no_rewriting(self):
        source = "Åkeri säljer räksmörgås 🐎"
        p = fit_word_commonness([source])
        self.assertEqual(p.documents, 1)
        self.assertEqual(source, "Åkeri säljer räksmörgås 🐎")
        self.assertEqual(p.df("RÄKSMÖRGÅS"), 1)

    def test_fail_closed_bounds_and_invalid_arguments(self):
        with self.assertRaises(ValueError):
            fit_word_commonness([])
        with self.assertRaises(ValueError):
            fit_word_commonness("a single string")
        with self.assertRaises(ValueError):
            fit_word_commonness(["a", "b"], max_documents=1)
        with self.assertRaises(ValueError):
            fit_word_commonness(["abcd"], max_document_chars=3)
        with self.assertRaises(ValueError):
            fit_word_commonness(["a b c"], max_vocabulary=2)
        with self.assertRaises(ValueError):
            fit_word_commonness(["a"], fold_case=1)
        with self.assertRaises(ValueError):
            fit_word_commonness(["\ud800"])
        p = fit_word_commonness(["a"])
        for kw in (dict(minimum_share=float("nan")), dict(minimum_share=0),
                   dict(minimum_documents=True)):
            with self.assertRaises(ValueError):
                p.common(**kw)
        with self.assertRaises(ValueError):
            lexical_overlap("a", "a", p, weighting="unknown")


class PreparedReuseTests(unittest.TestCase):
    def test_prepared_equivalence_and_case_policy(self):
        from tokenizer_engine.word_commonness import (
            prepare_words, prepared_lexical_overlap,
        )
        profile = fit_word_commonness(["Bolaget målar tak", "Bolaget lagar hus"])
        q = prepare_words("Bolaget lagar tak", profile)
        a = prepare_words("Bolaget målar tak", profile)
        for mode in ("uniform", "idf"):
            self.assertEqual(prepared_lexical_overlap(q, a, profile, weighting=mode),
                             lexical_overlap("Bolaget lagar tak", "Bolaget målar tak", profile,
                                             weighting=mode))
        p2 = fit_word_commonness(["Bolaget"], fold_case=False)
        with self.assertRaises(ValueError):
            prepared_lexical_overlap(q, a, p2)
        self.assertNotIn("Bolaget lagar tak", repr(q))

    def test_no_rescan_with_prepared_candidates(self):
        from unittest.mock import patch
        from tokenizer_engine.word_commonness import (
            prepare_words, prepared_lexical_overlap,
        )
        from tokenizer_engine.sense_fusion import word_spans
        p = fit_word_commonness(["bolaget målar", "bolaget lagar"])
        with patch("tokenizer_engine.word_commonness.word_spans", wraps=word_spans) as scanner:
            q = prepare_words("bolaget målar", p)
            prepared = [prepare_words("bolaget målar", p), prepare_words("bolaget lagar", p)]
            self.assertEqual(scanner.call_count, 3)
            for _ in range(10):
                for candidate in prepared:
                    prepared_lexical_overlap(q, candidate, p)
            self.assertEqual(scanner.call_count, 3)


if __name__ == "__main__":
    unittest.main()
