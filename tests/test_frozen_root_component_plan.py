"""Post-EXP050 frozen cohort safeguards without rewriting historic results."""
from dataclasses import FrozenInstanceError, asdict, replace
import copy
import json
import pickle
import unittest
from unittest.mock import patch

from experiments.real_swedish.preflight import (
    ReviewedAlias, ReviewedWord, certify_shared_text_exposure,
    certify_training_teacher_ids,
)
from experiments.root_component_split import frozen_plan as module
from experiments.root_component_split.component_split import (
    RootComponentPlan, certify_connected_components,
)
from experiments.root_component_split.fixture import authored_fixture


def _membership(plan):
    return {
        label: tuple((w.source_id, w.surface, w.canonical_roots, w.boundaries,
                      w.formation, w.duplicate_ids)
                     for w in plan.audit.cohorts[label])
        for label in ("train", "validation", "test")
    }


class ImmutableComponentPlanTests(unittest.TestCase):
    def _pair(self, arm="isolated_pairs"):
        words = authored_fixture(arm)
        return (
            certify_connected_components(
                words, min_compounds=25, min_controls=10),
            module.prepare_frozen_root_component_plan(
                words, min_compounds=25, min_controls=10),
        )

    def test_exact_frozen_public_data_and_giant_negative(self):
        for arm in ("isolated_pairs", "giant_chain"):
            with self.subTest(arm=arm):
                original, safe = self._pair(arm)
                self.assertEqual(original.audit, safe.audit)
                self.assertEqual(original.components, safe.components)
                self.assertEqual(original.eligible_surfaces, safe.eligible_surfaces)
                self.assertEqual(original.excluded_original_rows,
                                 safe.excluded_original_rows)
                self.assertEqual(original.largest_component_words,
                                 safe.largest_component_words)
                self.assertEqual(original.largest_component_fraction,
                                 safe.largest_component_fraction)
                self.assertEqual(original.giant_component_warning,
                                 safe.giant_component_warning)
                self.assertEqual(original.cohort_root_counts,
                                 safe.cohort_root_counts)
                self.assertEqual(original.audit.input_manifest_sha256,
                                 safe.audit.input_manifest_sha256)
                self.assertEqual(_membership(original), _membership(safe))
                self.assertEqual(original.retained_surfaces,
                                 safe.retained_surfaces)
                self.assertEqual(original.component_count, safe.component_count)
                self.assertEqual(
                    safe.audit.strict_root_qualified, arm=="isolated_pairs")
                self.assertEqual(
                    safe.giant_component_warning, arm=="giant_chain")

    def test_original_mutability_hazard_and_frozen_teacher_isolation(self):
        old, new = self._pair()
        test_id = new.audit.cohorts["test"][0].source_id
        train_id = new.audit.cohorts["train"][0].source_id
        with self.assertRaises(ValueError):
            certify_training_teacher_ids(new.audit, (test_id,))
        # Demonstrates the previous vulnerability WITHOUT editing source:
        old.audit.cohorts["train"] = old.audit.cohorts["test"]
        accepted_after_mutation = certify_training_teacher_ids(old.audit, (test_id,))
        self.assertEqual(accepted_after_mutation["teacher_observed_surfaces"], 1)
        with self.assertRaises(TypeError):
            new.audit.cohorts["train"] = new.audit.cohorts["test"]
        with self.assertRaises(ValueError):
            certify_training_teacher_ids(new.audit, (test_id,))
        self.assertEqual(
            certify_training_teacher_ids(new.audit, (train_id,))[
                "teacher_observed_surfaces"], 1)
        self.assertTrue(certify_shared_text_exposure(
            new.audit, tuple(w.surface for w in new.audit.cohorts["train"])))
        with self.assertRaises(ValueError):
            certify_shared_text_exposure(
                new.audit, (new.audit.cohorts["test"][0].surface,))

    def test_all_ordinary_map_mutations_rejected_at_both_depths(self):
        _, snapshot = self._pair()
        self.assertEqual(type(snapshot.audit.cohorts), module.FrozenEvidenceMap)
        self.assertEqual(type(snapshot.audit.cohort_formation_counts),
                         module.FrozenEvidenceMap)
        maps = (
            snapshot.audit.cohorts,
            snapshot.audit.cohort_formation_counts,
            snapshot.audit.cohort_formation_counts["test"],
        )
        for obj in maps:
            with self.subTest(which=repr(list(obj)[:2])):
                def in_place():
                    obj.__ior__({"forged": ()})
                def set_item():
                    obj["forged"] = ()
                def delete_item():
                    del obj[next(iter(obj))]
                for change in (
                    set_item, delete_item,
                    lambda:obj.update({"forged": ()}),
                    lambda:obj.setdefault("forged", ()),
                    lambda:obj.pop(next(iter(obj))),
                    lambda:obj.popitem(),
                    lambda:obj.clear(),
                    in_place,
                ):
                    with self.assertRaises(TypeError):
                        change()
        self.assertEqual(snapshot.retained_surfaces, 360)
        self.assertEqual(snapshot.audit.cohort_formation_counts["test"][
            "compound"], 42)

    def test_pickle_asdict_json_and_deepcopy_are_source_equivalent(self):
        _, frozen = self._pair()
        copied = copy.deepcopy(frozen)
        restored = pickle.loads(pickle.dumps(frozen))
        for value in (copied, restored):
            self.assertEqual(value, frozen)
            self.assertIs(type(value.audit.cohorts), module.FrozenEvidenceMap)
            self.assertIs(type(value.audit.cohort_formation_counts["train"]),
                          module.FrozenEvidenceMap)
            with self.assertRaises(TypeError):
                value.audit.cohorts["test"] = ()
        record = asdict(frozen)
        self.assertEqual(record["audit"]["input_manifest_sha256"],
                         frozen.audit.input_manifest_sha256)
        self.assertEqual(len(record["components"]), 360)
        serialized = json.dumps(record, sort_keys=True, ensure_ascii=False)
        self.assertIn(frozen.audit.input_manifest_sha256, serialized)
        self.assertEqual(
            json.loads(serialized)["audit"]["strict_root_qualified"], True)

    def test_one_original_source_certification_only(self):
        words = authored_fixture("isolated_pairs")
        with patch.object(
            module, "certify_connected_components",
            wraps=module.certify_connected_components,
        ) as spy:
            prepared = module.prepare_frozen_root_component_plan(
                words, min_compounds=25, min_controls=10)
        self.assertEqual(spy.call_count, 1)
        self.assertEqual(prepared.retained_surfaces, 360)
        # Repeated access requires no second lexical/root graph analysis.
        for _ in range(8):
            prepared.audit.cohorts["test"]
            prepared.component_count
            certify_training_teacher_ids(
                prepared.audit,
                (prepared.audit.cohorts["train"][0].source_id,))
        self.assertEqual(spy.call_count, 1)

    def test_top_level_dataclass_is_frozen_and_rejects_mutable_audit(self):
        _, snapshot = self._pair()
        with self.assertRaises(FrozenInstanceError):
            snapshot.audit = None
        with self.assertRaises(TypeError):
            replace(snapshot, audit=replace(
                snapshot.audit,
                cohorts=dict(snapshot.audit.cohorts),
            ))
        with self.assertRaises(TypeError):
            replace(snapshot, audit=replace(
                snapshot.audit, cohort_formation_counts={
                    key:dict(value)
                    for key,value in snapshot.audit.cohort_formation_counts.items()
                },
            ))

    def test_original_compound_review_alias_and_failure_contracts_unchanged(self):
        rows = (
            ReviewedWord("src-1", "leftright",
                         ("a_root", "shared_form"), (4,), "compound"),
            ReviewedWord("src-2", "otherbank",
                         ("alternate_form", "z_root"), (5,), "compound"),
        )
        aliases=(ReviewedAlias("shared_form", "alternate_form",
                               "independently reviewed fictional alias"),)
        original = certify_connected_components(rows, aliases,
                                                min_compounds=1,min_controls=1)
        frozen = module.prepare_frozen_root_component_plan(
            rows, aliases, min_compounds=1,min_controls=1)
        self.assertEqual(original.audit, frozen.audit)
        self.assertEqual(original.components, frozen.components)
        with self.assertRaises(ValueError):
            module.prepare_frozen_root_component_plan(
                (rows[0], rows[0],), min_compounds=1,min_controls=1)
        with self.assertRaises(ValueError):
            module.prepare_frozen_root_component_plan(
                (replace(rows[0], surface="\ud800"),),
                min_compounds=1,min_controls=1)


if __name__ == "__main__":
    unittest.main()
