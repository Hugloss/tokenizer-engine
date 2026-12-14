"""EXP013 exact finite-state marginal DP against independent EXP011 enumeration."""

from itertools import product
import math
import unittest
from dataclasses import FrozenInstanceError

from forward import (compile_byte_lattice,compile_state_model,score_bytes_forward)
from accounting import exact_byte_string_score

EOS=-1
TOKENS={1:b'a',2:b'aa'}
STATES=(0,1)
PROBS={0:{1:math.log(.55),2:math.log(.35),EOS:math.log(.10)},
       1:{1:math.log(.25),2:math.log(.50),EOS:math.log(.25)}}
TRANS={(state,t):(1-state if t==2 else state) for state in STATES for t in TOKENS}


def compiled(text, vocab=TOKENS, states=STATES, probabilities=PROBS, transitions=TRANS,
             initial_state=0):
    lattice=compile_byte_lattice(text,vocab)
    model=compile_state_model(lattice,states,initial_state,EOS,probabilities,transitions)
    return lattice,model


def oracle(prefix, probs=PROBS, transitions=TRANS):
    state=0
    for token_id in prefix:
        state=transitions[(state,token_id)]
    return probs[state]


class ExactEquivalenceTests(unittest.TestCase):
    def test_all_tiny_prefix_lengths_agree_with_exhaustive(self):
        for n in range(0,11):
            target='a'*n
            lattice,model=compiled(target)
            observed=score_bytes_forward(lattice,model)
            expected=exact_byte_string_score(target,TOKENS,EOS,oracle,max_paths=200)
            self.assertEqual(observed.exact_path_count,expected.supported_tokenizations)
            self.assertAlmostEqual(observed.exact_log_probability,expected.log_probability_bytes,places=12)
            if n:
                self.assertAlmostEqual(observed.exact_bits_per_byte,expected.exact_bits_per_byte,places=12)
            else:
                self.assertIsNone(observed.exact_bits_per_byte)
                self.assertAlmostEqual(math.exp(observed.exact_log_probability),.1)

    def test_fixed_fibonacci_28657_paths(self):
        lattice,model=compiled('a'*22)
        self.assertEqual(lattice.exact_path_count,28657)
        self.assertEqual(lattice.edge_count,43)
        score=score_bytes_forward(lattice,model)
        self.assertEqual(score.unique_reachable_state_positions,44)
        self.assertEqual(score.evaluated_state_edges,82)
        self.assertGreater(score.exact_bits_per_byte,0)
        self.assertTrue(math.isfinite(score.exact_log_probability))

    def test_very_long_exact_result_without_exhaustive_enumeration(self):
        lattice,model=compiled('a'*256)
        result=score_bytes_forward(lattice,model)
        self.assertGreater(lattice.exact_path_count,10**40)
        self.assertEqual(result.reusable_byte_match_edges,511)
        self.assertTrue(math.isfinite(result.exact_bits_per_byte))

    def test_two_valid_paths_with_distinct_byte_piece_ids(self):
        vocabulary={1:b'a',2:b'b',3:b'ab'}
        probs={0:{1:math.log(.4),2:math.log(.1),3:math.log(.4),EOS:math.log(.1)},
               1:{1:math.log(.1),2:math.log(.2),3:math.log(.4),EOS:math.log(.3)}}
        trans={(state,token):(1-state if token in (1,3) else state)
               for state in STATES for token in vocabulary}
        lattice,model=compiled('ab',vocabulary,STATES,probs,trans)
        def predictor(prefix):
            state=0
            for token_id in prefix:
                state=trans[(state,token_id)]
            return probs[state]
        exact=exact_byte_string_score('ab',vocabulary,EOS,predictor)
        dp=score_bytes_forward(lattice,model)
        self.assertEqual(dp.exact_path_count,2)
        self.assertAlmostEqual(dp.exact_log_probability,exact.log_probability_bytes)

    def test_duplicate_byte_strings_with_distinct_token_ids(self):
        vocabulary={1:b'a',2:b'a'}
        probs={0:{1:math.log(.4),2:math.log(.4),EOS:math.log(.2)},
               1:{1:math.log(.25),2:math.log(.25),EOS:math.log(.5)}}
        trans={(state,token):(1-state if token==1 else state)
               for state in STATES for token in vocabulary}
        lattice,model=compiled('aa',vocabulary,STATES,probs,trans)
        dp=score_bytes_forward(lattice,model)
        self.assertEqual(dp.exact_path_count,4)
        def predictor(prefix):
            state=0
            for token_id in prefix:
                state=trans[(state,token_id)]
            return probs[state]
        exact=exact_byte_string_score('aa',vocabulary,EOS,predictor)
        self.assertAlmostEqual(dp.exact_log_probability,exact.log_probability_bytes)

    def test_unicode_nul_and_unaligned_piece_bytes(self):
        raw=b'\xc3\xa5\x00\xf0\x9f\x90\x8e'
        vocabulary={i:bytes([b]) for i,b in enumerate(raw)}
        prob={0:{**{i:-math.log(8) for i in vocabulary},EOS:-math.log(8)}}
        transitions={(0,token):0 for token in vocabulary}
        lattice,model=compiled('å\x00🐎',vocabulary,(0,),prob,transitions)
        result=score_bytes_forward(lattice,model)
        self.assertEqual(result.target_byte_count,7)
        self.assertEqual(result.exact_path_count,1)
        self.assertAlmostEqual(result.exact_bits_per_byte,24/7)
        self.assertEqual(lattice.target,raw)

    def test_unrepresentable_bytes_keep_zero_mass(self):
        lattice,model=compiled('z')
        result=score_bytes_forward(lattice,model)
        self.assertEqual(result.exact_path_count,0)
        self.assertEqual(result.exact_log_probability,-math.inf)
        self.assertEqual(result.exact_bits_per_byte,math.inf)

    def test_empty_string_exact_eos_only(self):
        lattice,model=compiled('')
        score=score_bytes_forward(lattice,model)
        self.assertEqual((score.exact_path_count,score.target_byte_count),(1,0))
        self.assertIsNone(score.exact_bits_per_byte)
        self.assertAlmostEqual(math.exp(score.exact_log_probability),.1)

    def test_same_lattice_supports_different_normalized_models(self):
        lattice,model=compiled('aaaa')
        changed={0:{1:math.log(.1),2:math.log(.2),EOS:math.log(.7)},
                 1:{1:math.log(.3),2:math.log(.1),EOS:math.log(.6)}}
        second=compile_state_model(lattice,STATES,0,EOS,changed,TRANS)
        self.assertEqual(lattice.exact_path_count,5)
        self.assertNotEqual(score_bytes_forward(lattice,model).exact_log_probability,
                            score_bytes_forward(lattice,second).exact_log_probability)
        self.assertEqual(model.logprob_by_state[0][0],PROBS[0][1])

    def test_compiled_records_immutable(self):
        lattice,model=compiled('aa')
        with self.assertRaises(FrozenInstanceError):
            lattice.exact_path_count=99
        with self.assertRaises(TypeError):
            model.logprob_by_state[0][0]=0.


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.lattice,self.model=compiled('aaaa')

    def test_reject_bad_vocabulary_and_eos(self):
        for invalid in ({},{1:b''},{True:b'a'},{1:'a'},{1:b'a',2:bytearray(b'aa')}):
            with self.subTest(vocab=repr(invalid)),self.assertRaises(ValueError):
                compile_byte_lattice('a',invalid)
        with self.assertRaises(ValueError):
            compile_state_model(self.lattice,STATES,0,1,PROBS,TRANS)

    def test_reject_malformed_model_states(self):
        for states in ((0,0),(),(True,1),[0,1]):
            with self.subTest(states=states),self.assertRaises(ValueError):
                compile_state_model(self.lattice,states,0,EOS,PROBS,TRANS)
        with self.assertRaises(ValueError):
            compile_state_model(self.lattice,STATES,3,EOS,PROBS,TRANS)

    def test_reject_missing_extra_transition(self):
        missing={k:v for k,v in TRANS.items() if k!=(1,2)}
        extra={**TRANS,(0,99):0}
        invalid={**TRANS,(0,1):99}
        for bad in (missing,extra,invalid):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                compile_state_model(self.lattice,STATES,0,EOS,PROBS,bad)

    def test_reject_non_normalized_and_nan_probabilities(self):
        wrong={0:{**PROBS[0],1:0.},1:PROBS[1]}
        missing={0:{1:PROBS[0][1],EOS:PROBS[0][EOS]},1:PROBS[1]}
        nan={0:{**PROBS[0],1:math.nan},1:PROBS[1]}
        positive={0:{**PROBS[0],1:math.inf},1:PROBS[1]}
        for probs in (wrong,missing,nan,positive):
            with self.subTest(probs=probs),self.assertRaises(ValueError):
                compile_state_model(self.lattice,STATES,0,EOS,probs,TRANS)

    def test_reject_resource_budget_abuse(self):
        with self.assertRaisesRegex(ValueError,'budget_exceeded'):
            compile_byte_lattice('a'*50,TOKENS,max_bytes=2)
        with self.assertRaisesRegex(ValueError,'budget_exceeded'):
            compile_byte_lattice('a'*50,TOKENS,max_edges=5)
        with self.assertRaisesRegex(ValueError,'budget_exceeded'):
            compile_state_model(self.lattice,STATES,0,EOS,PROBS,TRANS,max_cells=1)

    def test_reject_surrogate_and_model_lattice_mismatch(self):
        with self.assertRaises(ValueError):
            compile_byte_lattice('bad\ud800',TOKENS)
        other=compile_byte_lattice('aa',{9:b'aa'})
        with self.assertRaises(ValueError):
            score_bytes_forward(other,self.model)

    def test_reject_boolean_probability_and_identity(self):
        vals={0:{**PROBS[0],1:True},1:PROBS[1]}
        with self.assertRaises(ValueError):
            compile_state_model(self.lattice,STATES,0,EOS,vals,TRANS)
        with self.assertRaises(ValueError):
            compile_byte_lattice('a',{1:b'a'},max_bytes=True)


if __name__=='__main__':
    unittest.main()
