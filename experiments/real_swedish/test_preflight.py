"""Offline synthetic-only controls for EXP008 source-neutral audit."""

from dataclasses import replace
from itertools import combinations
import random
import unittest

from preflight import (AuditedWord, ReviewedAlias, ReviewedWord, byte_offsets_for_gaps,
                       certify, certify_shared_text_exposure, certify_training_teacher_ids,
                       family_bucket, family_map, paired_bootstrap_delta, score)


def word(k, text, roots, cuts, form="compound"):
    return ReviewedWord(k, text, tuple(roots), tuple(cuts), form)


def root_in(bucket):
    return next(f"fictional_root_{n}" for n in range(1000)
                if family_bucket(f"fictional_root_{n}") == bucket)


class FamilySplitTests(unittest.TestCase):
    def test_hash_known_percentages_and_determinism(self):
        self.assertEqual(family_bucket("adel"), family_bucket("adel"))
        bins = [family_bucket(f"r{i}") for i in range(1000)]
        self.assertGreater(bins.count("train"), 500)
        self.assertGreater(bins.count("validation"), 90)
        self.assertGreater(bins.count("test"), 120)

    def test_explicit_alias_stays_in_same_family(self):
        a, b = root_in("train"), root_in("test")
        words = (word("1", "blåbär", (a,a), (3,)), word("2", "räksmörgås", (b,b), (3,)))
        self.assertNotEqual(family_bucket(a), family_bucket(b))
        found = family_map(words, (ReviewedAlias(a, b, "linguist-reviewed-case-1"),))
        self.assertEqual(found[a], found[b])
        audit = certify(words, (ReviewedAlias(a, b, "linguist-reviewed-case-1"),))
        self.assertEqual(sum(len(x) for x in audit.cohorts.values()), 2)
        self.assertEqual(audit.unique_families, 1)

    def test_unreviewed_alias_rejected(self):
        with self.assertRaises(ValueError):
            certify((word("1", "ab", ("root","root"), (1,)),), (ReviewedAlias("root", "unknown", "ref"),))
        with self.assertRaises(ValueError):
            certify((word("1", "ab", ("root","root"), (1,)),), (ReviewedAlias("root", "root", ""),))

    def test_cross_bucket_compound_is_explicitly_excluded(self):
        a, b = root_in("train"), root_in("test")
        a1 = word("mixed", "gulkatt", (a,b), (3,))
        r = certify((a1,))
        self.assertEqual(r.exclusions, (("mixed", "cross_bucket_root_families"),))
        self.assertEqual(sum(len(v) for v in r.cohorts.values()), 0)

    def test_homograph_analyses_quarantined(self):
        a = root_in("test")
        inp = (word("a", "blåbär", (a,a), (3,)), word("b", "blåbär", (a,a), (2,)))
        result = certify(inp)
        self.assertEqual(len(result.exclusions), 2)
        self.assertTrue(all(x[1] == "ambiguous_surface_analysis" for x in result.exclusions))

    def test_consistent_duplicate_collapsed_not_weighted_twice(self):
        a = root_in("test")
        w = word("1", "blåbär", (a,a), (3,))
        res = certify((w, replace(w, source_id="2")))
        self.assertEqual(res.source_rows, 2)
        self.assertEqual(res.unique_surfaces, 1)
        self.assertEqual(len(res.cohorts["test"]), 1)
        self.assertEqual(res.cohorts["test"][0].duplicate_ids, ("1", "2"))

    def test_nfc_variant_quarantined_before_offset_compare(self):
        a = root_in("test")
        inp = (word("1", "räkbåt", (a,a), (3,)), word("2", "ra\u0308kbåt", (a,a), (4,)))
        r = certify(inp)
        self.assertEqual(len(r.exclusions), 2)
        self.assertTrue(all(reason == "normalization_variant_needs_review" for _, reason in r.exclusions))

    def test_duplicate_identity_fails(self):
        a = word("1", "katt", ("f" ,), ())
        with self.assertRaises(ValueError):
            certify((a,a))

    def test_invalid_unicode_boundaries_fail(self):
        base = word("a", "räksmörgås", ("f","f"), (3,))
        for cuts in ((0,), (10,), (3,3), (4,3), (True,), ("3",)):
            with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                certify((replace(base,boundaries=cuts),))

    def test_missing_roots_not_assumed(self):
        r=certify((word("1", "katt", (), (), "root"),))
        self.assertEqual(r.exclusions, (("1", "missing_reviewed_roots"),))

    def test_root_lexeme_must_not_have_gold_cuts(self):
        a = root_in("test")
        r = certify((word("1", "katt", (a,), (2,), "root"),))
        self.assertEqual(r.exclusions, (("1", "root_lexeme_has_boundaries"),))

    def test_compound_must_have_two_explicit_root_occurrences(self):
        a = root_in("test")
        r = certify((word("1", "katthus", (a,), (4,), "compound"),))
        self.assertEqual(r.exclusions, (("1", "compound_without_two_reviewed_roots"),))

    def test_strict_holdout_needs_train_and_validation(self):
        a = root_in("test")
        cohort = (word("c", "blåbär", (a,a), (3,)), word("r", "katt", (a,), (), "root"))
        audit = certify(cohort, min_compounds=1, min_controls=1)
        self.assertFalse(audit.strict_root_qualified)
        self.assertEqual(audit.cohort_formation_counts["test"]["compound"], 1)

    def test_invalid_unicode_scalar_and_inside_combining_mark_rejected(self):
        a = root_in("test")
        for surface, cut in (("a\ud800x", 1), ("a\u0308b", 1)):
            with self.subTest(surface=repr(surface)), self.assertRaises(ValueError):
                certify((word("w", surface, (a,a), (cut,)),))

    def test_long_reviewed_allomorph_chain_avoids_recursion(self):
        r = [f"root_{i:04d}" for i in range(1200)]
        ws = tuple(word(f"id{i}", f"term{i}", (x,), (), "root") for i,x in enumerate(r))
        aliases = tuple(ReviewedAlias(r[i],r[i+1],f"review{i}") for i in range(len(r)-1))
        families = family_map(ws, aliases)
        self.assertEqual(len(set(families.values())), 1)

    def test_unicode_codepoint_gaps_to_byte_offsets(self):
        from tokenizer_engine.utf8 import decode_utf8, encode_utf8
        for text, cuts, expected in (("räksmörgås", (3,), (4,)),
                                     ("🐎katt", (1,), (4,)),
                                     ("a\x00b", (2,), (2,))):
            with self.subTest(text=repr(text)):
                self.assertEqual(byte_offsets_for_gaps(text, cuts), expected)
                self.assertEqual(decode_utf8(encode_utf8(text).ids), text)
        with self.assertRaises(ValueError):
            byte_offsets_for_gaps("a\u0308b", (1,))

    def test_exact_fair_training_text_inventory(self):
        a, b = root_in("train"), root_in("test")
        r = certify((word("train", "blåbär", (a,a), (3,)),
                     word("test", "gulröd", (b,b), (3,))))
        digest = certify_shared_text_exposure(r, ("blåbär",))
        self.assertEqual(len(digest), 64)
        for bad in (("gulröd",), ("blåbär", "gulröd"), ("blåbär", "blåbär"), ()):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                certify_shared_text_exposure(r, bad)

    def test_fair_training_cannot_silently_normalize_unicode(self):
        a = root_in("train")
        raw = "ra\u0308kbåt"  # intentionally decomposed; not publisher data
        r = certify((word("train", raw, (a,a), (4,)),))
        self.assertEqual(len(certify_shared_text_exposure(r, (raw,))), 64)
        with self.assertRaises(ValueError):
            certify_shared_text_exposure(r, ("räkbåt",))

    def test_training_teacher_rejects_test_ids_and_records_abstentions(self):
        a, b = root_in("train"), root_in("test")
        r = certify((word("train", "blåbär", (a,a), (3,)),
                     word("train2", "blåbär", (a,a), (3,)),
                     word("test", "gulröd", (b,b), (3,))))
        self.assertEqual(certify_training_teacher_ids(r, ("train2",)),
                         {"train_surfaces": 1, "teacher_observed_surfaces": 1,
                          "teacher_abstained_surfaces": 0})
        self.assertEqual(certify_training_teacher_ids(r, ())["teacher_abstained_surfaces"], 1)
        for bad in (("test",), ("train", "train"), ("unknown",), ("train", "test")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                certify_training_teacher_ids(r, bad)

    def test_seeded_randomized_no_cross_bucket_leak_or_lost_sources(self):
        rng = random.Random(20261214)
        roots = [f"hypothetical-root-{i:03d}" for i in range(72)]
        for trial in range(12):
            rows = []
            for i in range(80):
                is_compound = rng.randrange(3) != 0
                selected = (rng.choice(roots), rng.choice(roots)) if is_compound else (rng.choice(roots),)
                surface = f"fictional_{trial:02d}_{i:04d}"
                row = word(f"source-{trial}-{i}", surface, selected,
                           (9,) if is_compound else (), "compound" if is_compound else "root")
                rows.append(row)
                if i % 23 == 0:
                    rows.append(replace(row, source_id=f"dup-{trial}-{i}"))
            audit = certify(tuple(rows))
            used = sum(len(w.duplicate_ids) for cohort in audit.cohorts.values() for w in cohort)
            self.assertEqual(used + len(audit.exclusions), len(rows))
            for left,right in (("train", "validation"), ("train", "test"), ("validation", "test")):
                x={root for w in audit.cohorts[left] for root in w.canonical_roots}
                y={root for w in audit.cohorts[right] for root in w.canonical_roots}
                self.assertFalse(x & y)
            for cohort in audit.cohorts.values():
                pred={w.source_id:w.boundaries for w in cohort}
                result=score(cohort, pred)
                self.assertEqual(result["exact_word_accuracy"], 1. if cohort else None)

    def test_strict_min_support_gate_not_faked(self):
        a = root_in("test")
        r = certify((word("1", "gulröd", (a,a), (3,)),))
        self.assertEqual((r.eligible_test_compounds,r.eligible_test_controls,r.strict_root_qualified), (1,0,False))

    def test_manifest_digest_stable_when_input_reordered(self):
        a = root_in("test")
        w=(word("1", "blåbär", (a,a), (3,)), word("2", "gulröd", (a,a), (3,)))
        self.assertEqual(certify(w).input_manifest_sha256, certify(w[::-1]).input_manifest_sha256)


class MetricTests(unittest.TestCase):
    def setUp(self):
        a = root_in("test")
        self.rows=certify((word("c1", "blåbär", (a,a), (3,)),
                           word("c2", "nattåg", (a,a), (4,)),
                           word("root", "katt", (a,), (), "root"))).cohorts["test"]

    def test_perfect_and_wrong_metrics(self):
        pred={w.source_id:w.boundaries for w in self.rows}
        m=score(self.rows,pred)
        self.assertEqual(m["compound_macro_f1"],1.)
        self.assertEqual(m["compound_micro_f1"],1.)
        self.assertEqual(m["root_control_never_split_accuracy"],1.)
        self.assertEqual(m["exact_word_accuracy"],1.)
        neg={w.source_id:() for w in self.rows}
        x=score(self.rows,neg)
        self.assertEqual(x["compound_macro_f1"],0.)
        self.assertEqual(x["root_control_never_split_accuracy"],1.)

    def test_missing_or_extra_predictions_fails(self):
        with self.assertRaises(ValueError): score(self.rows,{})
        with self.assertRaises(ValueError): score(self.rows,{**{w.source_id:() for w in self.rows},"extra":()})

    def test_abstention_counts_as_failure_not_free_exclusion(self):
        pred={w.source_id: w.boundaries for w in self.rows}
        pred["c1"]=None
        m=score(self.rows,pred)
        self.assertEqual(m["abstained"],1)
        self.assertEqual(m["compound_macro_f1"],.5)
        self.assertEqual(m["compound_fn"],1)

    def test_wrong_boundary_penalized_without_test_gold(self):
        pred={w.source_id: w.boundaries for w in self.rows}
        pred["c1"]=(1,)
        m=score(self.rows,pred)
        self.assertEqual(m["compound_tp"],1)
        self.assertEqual(m["compound_fp"],1)
        self.assertEqual(m["compound_fn"],1)
        self.assertEqual(m["compound_macro_f1"],.5)

    def test_reproducible_paired_bootstrap(self):
        a={w.source_id:w.boundaries for w in self.rows}
        b={w.source_id:() for w in self.rows}
        r=paired_bootstrap_delta(self.rows,a,b,seed=10,repetitions=200)
        self.assertEqual(r,paired_bootstrap_delta(self.rows,a,b,seed=10,repetitions=200))
        self.assertEqual((r["delta_macro_f1"],r["ci95_low"],r["ci95_high"]),(1.,1.,1.))

    def test_exhaustive_small_gap_space_against_independent_f1(self):
        w=AuditedWord("small", "abcdef", ("root0", "root1"), (2,4), "compound", ("small",))
        for k in range(6):
            for predicted in combinations(range(1,6),k):
                tp=len(set(predicted)&{2,4})
                expected=2*tp/(len(predicted)+2)
                actual=score((w,), {"small":predicted})
                self.assertAlmostEqual(actual["compound_macro_f1"],expected)
                self.assertEqual(actual["compound_tp"],tp)
                self.assertEqual(actual["compound_fp"],len(predicted)-tp)
                self.assertEqual(actual["compound_fn"],2-tp)

    def test_bootstrap_no_compounds_fails(self):
        rs=tuple(w for w in self.rows if w.formation == "root")
        with self.assertRaises(ValueError):
            paired_bootstrap_delta(rs,{"root":()},{"root":()})


if __name__ == "__main__":
    unittest.main()
