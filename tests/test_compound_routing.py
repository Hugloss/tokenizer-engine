"""EXP014 focused controls using the actual public lexical analyzer and codec API."""
import unittest
from itertools import repeat
from tokenizer_engine.compounds import CompoundTokenizer, CompoundAnalysis, CompoundPiece, CompoundDecision
from tokenizer_engine.compound_routing import route_word, route_decision


class ToyCodec:
    """Explicit piece vocabulary, independent of the model's lexical ranking."""
    def __init__(self, special=()):
        self.special = dict(special)
        self.reverse = {code: surface for surface, code in self.special.items()}
        self.calls = []

    def encode(self, text):
        self.calls.append(text)
        if text in self.special:
            return [self.special[text]]
        return [ord(c)+100 for c in text]

    def decode(self, ids):
        return ''.join(self.reverse.get(i, chr(i-100)) for i in ids)


def alternate(word, surfaces):
    start = byte = 0
    pieces = []
    for surface in surfaces:
        end = start+len(surface)
        byte_end = byte+len(surface.encode('utf-8'))
        pieces.append(CompoundPiece(surface, surface, start, end, byte, byte_end))
        start, byte = end, byte_end
    assert start == len(word)
    return CompoundAnalysis(word, tuple(pieces), 1.0, 'recognized')


class CompoundRoutingTests(unittest.TestCase):
    def test_lower_rank_can_beat_top_rank_without_markers(self):
        t = CompoundTokenizer({'foo':500,'bar':500,'fo':5,'obar':5})
        d = t.decide('foobar',top_k=8)
        lexical = [tuple(p.surface for p in a.pieces) for a in d.alternatives if a.is_compound]
        self.assertEqual(lexical[:2], [('foo','bar'),('fo','obar')])
        codec = ToyCodec({'fo':801,'obar':802})
        top1 = route_decision(t.decide('foobar',top_k=1),codec.encode,codec.decode)
        top8 = route_decision(d,codec.encode,codec.decode)
        self.assertEqual(top1.source, 'whole')
        self.assertEqual(top8.source, 'compound')
        self.assertEqual(top8.ids,(801,802))
        self.assertEqual(top8.saved_tokens,4)
        self.assertEqual(codec.decode(list(top8.ids)), 'foobar')
        self.assertEqual([x.outcome for x in top8.candidates], ['whole','dominated','accepted'])

    def test_duplicate_surfaces_and_decode_skips_are_reused(self):
        t = CompoundTokenizer({'skog':20,'skogs':5,'väg':20})
        codec = ToyCodec()
        d = t.decide('skogsväg',top_k=8)
        found = [a for a in d.alternatives if a.is_compound]
        self.assertGreaterEqual(len(found),2)
        self.assertEqual([p.surface for p in found[0].pieces],['skogs','väg'])
        self.assertEqual([p.surface for p in found[1].pieces],['skogs','väg'])
        res = route_decision(d,codec.encode,codec.decode)
        self.assertEqual(len(res.candidates),2)
        self.assertEqual(res.encoder_calls,3)
        self.assertEqual(res.decoder_calls,1)
        self.assertEqual(res.source,'whole')

    def test_known_word_protected_by_default_even_with_collision(self):
        t = CompoundTokenizer({'fo':500,'obar':500,'foobar':1})
        codec = ToyCodec({'fo':801,'obar':802})
        safe = route_word('foobar',t,codec.encode,codec.decode)
        self.assertEqual(safe.source,'whole')
        self.assertTrue(safe.lexical_collision)
        self.assertTrue(safe.protected_known_word)
        self.assertEqual(safe.reason,'known_word_protected')
        self.assertEqual(safe.encoder_calls,1)
        unprotected = route_word('foobar',t,codec.encode,codec.decode,
                                 protect_known_words=False)
        self.assertEqual(unprotected.source,'compound')

    def test_known_noncompound_stays_whole(self):
        t = CompoundTokenizer({'telefon':20})
        c = ToyCodec()
        r = route_word('telefon',t,c.encode,c.decode)
        self.assertEqual(r.reason,'known_word_protected')
        self.assertEqual(len(r.candidates),1)

    def test_reject_shorter_stream_with_wrong_decoded_text(self):
        t = CompoundTokenizer({'ab':20,'cd':20})
        class NonConcatenative:
            def encode(self,text):
                return {'abcd':[200,201,202,203],'ab':[11],'cd':[12]}[text]
            def decode(self,ids):
                if ids == [11,12]:return 'xxxx'
                return ''.join({200:'a',201:'b',202:'c',203:'d'}[i] for i in ids)
        c=NonConcatenative()
        r=route_word('abcd',t,c.encode,c.decode)
        self.assertEqual(r.source,'whole')
        self.assertEqual(r.candidates[-1].outcome,'decode_mismatch')
        self.assertEqual(r.decoder_calls,2)

    def test_unicode_nul_emoji_empty_and_unknown(self):
        t=CompoundTokenizer({})
        for word in ('', 'å\x00🐎','छाता','snö väG'):
            r=route_word(word,t,lambda s:list(s.encode('utf-8')),
                         lambda ids:bytes(ids).decode('utf-8'))
            self.assertEqual(bytes(r.ids),word.encode('utf-8'))
            self.assertEqual(r.reason,'no_compound_candidate')

    def test_marker_free_decodes_with_only_ids(self):
        t=CompoundTokenizer({'skog':20,'väg':20,'arbete':20,'plats':20})
        for word in ('skogsväg','arbetsplats'):
            r=route_word(word,t,lambda s:list(s.encode('utf-8')),
                         lambda ids:bytes(ids).decode('utf-8'))
            self.assertEqual(bytes(r.ids).decode('utf-8'),word)
            self.assertEqual(r.saved_tokens,0)

    def test_precomputed_decision_does_not_need_analyzer(self):
        t=CompoundTokenizer({'fo':20,'obar':20})
        d=t.decide('foobar',top_k=8)
        c=ToyCodec({'fo':801,'obar':802})
        r=route_decision(d,c.encode,c.decode)
        self.assertEqual(r.source,'compound')
        self.assertIs(r.decision,d)
        self.assertEqual(r.encoder_calls,len(set(c.calls)))

    def test_invalid_forged_lexical_offsets_fail_closed(self):
        t=CompoundTokenizer({'ab':20,'cd':20})
        d=t.decide('abcd',top_k=8)
        malformed=alternate('abcd',('ab','cd'))
        wrong_first=CompoundPiece('ab','ab',1,3,0,2)
        bad=CompoundAnalysis('abcd',(wrong_first,malformed.pieces[1]),1.0,'recognized')
        forged=CompoundDecision(d.word,d.safe,d.suggested,(bad,),d.whole_word,
                                d.competing_compound,d.abstained,d.reason)
        c=ToyCodec()
        with self.assertRaisesRegex(ValueError,'not byte-exact'):
            route_decision(forged,c.encode,c.decode)

    def test_bad_ids_encoder_and_decoder_contracts(self):
        t=CompoundTokenizer({})
        for ids in ([True],[-1],[1.0],['str'],[]):
            with self.assertRaises((ValueError,TypeError)):
                route_word('a',t,lambda s:ids,lambda seq:'a')
        with self.assertRaisesRegex(ValueError,'cannot reconstruct'):
            route_word('ab',t,lambda s:[1],lambda seq:'other')
        with self.assertRaises(ValueError):
            route_word('ab',t,lambda s:[65,66],lambda seq:'ab',max_token_ids=1)
        with self.assertRaises(ValueError):
            route_word('ab',t,lambda s:[65,66],lambda seq:'ab',max_token_ids=True)
        with self.assertRaises(TypeError):
            route_word('ab',t,lambda s:[1],lambda seq:bytes([1]))
        with self.assertRaises(TypeError):
            route_word('ab',t,7,lambda seq:'ab')
        with self.assertRaisesRegex(ValueError,'exceeded token budget'):
            route_word('ab',t,lambda s:repeat(1),lambda seq:'ab',max_token_ids=4)

    def test_caching_repeated_component_across_different_structures(self):
        word='aaabba'
        d=CompoundDecision(word,alternate(word,('aaa','bba')),
                           alternate(word,('aaa','bba')),
                           (alternate(word,('aaa','bba')),
                            alternate(word,('aa','ab','ba')),
                            alternate(word,('aaa','b','ba'))),
                           None,None,False,'none')
        c=ToyCodec()
        r=route_decision(d,c.encode,c.decode)
        self.assertEqual(r.encoder_calls,len(set(c.calls)))
        self.assertGreater(r.encoder_cache_hits,0)
        self.assertEqual(r.decoder_calls,1)
        self.assertEqual(r.source,'whole')

if __name__=='__main__':unittest.main()
