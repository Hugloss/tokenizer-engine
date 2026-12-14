"""EXP032: one input traversal, one original source analysis per exact word."""

from dataclasses import FrozenInstanceError, replace
import pickle
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.streaming_batch import (
    PreparedStreamingBatch, prepare_streaming_batch,
)
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer
from tokenizer_engine.streaming_prepared import prepare_streaming_compound


class ObservedStreaming(StreamingCompoundTokenizer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.source_calls = []

    def _edges(self, word, offset):
        self.source_calls.append((word, offset))
        return super()._edges(word, offset)


LEXICON = {
    "skog": 20, "skogs": 4, "väg": 15, "snö": 18,
    "foo": 500, "bar": 500, "foobar": 1,
    "arbets": 20, "plats": 20,
}


class StreamingBatchTests(unittest.TestCase):
    def test_exact_snapshot_rank_and_decision_and_identity_for_duplicates(self):
        forms = ("foobar", "snöväg", "foobar", "nonsens", "", "snöväg",
                 "🐎", "arbetsplats", "nonsens", "å\\x00🐎")
        original = CompoundTokenizer(LEXICON)
        splitter = ObservedStreaming(LEXICON)
        batch = prepare_streaming_batch(splitter, iter(forms))
        self.assertEqual(batch.words, forms)
        self.assertEqual(batch.occurrence_count, len(forms))
        self.assertEqual(batch.unique_count, len(set(forms)))
        self.assertEqual(batch.reused_occurrence_count,
                         len(forms) - len(set(forms)))
        self.assertIs(batch.at(0), batch.at(2))
        self.assertIs(batch.at(1), batch.at(5))
        self.assertIs(batch.for_word("foobar"), batch.at(0))
        self.assertEqual(len(splitter.source_calls),
                         sum(map(len, set(forms))))
        self.assertEqual(batch.scanned_positions, len(splitter.source_calls))
        splitter.source_calls.clear()
        for i, word in enumerate(forms):
            expected = prepare_compound(original, word)
            self.assertEqual(batch.at(i).snapshot, expected)
            self.assertEqual(batch.for_word(word).snapshot, expected)
            for k in (1, 3, 8, 16):
                self.assertEqual(batch.at(i).analysis_top_k(k),
                                 expected.analysis_top_k(k))
                self.assertEqual(batch.at(i).decision_top_k(k),
                                 expected.decision_top_k(k))
        self.assertEqual(splitter.source_calls, [])
        self.assertTrue(batch.at(0).decision_top_k(1).abstained)

    def test_one_pass_source_generator_and_exact_physical_callback_count(self):
        forms = ("skogsväg", "foobar", "skogsväg", "foobar", "🐎", "")
        source_iterations = [0]
        def source():
            source_iterations[0] += 1
            if source_iterations[0] > 1:
                raise AssertionError("source read twice")
            yield from forms
        splitter = ObservedStreaming(LEXICON)
        batch = prepare_streaming_batch(splitter, source())
        self.assertEqual(source_iterations, [1])
        self.assertEqual(len(splitter.source_calls),
                         sum(len(w) for w in set(forms)))
        splitter.source_calls.clear()
        for i in range(len(forms)):
            batch.at(i).analysis_top_k(16)
            batch.at(i).decision_top_k(3)
            batch.for_word(forms[i])
        self.assertEqual(splitter.source_calls, [])

    def test_unicode_normalization_is_not_silently_applied(self):
        forms = ("å", "a\\u030a", "Å", "å", "a\\u030a")
        batch = prepare_streaming_batch(StreamingCompoundTokenizer({}), forms)
        self.assertEqual(batch.unique_count, 3)
        self.assertNotEqual(batch.at(0).snapshot.word_sha256,
                            batch.at(1).snapshot.word_sha256)
        self.assertNotEqual(batch.at(0).word, batch.at(1).word)
        self.assertIs(batch.at(0), batch.at(3))
        self.assertIs(batch.at(1), batch.at(4))

    def test_picklable_immutable_and_sorted_fast_lookup(self):
        forms = ("zorro", "snöväg", "a", "zorro", "foo")
        original = prepare_streaming_batch(StreamingCompoundTokenizer(LEXICON),
                                           forms)
        self.assertEqual(original.unique_words, tuple(sorted(set(forms))))
        restored = pickle.loads(pickle.dumps(original))
        self.assertEqual(restored, original)
        self.assertIs(restored.at(0), restored.at(3))
        with self.assertRaises(FrozenInstanceError):
            original.words = ()
        with self.assertRaises(KeyError):
            original.for_word("absent")
        with self.assertRaises(TypeError):
            original.for_word(None)
        with self.assertRaises(IndexError):
            original.at(-1)
        with self.assertRaises(IndexError):
            original.at(len(forms))
        with self.assertRaises(IndexError):
            original.at(True)

    def test_empty_batch_and_limits_and_invalid_inputs(self):
        empty = prepare_streaming_batch(StreamingCompoundTokenizer({}), iter(()))
        self.assertEqual((empty.words,empty.unique_words,empty.occurrence_indices),
                         ((),(),()))
        self.assertEqual(empty.scanned_positions, 0)
        with self.assertRaises(KeyError):
            empty.for_word("anything")
        with self.assertRaises(TypeError):
            prepare_streaming_batch(CompoundTokenizer({}), ("x",))
        with self.assertRaises(TypeError):
            prepare_streaming_batch(StreamingCompoundTokenizer({}), "abc")
        with self.assertRaises(TypeError):
            prepare_streaming_batch(StreamingCompoundTokenizer({}), 12)
        with self.assertRaises(TypeError):
            prepare_streaming_batch(StreamingCompoundTokenizer({}), [None])
        with self.assertRaises(ValueError):
            prepare_streaming_batch(StreamingCompoundTokenizer({}), ["a", "b"],
                                    max_occurrences=1)
        with self.assertRaises(ValueError):
            prepare_streaming_batch(StreamingCompoundTokenizer({}), ["a"],
                                    max_occurrences=True)
        with self.assertRaises(ValueError):
            prepare_streaming_batch(StreamingCompoundTokenizer({}), ["\\ud800"])

    def test_reject_inconsistent_external_batch_replacement(self):
        batch = prepare_streaming_batch(StreamingCompoundTokenizer(LEXICON),
                                        ["foo", "bar", "foo"])
        with self.assertRaises(ValueError):
            replace(batch, occurrence_indices=(0, 0, 1))
        with self.assertRaises(ValueError):
            replace(batch, unique_words=("foo", "bar"))
        with self.assertRaises(ValueError):
            replace(batch, unique_prepared=(batch.unique_prepared[0],))

    def test_unique_control_still_returns_exact_original(self):
        forms = tuple(f"word{i:02}" for i in range(20))
        tokenizer = ObservedStreaming({})
        batch = prepare_streaming_batch(tokenizer, forms)
        self.assertEqual(batch.reused_occurrence_count, 0)
        self.assertEqual(len(tokenizer.source_calls), sum(map(len, forms)))
        for i, word in enumerate(forms):
            expected = prepare_streaming_compound(
                StreamingCompoundTokenizer({}), word,
            )
            self.assertEqual(batch.at(i), expected)


if __name__ == "__main__":
    unittest.main()
