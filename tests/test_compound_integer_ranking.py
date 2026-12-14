"""EXP018: independently enumerated quantized integer compound scores."""

from dataclasses import replace
import math
import random
import sys
import unittest
from pathlib import Path

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_integer_ranking import StableCompoundRanker
from tokenizer_engine.compound_routing import route_decision


def exhaustive(lattice, profile):
    """Independent complete path enumeration, with terminal-score recomputation."""
    routes = []
    def visit(start, path):
        if start == len(lattice.word):
            gains = sum(e.integer_gain for e in path)
            penalties = (len(path) - 1) * profile.split_penalty
            penalties += sum(profile.linker_penalty for e in path if e.linker)
            penalties += sum(profile.edit_penalty for e in path if e.edit)
            score = gains - penalties + (profile.whole_bonus if len(path) == 1 else 0)
            if score >= profile.unknown_score:
                routes.append((score, path))
            return
        if len(path) >= profile.max_parts:
            return
        for edge in lattice.edges[start]:
            visit(edge.end, path + (edge,))
    if lattice.word:
        visit(0,())
    routes.sort(key=lambda item:(-item[0],len(item[1]),tuple(
        (e.start,e.end,e.lexeme,e.linker,e.edit) for e in item[1])))
    return routes


class IntegerCompoundTests(unittest.TestCase):
    def test_exact_oracle_ambiguous_repeated_character_word(self):
        splitter = CompoundTokenizer({'aaaaa':15,'aaaaaa':16},max_parts=8)
        ranker = StableCompoundRanker(splitter)
        lattice = ranker.compile_word('a'*44)
        oracle = exhaustive(lattice,ranker.profile)
        self.assertGreater(len(oracle),16)
        for k in (1,2,3,8,16):
            answers = ranker.rank_compiled(lattice,top_k=k)
            self.assertEqual(len(answers),k)
            for answer,(score,path) in zip(answers,oracle[:k]):
                self.assertEqual(answer.integer_score,score)
                self.assertEqual(tuple((p.start,p.end,p.lexeme,p.linker,p.edit)
                         for p in answer.analysis.pieces),
                         tuple((e.start,e.end,e.lexeme,e.linker,e.edit) for e in path))
                self.assertTrue(answer.analysis.verify_round_trip())
        self.assertEqual(ranker.rank_compiled(lattice,top_k=16)[:2],
                         ranker.rank_compiled(lattice,top_k=2))
        # Original float DP's finite-width tie ranking is *not* prefix stable;
        # keep this negative control, never overwrite its frozen behavior.
        historic = {k: splitter.analyze('a'*44, top_k=k)[0].boundaries
                    for k in (1,2,3,8,16)}
        self.assertGreater(len(set(historic.values())),1)

    def test_lexical_linkers_and_edit_score_formula(self):
        for lexicon,word in (({'skog':20,'väg':20},'skogsväg'),
                             ({'arbete':20,'plats':20},'arbetsplats'),
                             ({'skog':20,'skogs':5,'väg':20},'skogsväg'),
                             ({'aa':1,'bb':1},'somethingelse')):
            ranker = StableCompoundRanker(CompoundTokenizer(lexicon))
            lattice = ranker.compile_word(word)
            oracle = exhaustive(lattice,ranker.profile)
            ranked = ranker.rank_compiled(lattice,top_k=16)
            self.assertEqual(tuple(v.integer_score for v in ranked[:len(oracle)]),
                             tuple(s for s,_ in oracle[:16]))
            self.assertTrue(all(v.analysis.verify_round_trip() for v in ranked))
            self.assertEqual(lattice.byte_offsets[-1],len(word.encode('utf-8')))
            for edges in lattice.edges:
                for e in edges:
                    expected = e.integer_gain
                    expected -= ranker.profile.linker_penalty if e.linker else 0
                    expected -= ranker.profile.edit_penalty if e.edit else 0
                    self.assertEqual(e.integer_transition_gain,expected)
            if oracle:
                self.assertEqual(ranked[0].integer_score,oracle[0][0])

    def test_whole_vs_compound_collision_and_downstream_decoding(self):
        ranker = StableCompoundRanker(CompoundTokenizer({'fo':500,'obar':500,'foobar':1}))
        lattice = ranker.compile_word('foobar')
        decision = ranker.decide_compiled(lattice,top_k=8)
        self.assertTrue(decision.abstained)
        self.assertFalse(decision.safe.is_compound)
        self.assertTrue(decision.competing_compound.is_compound)
        encode = lambda s: ([801] if s=='fo' else [802] if s=='obar' else [ord(c)+10000 for c in s])
        decode = lambda ids: ''.join('fo' if i==801 else 'obar' if i==802 else chr(i-10000) for i in ids)
        safe = route_decision(decision, encode, decode)
        optional = route_decision(decision,encode,decode,protect_known_words=False)
        self.assertEqual(safe.source,'whole')
        self.assertEqual(optional.source,'compound')
        self.assertEqual(decode(list(optional.ids)),'foobar')

    def test_unicode_unknown_empty_nul(self):
        t=StableCompoundRanker(CompoundTokenizer({'snö':20,'väg':20}))
        for word in ('', '🐎', 'å\x00🐎','नमस्ते', 'snöväg'):
            lattice=t.compile_word(word)
            answers=t.rank_compiled(lattice,top_k=8)
            self.assertTrue(all(a.analysis.verify_round_trip() for a in answers))
            self.assertEqual(lattice.byte_offsets[-1],len(word.encode('utf-8')))
            self.assertEqual(answers[0].analysis.word,word)

    def test_frozen_fixture_prefix_independence_for_313_words(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'/'compound_lattice'))
        try:
            from fixture import make_fixture
        finally:
            sys.path.pop(0)
        lexicon,splits=make_fixture()
        ranker=StableCompoundRanker(CompoundTokenizer(lexicon))
        count=0
        for rows in splits.values():
            for row in rows:
                lattice=ranker.compile_word(row.word)
                full=ranker.rank_compiled(lattice,top_k=16)
                for k in (1,2,3,8,16):
                    self.assertEqual(ranker.rank_compiled(lattice,top_k=k),full[:k])
                self.assertTrue(all(v.analysis.verify_round_trip() for v in full))
                count+=1
        self.assertEqual(count,313)

    def test_stale_and_forged_profiles_fail_closed(self):
        a=StableCompoundRanker(CompoundTokenizer({'skog':20,'väg':20}))
        b=StableCompoundRanker(CompoundTokenizer({'skog':20,'väg':21}))
        lattice=a.compile_word('skogsväg')
        with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):
            b.rank_compiled(lattice)
        with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):
            a.rank_compiled(replace(lattice,profile_fingerprint='0'*64))
        with self.assertRaisesRegex(ValueError,'word fingerprint mismatch'):
            a.rank_compiled(replace(lattice,word_sha256='0'*64))
        with self.assertRaises(ValueError):
            a.rank_compiled(replace(lattice,edges=((),)))

    def test_budgets_and_inputs(self):
        t=StableCompoundRanker(CompoundTokenizer({'aa':20,'aaaa':10}))
        for bad in (None, 42, b'aaa'):
            with self.assertRaises(TypeError):t.compile_word(bad)
        with self.assertRaises(ValueError):t.compile_word('\ud800')
        with self.assertRaises(ValueError):t.compile_word('aaaaaa',max_edges=1)
        with self.assertRaises(ValueError):t.rank_compiled(t.compile_word('a'*32),top_k=16,max_updates=1)
        for bad in (0,-1,17,True,1.2):
            with self.assertRaises(ValueError):t.rank_compiled(t.compile_word('aaaa'),top_k=bad)
        with self.assertRaises(ValueError):StableCompoundRanker(CompoundTokenizer({}),digits=True)
        with self.assertRaises(ValueError):StableCompoundRanker(CompoundTokenizer({}),digits=2)
        with self.assertRaises(TypeError):StableCompoundRanker({})

    def test_unknown_fallback_ties_do_not_change_first_choice_across_k(self):
        # Mathematically equal quantized whole-word and fallback objective.
        frequency = 20.0
        t = CompoundTokenizer({'aa':frequency},
                              unknown_score=math.log1p(frequency)+1.5)
        ranker = StableCompoundRanker(t)
        lattice = ranker.compile_word('aa')
        full = ranker.rank_compiled(lattice,top_k=16)
        self.assertEqual(full[0].analysis.status,'recognized')
        self.assertEqual(full[1].analysis.status,'unknown')
        self.assertEqual(full[0].integer_score,full[1].integer_score)
        for k in (1,2,3,8,16):
            self.assertEqual(ranker.rank_compiled(lattice,top_k=k),full[:k])

        # Equal-score compound versus fallback, without a known whole form.
        gain = round(math.log1p(frequency) * ranker.profile.scale)
        threshold = (2 * gain - ranker.profile.split_penalty)/ranker.profile.scale
        t = CompoundTokenizer({'aa':frequency,'bb':frequency},unknown_score=threshold)
        ranker = StableCompoundRanker(t)
        lattice = ranker.compile_word('aabb')
        full = ranker.rank_compiled(lattice,top_k=16)
        self.assertEqual(full[0].analysis.status,'recognized')
        self.assertEqual(full[1].analysis.status,'unknown')
        self.assertEqual(full[0].integer_score,full[1].integer_score)
        for k in (1,2,3,8,16):
            self.assertEqual(ranker.rank_compiled(lattice,top_k=k),full[:k])

    def test_random_small_lattices_match_independent_exhaustive_enumeration(self):
        rng = random.Random(18018)
        forms = ('aa','as','sa','se','ea','ae','ss','aaa','aee','see','ase','sea')
        for trial in range(90):
            chosen = rng.sample(forms, rng.randint(3,7))
            lexicon = {word:rng.randint(1,50) for word in chosen}
            tokenizer = CompoundTokenizer(lexicon,max_parts=4,
                allow_s=bool(trial%2),allow_e=bool((trial//2)%2),
                allow_drop_e_s=True,split_penalty=float(trial%3))
            ranker = StableCompoundRanker(tokenizer)
            word = ''.join(rng.choices(chosen,k=rng.randint(1,3)))
            lattice = ranker.compile_word(word)
            all_expected = exhaustive(lattice,ranker.profile)
            complete = ranker.rank_compiled(lattice,top_k=16)
            for i,(score,path) in enumerate(all_expected[:16]):
                self.assertEqual(complete[i].analysis.status,'recognized')
                self.assertEqual(complete[i].integer_score,score)
                self.assertEqual(tuple((p.start,p.end,p.lexeme,p.linker,p.edit)
                    for p in complete[i].analysis.pieces),
                    tuple((e.start,e.end,e.lexeme,e.linker,e.edit) for e in path))
            if len(all_expected)<16:
                self.assertEqual(complete[-1].analysis.status,'unknown')
            for k in (1,2,3,8,16):
                self.assertEqual(ranker.rank_compiled(lattice,top_k=k),complete[:k])

    def test_profile_weights_public_and_deterministic(self):
        t=CompoundTokenizer({'skog':20,'väg':20})
        a,b=StableCompoundRanker(t),StableCompoundRanker(t)
        self.assertEqual(a.profile,b.profile)
        self.assertEqual(len(a.profile.fingerprint),64)
        self.assertEqual(a.profile.scale,10**12)
        self.assertTrue(a.profile.compiled_entry_weights)
        self.assertEqual(a.compile_word('skogsväg'),b.compile_word('skogsväg'))


if __name__=='__main__':unittest.main()
