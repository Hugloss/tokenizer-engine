"""EXP017: public lexical snapshots + marker-free ID routing integration.

Authored toy token vocabularies, not trained tokenizers or Swedish gold data.
"""

import unittest
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_routing import route_decision


class CountingTokenizer(CompoundTokenizer):
    def __init__(self, lexicon, **kwargs):
        super().__init__(lexicon, **kwargs)
        self.analyze_count = 0

    def analyze(self, word, *, top_k=1):
        self.analyze_count += 1
        return super().analyze(word, top_k=top_k)


class PieceCodec:
    def __init__(self, pieces=None):
        self.pieces = dict(pieces or {})
        self.reverse = {value: key for key, value in self.pieces.items()}
        self.encode_calls = 0

    def encode(self, text):
        self.encode_calls += 1
        return [self.pieces[text]] if text in self.pieces else [ord(c) + 100000 for c in text]

    def decode(self, ids):
        return ''.join(self.reverse[i] if i in self.reverse else chr(i - 100000) for i in ids)


class WorkflowTests(unittest.TestCase):
    def test_one_lexical_scan_multiple_independent_codecs(self):
        splitter = CountingTokenizer({'skog': 100, 'väg': 100, 'skogs': 20})
        snapshot = prepare_compound(splitter, 'skogsväg')
        self.assertEqual(splitter.analyze_count, 1)
        self.assertEqual(snapshot.analyses, snapshot.decision.alternatives)
        shallow = snapshot.decision_top_k(1)
        deep = snapshot.decision_top_k(8)
        short_codec = PieceCodec({'skogs': 901, 'väg': 902})
        char_codec = PieceCodec()
        first = route_decision(shallow, short_codec.encode, short_codec.decode)
        second = route_decision(deep, char_codec.encode, char_codec.decode)
        self.assertEqual(splitter.analyze_count, 1)
        self.assertIs(first.decision, shallow)
        self.assertIs(second.decision, deep)
        self.assertEqual(first.source, 'compound')
        self.assertEqual(first.saved_tokens, len('skogsväg') - 2)
        self.assertEqual(second.source, 'whole')
        self.assertEqual(short_codec.decode(list(first.ids)), snapshot.word)
        self.assertEqual(char_codec.decode(list(second.ids)), snapshot.word)
        self.assertEqual(first.candidates[1].surfaces, ('skogs', 'väg'))
        self.assertEqual(snapshot.analyses[0].byte_boundaries, (5,))

    def test_known_word_collision_remains_safe_across_depths(self):
        splitter = CountingTokenizer({'fo': 500, 'obar': 500, 'foobar': 1})
        snapshot = prepare_compound(splitter, 'foobar')
        codec = PieceCodec({'fo': 901, 'obar': 902})
        for k in (1, 3, 8, 16):
            decision = snapshot.decision_top_k(k)
            self.assertTrue(decision.abstained)
            self.assertTrue(decision.safe.verify_round_trip())
            route = route_decision(decision, codec.encode, codec.decode)
            self.assertTrue(route.protected_known_word)
            self.assertEqual(route.source, 'whole')
            self.assertEqual(codec.decode(list(route.ids)), 'foobar')
        opt_out = route_decision(snapshot.decision_top_k(16), codec.encode, codec.decode,
                                 protect_known_words=False)
        self.assertEqual(opt_out.source, 'compound')
        self.assertEqual(codec.decode(list(opt_out.ids)), 'foobar')
        self.assertEqual(splitter.analyze_count, 1)

    def test_linked_edit_and_unicode_utf8_byte_offsets(self):
        splitter = CountingTokenizer({'arbete': 20, 'plats': 20, 'snö': 20, 'väg': 20})
        codec = PieceCodec()
        for word, left in (('arbetsplats', 'arbets'), ('snöväg', 'snö')):
            snapshot = prepare_compound(splitter, word)
            decision = snapshot.decision_top_k(8)
            route = route_decision(decision, codec.encode, codec.decode)
            self.assertEqual(codec.decode(list(route.ids)).encode('utf-8'), word.encode('utf-8'))
            self.assertTrue(decision.suggested.verify_round_trip())
            self.assertEqual(decision.suggested.pieces[0].surface, left)
            self.assertEqual(decision.suggested.pieces[0].byte_end, len(left.encode('utf-8')))
        self.assertEqual(splitter.analyze_count, 2)

    def test_unknown_empty_nul_emoji_no_hidden_normalization(self):
        splitter = CountingTokenizer({})
        for word in ('', '🐎', 'å\x00🐎', 'नमस्ते', 'snö väg'):
            snapshot = prepare_compound(splitter, word)
            route = route_decision(snapshot.decision_top_k(16),
                                   lambda s: list(s.encode('utf-8')),
                                   lambda ids: bytes(ids).decode('utf-8'))
            self.assertEqual(bytes(route.ids), word.encode('utf-8'))
            self.assertEqual(route.reason, 'no_compound_candidate')
            self.assertEqual(route.saved_tokens, 0)
        self.assertEqual(splitter.analyze_count, 5)

    def test_shorter_invalid_decoder_is_rejected_without_rescanning(self):
        splitter = CountingTokenizer({'ab':20, 'cd':20})
        snapshot = prepare_compound(splitter, 'abcd')
        def encode(text):
            return {'abcd':[201,202,203,204], 'ab':[11], 'cd':[12]}[text]
        def decode(ids):
            if ids == [11,12]:
                return 'wxyz'
            return ''.join({201:'a',202:'b',203:'c',204:'d'}[i] for i in ids)
        result = route_decision(snapshot.decision_top_k(8), encode, decode)
        self.assertEqual(result.source,'whole')
        self.assertEqual(result.candidates[-1].outcome,'decode_mismatch')
        self.assertEqual(decode(list(result.ids)),'abcd')
        self.assertEqual(splitter.analyze_count,1)

    def test_repeat_consumer_slices_preserve_same_rank_and_abstention(self):
        splitter = CountingTokenizer({'aaaaa':15,'aaaaaa':16},max_parts=8)
        snapshot = prepare_compound(splitter,'a'*44)
        self.assertEqual(snapshot.analysis_top_k(2),snapshot.analysis_top_k(16)[:2])
        for k in (1,2,8,16):
            self.assertIs(snapshot.decision_top_k(k).safe,snapshot.decision.safe)
        self.assertEqual(splitter.analyze_count,1)


if __name__ == '__main__':
    unittest.main()
