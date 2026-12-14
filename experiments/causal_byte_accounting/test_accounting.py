"""EXP011 fixed mathematical likelihood and byte-codec controls."""

import math
import unittest
from itertools import product

from accounting import (exact_byte_string_score, prefix_token_revisions,
                        score_token_path)

EOS = -1
VOCAB = {1:b"a", 2:b"b", 3:b"ab"}


def uniform_model(vocab=VOCAB, eos=EOS):
    n=len(vocab)+1
    p=-math.log(n)
    return lambda prefix: {token:p for token in (*vocab,eos)}


def conditional_model(prefix):
    """Explicit properly normalized context-dependent toy probabilities."""
    if prefix==():
        probs={1:.4, 2:.1, 3:.4, EOS:.1}
    elif prefix==(1,):
        probs={1:.1,2:.7,3:.1,EOS:.1}
    elif prefix==(1,2):
        probs={1:.1,2:.1,3:.3,EOS:.5}
    elif prefix==(3,):
        probs={1:.1,2:.05,3:.05,EOS:.8}
    else:
        probs={1:.25,2:.25,3:.25,EOS:.25}
    return {key:math.log(value) for key,value in probs.items()}


class MathematicalControls(unittest.TestCase):
    def test_overlap_path_vs_exact_byte_mass(self):
        pred=uniform_model()
        path=score_token_path("ab",(3,),VOCAB,EOS,pred)
        exact=exact_byte_string_score("ab",VOCAB,EOS,pred)
        self.assertEqual((path.original_utf8_bytes,path.emitted_tokens,path.events_including_eos),(2,1,2))
        self.assertAlmostEqual(path.neg_log2_token_path,4.)
        self.assertAlmostEqual(path.token_path_bits_per_byte,2.)
        self.assertEqual(exact.supported_tokenizations,2)
        self.assertAlmostEqual(math.exp(exact.log_probability_bytes),5/64)
        self.assertAlmostEqual(exact.exact_bits_per_byte,math.log2(64/5)/2)
        self.assertGreater(path.token_path_bits_per_byte,exact.exact_bits_per_byte)

    def test_unique_tokenization_path_matches_exact(self):
        pred=uniform_model()
        path=score_token_path("a",(1,),VOCAB,EOS,pred)
        exact=exact_byte_string_score("a",VOCAB,EOS,pred)
        self.assertEqual(exact.supported_tokenizations,1)
        self.assertAlmostEqual(path.neg_log2_token_path,exact.exact_neg_log2_bytes)
        self.assertAlmostEqual(path.token_path_bits_per_byte,4.)

    def test_different_canonical_path_has_different_path_bpb(self):
        pred=uniform_model()
        merged=score_token_path("ab",(3,),VOCAB,EOS,pred)
        separate=score_token_path("ab",(1,2),VOCAB,EOS,pred)
        self.assertEqual(merged.token_path_bits_per_byte,2.)
        self.assertEqual(separate.token_path_bits_per_byte,3.)
        self.assertEqual(exact_byte_string_score("ab",VOCAB,EOS,pred).supported_tokenizations,2)

    def test_nonconstant_conditional_logprob_exact(self):
        expected=.4*.8+.4*.7*.5
        exact=exact_byte_string_score("ab",VOCAB,EOS,conditional_model)
        self.assertAlmostEqual(math.exp(exact.log_probability_bytes),expected)
        selected=score_token_path("ab",(3,),VOCAB,EOS,conditional_model)
        self.assertAlmostEqual(2**(-selected.neg_log2_token_path),.4*.8)
        self.assertLess(exact.exact_bits_per_byte,selected.token_path_bits_per_byte)

    def test_brute_independent_uniform_enumeration(self):
        # Exhaustively compare against direct probability sum over enumerated paths.
        for n in range(1,7):
            for chars in product("ab",repeat=n):
                raw="".join(chars)
                def enumerate_paths(s):
                    if not s:
                        return [()]
                    out=[]
                    for token_id,piece in VOCAB.items():
                        t=piece.decode("ascii")
                        if s.startswith(t):
                            out += [(token_id,*tail) for tail in enumerate_paths(s[len(t):])]
                    return out
                paths=enumerate_paths(raw)
                expected=sum(4**(-(len(path)+1)) for path in paths)
                result=exact_byte_string_score(raw,VOCAB,EOS,uniform_model())
                self.assertEqual(result.supported_tokenizations,len(paths))
                self.assertAlmostEqual(math.exp(result.log_probability_bytes),expected)

    def test_binary_utf8_parts_need_not_be_individually_decodable(self):
        pieces={0:b"\xc3",1:b"\xa5",2:b"\x00",3:b"\xf0",4:b"\x9f",5:b"\x90",6:b"\x8e"}
        p=score_token_path("å\x00🐎",(0,1,2,3,4,5,6),pieces,EOS,uniform_model(pieces))
        self.assertEqual(p.original_utf8_bytes,7)
        self.assertEqual(p.emitted_tokens,7)
        self.assertAlmostEqual(p.neg_log2_token_path,24.)
        self.assertAlmostEqual(p.token_path_bits_per_byte,24/7)

    def test_real_null_byte_not_padding_and_empty_string(self):
        p=score_token_path("\x00",(0,),{0:b"\x00"},EOS,uniform_model({0:b"\x00"}))
        self.assertAlmostEqual(p.token_path_bits_per_byte,2.)
        empty=score_token_path("",(),VOCAB,EOS,uniform_model())
        self.assertEqual(empty.emitted_tokens,0)
        self.assertIsNone(empty.token_path_bits_per_byte)
        self.assertAlmostEqual(empty.neg_log2_token_path,2.)

    def test_exact_string_refuses_truncated_enumeration(self):
        many={1:b"a",2:b"aa"}
        with self.assertRaisesRegex(ValueError,"budget_exceeded"):
            exact_byte_string_score("a"*20,many,EOS,uniform_model(many),max_paths=100)
        with self.assertRaisesRegex(ValueError,"budget_exceeded"):
            exact_byte_string_score("a"*65,VOCAB,EOS,uniform_model(),max_bytes=64)

    def test_unrepresentable_byte_string_has_zero_supported_paths(self):
        r=exact_byte_string_score("å",VOCAB,EOS,uniform_model())
        self.assertEqual(r.supported_tokenizations,0)
        self.assertEqual(r.log_probability_bytes,-math.inf)
        self.assertEqual(r.exact_bits_per_byte,math.inf)

    def test_duplicate_byte_pieces_still_distinct_paths(self):
        both={1:b"a",2:b"a"}
        x=exact_byte_string_score("a",both,EOS,uniform_model(both))
        self.assertEqual(x.supported_tokenizations,2)
        self.assertAlmostEqual(math.exp(x.log_probability_bytes),2/9)

    def test_log_mass_not_just_maximum_path(self):
        x=exact_byte_string_score("ab",VOCAB,EOS,uniform_model())
        merged=score_token_path("ab",(3,),VOCAB,EOS,uniform_model())
        self.assertGreater(math.exp(x.log_probability_bytes),2**(-merged.neg_log2_token_path))


class InputAndCausalityControls(unittest.TestCase):
    def test_model_only_observes_previous_token_ids(self):
        seen=[]
        def predictor(prefix):
            seen.append(prefix)
            return uniform_model()(prefix)
        score_token_path("ab",(1,2),VOCAB,EOS,predictor)
        self.assertEqual(seen,[(),(1,),(1,2)])

    def test_missing_extra_or_unnormalized_distribution_rejected(self):
        examples=[lambda prefix:{1:-math.log(3),2:-math.log(3),3:-math.log(3)},
                  lambda prefix:{1:0.,2:0.,3:0.,EOS:0.},
                  lambda prefix:{1:-math.log(5),2:-math.log(5),3:-math.log(5),EOS:-math.log(5),55:-math.log(5)},
                  lambda prefix:{1:math.nan,2:-math.log(4),3:-math.log(4),EOS:-math.log(4)},
                  lambda prefix:{1:math.inf,2:-math.log(4),3:-math.log(4),EOS:-math.log(4)}]
        for callback in examples:
            with self.subTest(callback=callback),self.assertRaises(ValueError):
                score_token_path("a",(1,),VOCAB,EOS,callback)

    def test_wrong_bytes_unknown_ids_and_invalid_eos_rejected(self):
        for path in ((1,),(1,3),(1,99),(True,),[1,2]):
            with self.subTest(path=path),self.assertRaises(ValueError):
                score_token_path("ab",path,VOCAB,EOS,uniform_model())
        with self.assertRaises(ValueError): score_token_path("a",(1,),VOCAB,1,uniform_model())
        with self.assertRaises(ValueError): score_token_path("a",(1,),{1:b""},EOS,uniform_model())

    def test_surrogate_rejected(self):
        with self.assertRaises(ValueError):
            score_token_path("bad\ud800",(),VOCAB,EOS,uniform_model())

    def test_zero_probability_target_is_infinite_loss(self):
        def probs(prefix):
            return {1:-math.inf,2:-math.log(3),3:-math.log(3),EOS:-math.log(3)}
        p=score_token_path("a",(1,),VOCAB,EOS,probs)
        self.assertEqual(p.token_path_bits_per_byte,math.inf)

    def test_prefix_revisions_reported_separately(self):
        def merge_encode(s):
            return {"":(),"a":(1,),"ab":(3,)}[s]
        def byte_encode(s):
            return tuple({"a":1,"b":2}[c] for c in s)
        self.assertEqual(prefix_token_revisions("ab",merge_encode,VOCAB,EOS)["previous_token_prefix_revisions"],1)
        self.assertEqual(prefix_token_revisions("ab",byte_encode,VOCAB,EOS)["previous_token_prefix_revisions"],0)

    def test_invalid_prefix_codec_rejected(self):
        with self.assertRaises(ValueError):
            prefix_token_revisions("ab",lambda s:(1,) if s else (),VOCAB,EOS)
        with self.assertRaises(ValueError):
            prefix_token_revisions("ab",lambda s:(999,),VOCAB,EOS)

    def test_enumerator_rejects_bad_budget(self):
        with self.assertRaises(ValueError):
            exact_byte_string_score("a",VOCAB,EOS,uniform_model(),max_paths=0)
        with self.assertRaises(ValueError):
            exact_byte_string_score("a",VOCAB,EOS,uniform_model(),max_bytes=0)


if __name__=="__main__":
    unittest.main()
