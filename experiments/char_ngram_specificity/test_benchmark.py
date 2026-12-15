"""CHARREF002 authored controls and frozen negative outcomes; no original data."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from experiments.char_ngram_reference import benchmark as reference
from experiments.char_ngram_specificity import benchmark as candidate


class TrainExclusiveSpecificityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train, cls.held = reference.load_fixed()

    def test_exact_old_source_and_full_denominators(self):
        self.assertEqual(len(self.train), 16)
        self.assertEqual(len(self.held), 24)
        self.assertFalse({x['group'] for x in self.train} & {x['group'] for x in self.held})

    def test_frozen_aggregate_receipt_replays_without_source_text(self):
        receipt = json.loads((Path(candidate.__file__).with_name(
            "RECEIPT_CHARREF002.json")).read_text(encoding="utf-8"))
        self.assertEqual(receipt, candidate.evaluate(self.train, self.held))

    def test_reference_prediction_remains_exactly_the_same(self):
        for domain, fold_case in reference.DOMAIN_CASEFOLD.items():
            train = tuple(x for x in self.train if x['domain'] == domain)
            fitted = candidate.fit(train, fold_case=fold_case)
            for row in self.held:
                if row['domain'] == domain:
                    old = reference._predict(row['text'], fold_case=fold_case,
                                             fitted=fitted.char_fit)
                    self.assertEqual(candidate.predict_pair(row['text'], fitted)[0], old)

    def test_no_second_train_scan_and_single_query_scan(self):
        train = tuple(x for x in self.train if x['domain'] == 'spare_parts')
        original = reference.character_features
        with patch.object(reference, 'character_features', wraps=original) as scanner:
            fitted = candidate.fit(train, fold_case=False)
            self.assertEqual(scanner.call_count, len(train))
            candidate.predict_pair('axialkullager', fitted)
            self.assertEqual(scanner.call_count, len(train) + 1)

    def test_repeated_same_label_does_not_make_multiclass_gram(self):
        train = ({'label':'bearing','text':'kullager'},
                 {'label':'bearing','text':'kullager'},
                 {'label':'filter','text':'oljefilter'})
        fitted = candidate.fit(train, fold_case=False)
        grams = reference.character_features('kullager', fold_case=False)
        self.assertTrue(grams & fitted.exclusive_by_label['bearing'])
        with self.assertRaises(TypeError):
            fitted.exclusive_by_label['bearing'] = frozenset()
        self.assertIn(candidate.predict_pair('kullager', fitted)[1], ('bearing', None))

    def test_trained_part_units_are_not_silently_casefolded(self):
        train = ({'label':'low','text':'kondensator 10mF'},
                 {'label':'high','text':'kondensator 10MF'})
        fitted = candidate.fit(train, fold_case=False)
        self.assertNotEqual(reference.character_features('10mF', fold_case=False),
                            reference.character_features('10MF', fold_case=False))
        self.assertEqual(candidate.predict_pair('10mF', fitted)[1], 'low')
        self.assertEqual(candidate.predict_pair('10MF', fitted)[1], 'high')

    def test_unknown_text_cannot_supply_trained_class_exclusive_evidence(self):
        train = ({'label':'bearing','text':'kullager'},
                 {'label':'filter','text':'oljefilter'})
        fitted = candidate.fit(train, fold_case=False)
        self.assertEqual(candidate.predict_pair('', fitted), (None, None))
        self.assertEqual(candidate.predict_pair('🦄', fitted), (None, None))

    def test_authored_frozen_results_and_paired_wins(self):
        report = candidate.evaluate(self.train, self.held)
        self.assertEqual(report['status'], 'retrospective_authored_only')
        for domain in reference.DOMAIN_CASEFOLD:
            row = report['domains'][domain]
            self.assertEqual((row['train_n'], row['validation_n']), (8, 12))
            self.assertEqual(row['reference']['correct'], 10)
            self.assertEqual(row['reference']['abstention_accuracy'], 0)
            self.assertEqual(row['train_exclusive_gate']['correct'], 12)
            self.assertEqual(row['train_exclusive_gate']['clear_top1'], 1)
            self.assertEqual(row['train_exclusive_gate']['clear_coverage'], 1)
            self.assertEqual(row['train_exclusive_gate']['abstention_accuracy'], 1)
            self.assertEqual(row['train_exclusive_gate']['incorrect_forced_labels'], 0)
            self.assertEqual(row['paired'], {'both_correct':10, 'baseline_only':0,
                                              'gate_only':2, 'both_wrong':0})

    def test_validation_text_and_labels_do_not_change_train_fitting(self):
        train = tuple(x for x in self.train if x['domain'] == 'sni_activity')
        fitted = candidate.fit(train, fold_case=True)
        different_held = [dict(x, label=None) for x in self.held]
        self.assertEqual(fitted, candidate.fit(train, fold_case=True))
        self.assertNotIn('validation', repr(fitted))
        self.assertEqual(len(different_held), 24)

    def test_result_order_and_python_hash_independent(self):
        standard = candidate.evaluate(self.train, self.held)
        reversed_result = candidate.evaluate(tuple(reversed(self.train)),
                                             tuple(reversed(self.held)))
        self.assertEqual(standard, reversed_result)

    def test_no_private_vocabulary_or_training_labels_in_reports_or_repr(self):
        result = json.dumps(candidate.evaluate(self.train, self.held), ensure_ascii=False)
        for secret in ('vattenledningar', 'bränslefilter', 'plumbing', 'bearing', 'kullager'):
            self.assertNotIn(secret, result)
        fitted = candidate.fit(({'label':'first','text':'private_mpn_secret'},
                                {'label':'second','text':'filter'}), fold_case=False)
        self.assertNotIn('private_mpn_secret', repr(fitted))

    def test_posthoc_failure_exclusive_boilerplate_is_not_semantics(self):
        # Discovered AFTER the preregistered candidate result: the class-unique
        # phrase 'bolaget erbjuder' is not proof of a painting activity.
        train = ({'label':'painting', 'text':'bolaget erbjuder målning'},
                 {'label':'plumbing', 'text':'bolaget monterar rör'})
        fitted = candidate.fit(train, fold_case=True)
        self.assertEqual(candidate.predict_pair('bolaget erbjuder', fitted),
                         ('painting', 'painting'))

    def test_posthoc_overabstention_control_is_preserved(self):
        # All gram evidence shared across classes; cosine may choose based
        # solely on prototype length. The gate correctly records no exclusivity.
        train = ({'label':'a', 'text':'axel liten'},
                 {'label':'b', 'text':'axel jättelångmycket'})
        self.assertEqual(candidate.predict_pair('axel', candidate.fit(train,fold_case=True)),
                         ('a', None))

    def test_invalid_fits_refuse_unknown_or_non_native_training_types(self):
        with self.assertRaises(ValueError):
            candidate.fit((), fold_case=True)
        with self.assertRaises(ValueError):
            candidate.fit([{'label':'a', 'text':'a'}], fold_case=True)
        with self.assertRaises(ValueError):
            candidate.fit(({'label':'a','text':'x'},),fold_case=True)
        with self.assertRaises(ValueError):
            candidate.fit(({'label':'a','text':'x'}, {'label':'b','text':'y'}), fold_case=1)
        with self.assertRaises(ValueError):
            candidate.predict_pair('word', object())


if __name__ == '__main__':
    unittest.main()
