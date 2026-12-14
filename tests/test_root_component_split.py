"""EXP050: graph-disjoint root component split, giant guard and audit controls.

All words are first-party fictional structural examples. No gold Swedish
dataset, learned tokenizer, corpus acquisition or performance timings.
"""
from dataclasses import FrozenInstanceError, replace
import random
import unittest

from experiments.real_swedish.preflight import (
    ReviewedAlias, ReviewedWord, byte_offsets_for_gaps, certify,
    certify_shared_text_exposure, certify_training_teacher_ids,
)
from experiments.root_component_split.component_split import (
    MAX_COMPONENT_SHARE, RootComponentEvidence,
    certify_connected_components, component_bucket,
)
from experiments.root_component_split.fixture import authored_fixture


def all_original_ids(plan):
    retained = {
        source_id for rows in plan.audit.cohorts.values()
        for row in rows for source_id in row.duplicate_ids
    }
    excluded = {source_id for source_id, _ in plan.audit.exclusions}
    return retained, excluded


def no_root_or_surface_leakage(plan):
    all_roots = []
    all_surfaces = []
    for cohort, rows in plan.audit.cohorts.items():
        roots = {r for w in rows for r in w.canonical_roots}
        surfaces = {w.surface for w in rows}
        all_roots.append(roots)
        all_surfaces.append(surfaces)
    for i in range(len(all_roots)):
        for j in range(i + 1, len(all_roots)):
            if all_roots[i] & all_roots[j] or all_surfaces[i] & all_surfaces[j]:
                return False
    return True


class ConnectedRootSplitTests(unittest.TestCase):
    def test_isolated_pairs_retained_and_strict_held_out(self):
        rows = authored_fixture("isolated_pairs")
        self.assertEqual(len(rows), 360)
        old = certify(rows, min_compounds=25, min_controls=10)
        plan = certify_connected_components(
            rows, min_compounds=25, min_controls=10,
        )
        self.assertEqual(plan.audit.input_manifest_sha256,
                         old.input_manifest_sha256)
        self.assertEqual(plan.retained_surfaces, 360)
        self.assertEqual(plan.eligible_surfaces, 360)
        self.assertEqual(plan.excluded_original_rows, 0)
        self.assertEqual(plan.component_count, 360)
        self.assertEqual(plan.audit.unique_families, 600)
        self.assertEqual(plan.largest_component_words, 1)
        self.assertFalse(plan.giant_component_warning)
        self.assertTrue(plan.audit.strict_root_qualified)
        self.assertGreaterEqual(plan.audit.eligible_test_compounds, 25)
        self.assertGreaterEqual(plan.audit.eligible_test_controls, 10)
        self.assertGreater(len(old.exclusions), 0)
        self.assertIn("cross_bucket_root_families",
                      {why for _, why in old.exclusions})
        self.assertGreater(plan.retained_surfaces,
                           sum(len(x) for x in old.cohorts.values()))
        self.assertTrue(no_root_or_surface_leakage(plan))
        ids, excluded = all_original_ids(plan)
        self.assertEqual(ids, {r.source_id for r in rows})
        self.assertFalse(excluded)

    def test_giant_chain_is_not_a_qualified_disjoint_evaluation(self):
        rows = authored_fixture("giant_chain")
        old = certify(rows, min_compounds=25, min_controls=10)
        plan = certify_connected_components(
            rows, min_compounds=25, min_controls=10,
        )
        self.assertEqual(plan.audit.input_manifest_sha256,
                         old.input_manifest_sha256)
        self.assertEqual(plan.retained_surfaces, 360)
        self.assertEqual(plan.audit.unique_families, 361)
        self.assertEqual(plan.component_count, 121)
        self.assertEqual(plan.largest_component_words, 240)
        self.assertEqual(plan.largest_component_fraction, 240 / 360)
        self.assertGreater(plan.largest_component_fraction,
                           MAX_COMPONENT_SHARE)
        self.assertTrue(plan.giant_component_warning)
        self.assertFalse(plan.audit.strict_root_qualified)
        self.assertTrue(no_root_or_surface_leakage(plan))
        giant = max(plan.components, key=lambda x: len(x.original_source_ids))
        self.assertEqual(len(giant.original_source_ids), 240)
        self.assertEqual(len(giant.canonical_roots), 241)
        self.assertEqual(
            len({word.source_id for word in plan.audit.cohorts[giant.cohort]
                 if word.formation == "compound"}), 240,
        )

    def test_permutation_and_root_representative_are_deterministic(self):
        original = authored_fixture("isolated_pairs")
        a = certify_connected_components(
            original, min_compounds=25, min_controls=10)
        shuffled = list(original)
        random.Random(50050).shuffle(shuffled)
        b = certify_connected_components(
            tuple(shuffled), min_compounds=25, min_controls=10)
        self.assertEqual(a, b)
        self.assertEqual(a.audit.input_manifest_sha256,
                         b.audit.input_manifest_sha256)
        self.assertEqual(a.components, b.components)
        self.assertEqual(component_bucket("root_example"),
                         component_bucket("root_example"))
        with self.assertRaises(FrozenInstanceError):
            a.components[0].cohort = "test"

    def test_reviewed_alias_links_only_explicit_morphological_families(self):
        rows = (
            ReviewedWord("src-1", "leftright",
                         ("a_root", "shared_form"), (4,), "compound"),
            ReviewedWord("src-2", "otherbank",
                         ("alternative_form", "z_root"), (5,), "compound"),
        )
        alone = certify_connected_components(rows, min_compounds=1,
                                             min_controls=1)
        self.assertEqual(alone.component_count, 2)
        alias = (ReviewedAlias("shared_form", "alternative_form",
                               "independently reviewed fictional alias"),)
        connected = certify_connected_components(rows, alias,
                                                  min_compounds=1,
                                                  min_controls=1)
        self.assertEqual(connected.component_count, 1)
        self.assertEqual(connected.largest_component_words, 2)
        self.assertEqual(connected.audit.input_manifest_sha256,
                         certify(rows, alias, min_compounds=1,
                                 min_controls=1).input_manifest_sha256)
        self.assertFalse(connected.audit.strict_root_qualified)
        self.assertTrue(no_root_or_surface_leakage(connected))

    def test_contradictory_duplicates_and_missing_roots_are_not_gold(self):
        rows = (
            ReviewedWord("a", "woodhouse",
                         ("wood", "house"), (4,), "compound"),
            ReviewedWord("b", "woodhouse",
                         ("another",), (), "root"),
            ReviewedWord("c", "orphanword", (), (), "root"),
            ReviewedWord("d", "plainword", ("plainroot",), (), "root"),
        )
        plan = certify_connected_components(rows, min_compounds=1,
                                            min_controls=1)
        self.assertEqual(plan.retained_surfaces, 1)
        self.assertEqual(set(plan.audit.exclusions), {
            ("a", "ambiguous_surface_analysis"),
            ("b", "ambiguous_surface_analysis"),
            ("c", "missing_reviewed_roots"),
        })
        ids, excluded = all_original_ids(plan)
        self.assertEqual(ids, {"d"})
        self.assertEqual(excluded, {"a", "b", "c"})
        self.assertEqual(plan.excluded_original_rows, 3)
        self.assertEqual(plan.audit.unique_surfaces, 3)

    def test_duplicate_same_analysis_conserves_all_source_ids(self):
        rows = (
            ReviewedWord("b", "woodhouse",
                         ("wood", "house"), (4,), "compound"),
            ReviewedWord("a", "woodhouse",
                         ("wood", "house"), (4,), "compound"),
        )
        plan = certify_connected_components(rows, min_compounds=1,
                                            min_controls=1)
        self.assertEqual(plan.retained_surfaces, 1)
        self.assertEqual(plan.excluded_original_rows, 0)
        word = next(word for cohort in plan.audit.cohorts.values()
                    for word in cohort)
        self.assertEqual(word.duplicate_ids, ("a", "b"))
        self.assertEqual(plan.components[0].original_source_ids, ("a", "b"))

    def test_existing_teacher_and_shared_train_source_gates_still_work(self):
        rows = authored_fixture("isolated_pairs")
        plan = certify_connected_components(
            rows, min_compounds=25, min_controls=10)
        train = plan.audit.cohorts["train"]
        test = plan.audit.cohorts["test"]
        self.assertTrue(train and test)
        checked = certify_shared_text_exposure(
            plan.audit, tuple(word.surface for word in train))
        self.assertEqual(len(checked), 64)
        with self.assertRaises(ValueError):
            certify_shared_text_exposure(
                plan.audit, (test[0].surface,)
                + tuple(word.surface for word in train))
        with self.assertRaises(ValueError):
            certify_training_teacher_ids(plan.audit, (test[0].source_id,))
        subset = certify_training_teacher_ids(
            plan.audit, (train[0].source_id,))
        self.assertEqual(subset["teacher_observed_surfaces"], 1)

    def test_utf8_positions_and_non_nfc_variant_are_not_normalized(self):
        word = "räksmörgås"
        gap = len("räk")
        self.assertEqual(
            byte_offsets_for_gaps(word, (gap,)),
            (len("räk".encode("utf-8")),))
        rows = (
            ReviewedWord("nfc", "caféväg",
                         ("cafe", "vag"), (4,), "compound"),
            ReviewedWord("decomposed", "cafe\u0301väg",
                         ("cafe", "vag"), (5,), "compound"),
        )
        plan = certify_connected_components(rows, min_compounds=1,
                                            min_controls=1)
        self.assertEqual(plan.retained_surfaces, 0)
        self.assertEqual(set(plan.audit.exclusions), {
            ("nfc", "normalization_variant_needs_review"),
            ("decomposed", "normalization_variant_needs_review"),
        })

    def test_fail_closed_on_invalid_source_ids_unicode_and_bounds(self):
        good = ReviewedWord("valid", "skogsväg",
                            ("skog", "väg"), (4,), "compound")
        variants = (
            (good, good),
            (replace(good, surface="\ud800"),),
            (replace(good, boundaries=(True,)),),
            (replace(good, boundaries=(0,)),),
            (replace(good, boundaries=(4, 4)),),
            (replace(good, boundaries=(8, 4)),),
            (replace(good, root_ids=["skog", "väg"]),),
            (replace(good, formation="fictitious"),),
            (replace(good, source_id=""),),
            (replace(good, root_ids=("a\u0301", "väg")),),
            (ReviewedWord("mark", "a\u0301b",
                          ("a", "b"), (1,), "compound"),),
        )
        for rows in variants:
            with self.subTest(rows=repr(rows)), self.assertRaises(
                    (ValueError, TypeError)):
                certify_connected_components(rows, min_compounds=1,
                                             min_controls=1)
        for kwargs in ({"min_compounds":0},
                       {"min_controls":0},
                       {"min_compounds":True},
                       {"min_controls":1.0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                certify_connected_components((good,), **kwargs)
        for bad in ([], object(), (), (object(),)):
            with self.assertRaises((ValueError, TypeError)):
                certify_connected_components(bad)
        with self.assertRaises(ValueError):
            certify_connected_components(
                (good,), (ReviewedAlias("skog", "unknown", "reviewed"),),
                min_compounds=1, min_controls=1)
        with self.assertRaises(ValueError):
            component_bucket("a\u0301")

    def test_repeatable_frozen_component_assignments_without_test_relabelling(self):
        rows = authored_fixture("isolated_pairs")
        a = certify_connected_components(rows, min_compounds=25,
                                         min_controls=10)
        b = certify_connected_components(rows, min_compounds=25,
                                         min_controls=10)
        self.assertEqual(a, b)
        self.assertEqual(len(a.components), 360)
        self.assertEqual({component.cohort for component in a.components},
                         set(a.audit.cohorts))
        for component in a.components:
            self.assertEqual(component.cohort,
                             component_bucket(component.representative))
            self.assertEqual(component.representative,
                             min(component.canonical_roots))
            self.assertTrue(component.original_source_ids)
            self.assertTrue(all(isinstance(x, str) for x in
                                component.original_source_ids))
        self.assertEqual(
            sum(n for _, n in a.cohort_root_counts), 600)


if __name__ == "__main__":
    unittest.main()
