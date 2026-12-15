"""Task-neutral character evidence, using the existing immutable CHARREF001 oracle."""

import pickle
from math import fsum, sqrt
import unittest
from unittest.mock import patch

from tokenizer_engine.char_evidence import (
    CompiledCharEvidence, PreparedCharQuery, compile_char_evidence,
    within_word_ngrams,
)
from experiments.char_ngram_reference import benchmark as reference


class TaskNeutralCharEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train, cls.held = reference.load_fixed()

    def test_exact_frozen_charref001_cosine_parity_on_all_192_pairs(self):
        comparisons = 0
        for domain, fold in reference.DOMAIN_CASEFOLD.items():
            train = tuple(row for row in self.train if row['domain'] == domain)
            fitted = compile_char_evidence((x['text'] for x in train), fold_case=fold)
            old = reference._fitted(train, fold_case=fold)
            self.assertEqual(fitted.documents, 8)
            for row in self.held:
                if row['domain'] != domain:
                    continue
                q = fitted.prepare(row['text'])
                scores = fitted.cosines(q)
                original_grams = reference.character_features(row['text'], fold_case=fold)
                original_qnorm = fsum(old[0].get(g, old[1]) for g in sorted(original_grams))
                for i, (_, candidate_grams, norm) in enumerate(old[2]):
                    dot = fsum(old[0][g] for g in sorted(original_grams & candidate_grams))
                    expected = dot / sqrt(original_qnorm * norm) if norm and original_qnorm else 0.
                    self.assertEqual(scores[i], expected)
                    comparisons += 1
        self.assertEqual(comparisons, 192)

    def test_original_unicode_and_case_sensitive_technical_units(self):
        for source in ('kullager', 'axialkullager', 'Åkeri', 'räksmörgås 🐎', '10mF', '10MF'):
            for fold in (False, True):
                self.assertEqual(within_word_ngrams(source, fold_case=fold),
                                 reference.character_features(source, fold_case=fold))
        self.assertNotEqual(within_word_ngrams('10mF', fold_case=False),
                            within_word_ngrams('10MF', fold_case=False))
        self.assertEqual(within_word_ngrams('10mF', fold_case=True),
                         within_word_ngrams('10MF', fold_case=True))
        self.assertFalse(within_word_ngrams('', fold_case=True))
        with self.assertRaises((UnicodeError, ValueError)):
            within_word_ngrams('\ud800')

    def test_train_text_scanned_once_and_query_compiled_once(self):
        from tokenizer_engine import char_evidence as module
        original = module.word_spans
        with patch.object(module, 'word_spans', wraps=original) as scan:
            model = compile_char_evidence(iter(('bolaget målar tak', 'reservdel kullager')))
            self.assertEqual(scan.call_count, 2)
            query = model.prepare('bolaget kullager')
            self.assertEqual(scan.call_count, 3)
            for _ in range(10):
                self.assertEqual(len(model.cosines(query)), 2)
                model.shared_grams(query, 0)
            self.assertEqual(scan.call_count, 3)

    def test_original_profile_identity_required_even_with_same_training_corpus(self):
        left = compile_char_evidence(('olja filter', 'motor axel'))
        right = compile_char_evidence(('olja filter', 'motor axel'))
        query = left.prepare('olja')
        with self.assertRaisesRegex(ValueError, 'this TRAIN profile'):
            right.cosines(query)
        with self.assertRaisesRegex(ValueError, 'this TRAIN profile'):
            right.shared_grams(query, 0)
        self.assertNotEqual(id(left), id(right))

    def test_safe_empty_unknown_query_and_explicit_shared_features(self):
        model = compile_char_evidence(('axialkullager', 'oljefilter'), fold_case=False)
        self.assertEqual(model.cosines(model.prepare('')), (0., 0.))
        self.assertEqual(model.cosines(model.prepare('🦄')), (0., 0.))
        known = model.prepare('kullager')
        self.assertGreater(model.cosines(known)[0], 0)
        self.assertTrue(model.shared_grams(known, 0))
        # Shared suffixes can be accidental evidence across unrelated parts.
        self.assertIn('er ', model.shared_grams(known, 1))
        with self.assertRaises(ValueError):
            model.shared_grams(known, True)
        with self.assertRaises(ValueError):
            model.train_grams(99)

    def test_doc_count_repeated_source_and_df_no_validation_fitting(self):
        def source():
            yield 'axel lager'
            yield 'axel lager'
            yield 'axel filter'
        model = compile_char_evidence(source())
        self.assertEqual(model.documents, 3)
        gram = next(iter(within_word_ngrams('lager') - within_word_ngrams('axel filter')))
        self.assertEqual(model._weights_sq[gram], (1 + __import__('math').log(4 / 3)) ** 2)
        self.assertEqual(len(model.cosines(model.prepare('laser'))), 3)

    def test_private_grams_hidden_from_repr_and_pickle(self):
        private = 'secret_mpn_95d7'
        model = compile_char_evidence((private, 'sparepart 10mF'))
        query = model.prepare(private)
        for value in (model, query, (model, query)):
            self.assertNotIn(private, repr(value))
            with self.assertRaises(TypeError):
                pickle.dumps(value)

    def test_size_budgets_and_non_native_inputs_rejected(self):
        for docs, kwargs in (((), {}), (('a', 'b'), {'max_documents': 1}),
                             (('a b c',), {'max_vocabulary': 1}),
                             (('longword',), {'max_document_chars': 3}),
                             (('a',), {'fold_case': 1}),
                             (('a',), {'gram_sizes': (4, 3, 5)})):
            with self.assertRaises(ValueError):
                compile_char_evidence(docs, **kwargs)
        for text, kwargs in ((3, {}), ('a', {'fold_case': 'yes'}),
                             ('a', {'gram_sizes': (3, 3)}),
                             ('a', {'gram_sizes': (0,)})):
            with self.assertRaises(ValueError):
                within_word_ngrams(text, **kwargs)
        model = compile_char_evidence(('abc', 'xyz'), max_document_chars=10)
        with self.assertRaises(ValueError):
            model.prepare('x' * 11)

    def test_document_permutation_only_permutes_cosine_vector(self):
        rows = ('kullager', 'oljefilter', 'packning')
        a = compile_char_evidence(rows, fold_case=False)
        b = compile_char_evidence(tuple(reversed(rows)), fold_case=False)
        qa = a.prepare('kullager')
        qb = b.prepare('kullager')
        self.assertEqual(a.cosines(qa), tuple(reversed(b.cosines(qb))))


if __name__ == '__main__':
    unittest.main()
