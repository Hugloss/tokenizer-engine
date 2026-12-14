"""EXP043: exact complete route parity and immutable batch codec evidence."""

from dataclasses import FrozenInstanceError, replace
import pickle
import unittest

from tokenizer_engine.compiled_route_batch import (
    CompiledStreamingRouteBatch, compile_streaming_route_batch,
)
from tokenizer_engine.compiled_route_depths import compile_route_depths
from tokenizer_engine.compound_routing import route_decision
from tokenizer_engine.streaming_batch import prepare_streaming_batch
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer


class Codec:
    def __init__(self, pieces=()):
        self.tokens = {text: 2001+i for i,text in enumerate(pieces)}
        self.inverse = {
            code:text.encode("utf-8") for text,code in self.tokens.items()
        }
        self.encodes=0
        self.decodes=0

    def encode(self,text):
        self.encodes+=1
        if text in self.tokens:
            return [self.tokens[text]]
        return [1000+b for b in text.encode("utf-8")]

    def decode(self,ids):
        self.decodes+=1
        return b"".join(
            self.inverse[x] if x in self.inverse
            else bytes((x-1000,)) for x in ids
        ).decode("utf-8")


class CountedTokenizer(StreamingCompoundTokenizer):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.calls=[]

    def _edges(self,word,offset):
        self.calls.append((word,offset))
        return super()._edges(word,offset)


LEXICON={
    "skog":30, "väg":25, "snö":15, "arbete":25,
    "plats":20, "foo":500, "bar":500, "foobar":1,
    "tele":200, "fon":200, "telefon":1, "räka":20,
}
WORDS=("skogsväg","snöväg","foobar","skogsväg","telefon",
       "snöväg","nonsens","🐎","foobar","", "å\\x00🐎","foo")


class BatchRouteTests(unittest.TestCase):
    def test_complete_route_parity_all_depths_and_no_extra_callbacks(self):
        tokenizer=CountedTokenizer(LEXICON)
        prepared=prepare_streaming_batch(tokenizer,WORDS)
        self.assertEqual(len(tokenizer.calls),
                         sum(map(len,set(WORDS))))
        tokenizer.calls.clear()
        source=Codec(("skogs","väg","foo","bar","tele","fon"))
        expected=tuple(
            compile_route_depths(p.snapshot,source.encode,source.decode)
            for p in (prepared.at(i) for i in range(len(WORDS)))
        )
        candidate_codec=Codec(("skogs","väg","foo","bar","tele","fon"))
        compiled=compile_streaming_route_batch(
            prepared,candidate_codec.encode,candidate_codec.decode)
        self.assertIsInstance(compiled,CompiledStreamingRouteBatch)
        self.assertEqual(compiled.occurrence_count,len(WORDS))
        self.assertEqual(compiled.unique_count,len(set(WORDS)))
        self.assertEqual(compiled.reused_occurrence_count,
                         len(WORDS)-len(set(WORDS)))
        self.assertEqual(compiled.physical_encoder_calls,candidate_codec.encodes)
        self.assertEqual(compiled.physical_decoder_calls,candidate_codec.decodes)
        self.assertLess(candidate_codec.encodes,source.encodes)
        self.assertLess(candidate_codec.decodes,source.decodes)
        self.assertEqual(tokenizer.calls,[])
        before=candidate_codec.encodes,candidate_codec.decodes
        for i,word in enumerate(WORDS):
            for depth in (1,3,8,16):
                route=compiled.route_at(i,depth)
                self.assertEqual(route,expected[i].route(depth))
                self.assertEqual(route,compiled.route_for_word(word,depth))
                self.assertEqual(
                    candidate_codec.decode(list(route.ids)),word
                )
        # The explicit verification decoder calls above are separate
        # consumer calls; replays themselves must run no codec callbacks.
        after_validation=candidate_codec.encodes,candidate_codec.decodes
        for i in range(len(WORDS)):
            for depth in (1,3,8,16):
                compiled.route_at(i,depth)
        self.assertEqual(
            (candidate_codec.encodes,candidate_codec.decodes),
            after_validation,
        )
        self.assertEqual(before[0],candidate_codec.encodes)
        self.assertIs(compiled.route_at(0,8),compiled.route_at(3,8))

    def test_parity_against_direct_original_route_decision(self):
        tokenizer=StreamingCompoundTokenizer(LEXICON)
        prepared=prepare_streaming_batch(tokenizer,WORDS)
        codec=Codec(("skogs","väg","foo","bar"))
        plan=compile_streaming_route_batch(
            prepared,codec.encode,codec.decode,
            depths=(1,3,8,16),protect_known_words=False)
        direct_codec=Codec(("skogs","väg","foo","bar"))
        for i,word in enumerate(WORDS):
            for k in (1,3,8,16):
                expected=route_decision(
                    prepared.at(i).decision_top_k(k),
                    direct_codec.encode,direct_codec.decode,
                    protect_known_words=False,
                )
                self.assertEqual(plan.route_at(i,k),expected)
        self.assertFalse(plan.route_for_word("foobar",16).protected_known_word)

    def test_protected_known_words_and_utf8_are_unchanged(self):
        prepared=prepare_streaming_batch(
            StreamingCompoundTokenizer(LEXICON),
            ("foobar","foobar","telefon","telefon","å\\x00🐎","🐎","")
        )
        codec=Codec(("foo","bar","tele","fon"))
        plans=compile_streaming_route_batch(prepared,codec.encode,codec.decode)
        self.assertTrue(plans.route_for_word("foobar",1).protected_known_word)
        self.assertTrue(plans.route_for_word("telefon",16).protected_known_word)
        self.assertEqual(plans.route_at(0,16).source,"whole")
        for i,word in enumerate(prepared.words):
            self.assertEqual(codec.decode(list(plans.route_at(i,16).ids)),word)

    def test_one_codec_version_cannot_mutate_existing_plans(self):
        prepared=prepare_streaming_batch(
            StreamingCompoundTokenizer(LEXICON),("skogsväg","skogsväg"))
        byte_codec=Codec()
        split_codec=Codec(("skogs","väg"))
        byte_plan=compile_streaming_route_batch(
            prepared,byte_codec.encode,byte_codec.decode)
        split_plan=compile_streaming_route_batch(
            prepared,split_codec.encode,split_codec.decode)
        self.assertEqual(byte_plan.prepared,split_plan.prepared)
        self.assertEqual(byte_plan.unique_count,1)
        self.assertEqual(split_plan.unique_count,1)
        self.assertNotEqual(
            byte_plan.route_at(0,16).ids,split_plan.route_at(0,16).ids
        )
        # Different codec compilations must never rewrite previously
        # retained routes or replace callback identities.
        self.assertEqual(byte_plan.route_at(0,16).word,"skogsväg")
        self.assertEqual(split_plan.route_at(0,16).word,"skogsväg")

    def test_picklable_frozen_complete_results_and_indexes(self):
        prepared=prepare_streaming_batch(
            StreamingCompoundTokenizer(LEXICON),
            ("skogsväg","foobar","skogsväg"))
        codec=Codec(("skogs","väg"))
        original=compile_streaming_route_batch(
            prepared,codec.encode,codec.decode)
        restored=pickle.loads(pickle.dumps(original))
        self.assertEqual(restored,original)
        self.assertIs(restored.route_at(0,16),restored.route_at(2,16))
        with self.assertRaises(FrozenInstanceError):
            original.unique_plans=()
        with self.assertRaises(IndexError):
            original.route_at(-1,1)
        with self.assertRaises(IndexError):
            original.route_at(len(prepared.words),1)
        with self.assertRaises(IndexError):
            original.route_at(True,1)
        with self.assertRaises(KeyError):
            original.route_for_word("missing",1)
        with self.assertRaises(TypeError):
            original.route_for_word(None,1)
        with self.assertRaises(KeyError):
            original.route_at(0,2)
        with self.assertRaises(TypeError):
            original.route_at(0,True)

    def test_empty_batch_validates_all_callbacks_and_constraints(self):
        prepared=prepare_streaming_batch(StreamingCompoundTokenizer({}),())
        codec=Codec()
        result=compile_streaming_route_batch(
            prepared,codec.encode,codec.decode)
        self.assertEqual((result.occurrence_count,result.unique_count), (0,0))
        self.assertEqual((result.physical_encoder_calls,
                          result.physical_decoder_calls), (0,0))
        self.assertEqual((codec.encodes,codec.decodes),(0,0))
        with self.assertRaises(TypeError):
            compile_streaming_route_batch(None,codec.encode,codec.decode)
        with self.assertRaises(TypeError):
            compile_streaming_route_batch(prepared,None,codec.decode)
        with self.assertRaises(TypeError):
            compile_streaming_route_batch(prepared,codec.encode,None)
        for bad in ((),[],(0,),(17,),(1,True),(1,1),(3,1),("1",)):
            with self.subTest(depths=bad), self.assertRaises(ValueError):
                compile_streaming_route_batch(
                    prepared,codec.encode,codec.decode,depths=bad)
        with self.assertRaises(TypeError):
            compile_streaming_route_batch(
                prepared,codec.encode,codec.decode,protect_known_words=1)
        for bad in (0,-1,True,1000001,1.5):
            with self.subTest(budget=bad), self.assertRaises(ValueError):
                compile_streaming_route_batch(
                    prepared,codec.encode,codec.decode,max_token_ids=bad)

    def test_invalid_codec_and_budget_propagate_exact_original_error(self):
        prepared=prepare_streaming_batch(
            StreamingCompoundTokenizer(LEXICON),("skogsväg",))
        codec=Codec()
        with self.assertRaisesRegex(ValueError,"exceeded token budget"):
            compile_streaming_route_batch(
                prepared,codec.encode,codec.decode,max_token_ids=1)
        with self.assertRaisesRegex(ValueError,"cannot reconstruct"):
            compile_streaming_route_batch(
                prepared,codec.encode,lambda ids:"bad")
        with self.assertRaisesRegex(ValueError,"non-integer/negative"):
            compile_streaming_route_batch(
                prepared,lambda text:[True],codec.decode)
        with self.assertRaisesRegex(ValueError,"non-integer/negative"):
            compile_streaming_route_batch(
                prepared,lambda text:[1.5],codec.decode)

    def test_bad_external_consistency_replacement_fails(self):
        prepared=prepare_streaming_batch(
            StreamingCompoundTokenizer(LEXICON),("skogsväg","foobar"))
        codec=Codec()
        original=compile_streaming_route_batch(
            prepared,codec.encode,codec.decode)
        with self.assertRaises(ValueError):
            replace(original,unique_plans=original.unique_plans[:1])
        with self.assertRaises(ValueError):
            replace(original,physical_encoder_calls=0)
        with self.assertRaises(ValueError):
            replace(original,depths=(1,))


if __name__=="__main__":
    unittest.main()
