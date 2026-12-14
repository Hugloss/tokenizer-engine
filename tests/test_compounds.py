"""Independent numerical, Unicode and admission controls for lexical lattice DP."""

import math
import unittest
from tokenizer_engine.compounds import CompoundTokenizer


class CompoundTests(unittest.TestCase):
    def test_s_linker_reconstructs_exact_surface_and_lexemes(self):
        tokenizer=CompoundTokenizer({"skog":20,"väg":20})
        output=tokenizer.analyze("skogsväg")[0]
        self.assertTrue(output.is_compound)
        self.assertEqual(tuple(p.surface for p in output.pieces),("skogs","väg"))
        self.assertEqual(tuple(p.lexeme for p in output.pieces),("skog","väg"))
        self.assertEqual(output.pieces[0].linker,"s")
        self.assertEqual(output.boundaries,(5,))
        self.assertTrue(output.verify_round_trip())

    def test_final_e_elision_and_no_phantom_edit(self):
        vocab={"arbete":50,"plats":50}
        p=CompoundTokenizer(vocab).analyze("arbetsplats")[0]
        self.assertEqual(tuple(x.lexeme for x in p.pieces),("arbete","plats"))
        self.assertEqual(p.pieces[0].edit,"drop_final_e_add_s")
        self.assertEqual(p.pieces[0].surface,"arbets")
        self.assertTrue(p.verify_round_trip())
        without=CompoundTokenizer(vocab,allow_drop_e_s=False).analyze("arbetsplats")[0]
        self.assertEqual(without.status,"unknown")

    def test_accents_byte_offsets_and_no_silent_normalization(self):
        tokenizer=CompoundTokenizer({"snö":20,"väg":20,"näsa":20,"hus":20})
        p=tokenizer.analyze("snöväg")[0]
        self.assertEqual(p.boundaries,(3,))
        self.assertEqual(p.byte_boundaries,(4,))
        self.assertTrue(p.verify_round_trip())
        self.assertEqual(tokenizer.analyze("SNÖVÄG")[0].status,"unknown")
        for word in ("", "😀", "a\x00b", "नमस्ते", "snö väG"):
            self.assertTrue(tokenizer.analyze(word)[0].verify_round_trip())

    def test_dangling_linker_and_rare_ambiguous_alternatives(self):
        t=CompoundTokenizer({"skog":20,"skogs":5,"väg":20})
        p=t.analyze("skogsväg",top_k=3)
        self.assertEqual(len(p),3)
        self.assertEqual(tuple(x.pieces[0].lexeme for x in p),("skog","skogs",None))
        self.assertTrue(all(x.verify_round_trip() for x in p))
        self.assertEqual(t.analyze("skogs")[0].pieces[0].lexeme,"skogs")
        self.assertEqual(CompoundTokenizer({"skog":40}).analyze("skogs")[0].status,"unknown")

    def test_known_simplex_prefers_whole(self):
        t=CompoundTokenizer({"telefon":50,"tele":10,"fon":10})
        self.assertEqual(t.analyze("telefon")[0].pieces[0].lexeme,"telefon")
        self.assertFalse(t.analyze("telefon")[0].is_compound)

    def test_exact_topk_vs_independent_exhaustive_enumeration(self):
        vocab={"skog":12,"skogs":7,"väg":11,"arbete":9,"plats":13,
               "aa":15,"aaaa":10,"aaa":10}
        t=CompoundTokenizer(vocab,max_parts=4)
        for word in ("skogsväg","arbetsplats","aaaa","aaaaaa","skog","ingenting"):
            choices=[]
            def visit(pos,score,path):
                if pos==len(word):
                    choices.append((score,path))
                    return
                if len(path)==4:
                    return
                for end,entry in t._edges(word,pos):
                    gain=math.log1p(entry.frequency)
                    if path:
                        gain-=t.split_penalty
                    elif end==len(word):
                        gain+=t.whole_bonus
                    gain-=t.linker_penalty if entry.linker else 0
                    gain-=t.edit_penalty if entry.edit else 0
                    visit(end,score+gain, path+((pos,end,entry.lexeme,entry.linker,entry.edit),))
            visit(0,0.,())
            choices=[(s,path) for s,path in choices if s>=t.unknown_score]
            choices.sort(key=lambda v:(-v[0],len(v[1]),v[1]))
            choices.append((t.unknown_score,()))
            choices.sort(key=lambda v:(-v[0],len(v[1]),v[1]))
            got=t.analyze(word,top_k=8)
            self.assertEqual(len(got),min(8,len(choices)))
            for answer,(score,route) in zip(got,choices):
                self.assertAlmostEqual(answer.score,score)
                self.assertEqual(tuple((p.start,p.end,p.lexeme,p.linker,p.edit)
                                       for p in answer.pieces if answer.status=="recognized"),route)

    def test_admission_failures(self):
        for bad in ({"":1},{"a":2},{"x":0},{"x":float('inf')},
                    {"x":True},{"a b":3},{1:3}):
            with self.assertRaises((ValueError,TypeError)):
                CompoundTokenizer(bad)
        with self.assertRaises(TypeError):CompoundTokenizer([])
        for k in (0,-1,17,True):
            with self.assertRaises(ValueError):CompoundTokenizer({"ok":2}).analyze("ok",top_k=k)
        with self.assertRaises(ValueError):CompoundTokenizer({"ok":2},max_parts=1)
        with self.assertRaises(ValueError):CompoundTokenizer({"ok":2},whole_bonus=float('nan'))
        with self.assertRaises(ValueError):CompoundTokenizer({"ok":2},max_word_length=2).analyze("abc")
        with self.assertRaises(ValueError):CompoundTokenizer({"ok":2}).analyze("\ud800")

    def test_optional_e_linker_is_explicit(self):
        vocabulary={"hund":40,"hus":40}
        self.assertEqual(CompoundTokenizer(vocabulary).analyze("hundehus")[0].status,"unknown")
        p=CompoundTokenizer(vocabulary,allow_e=True).analyze("hundehus")[0]
        self.assertEqual(tuple(x.lexeme for x in p.pieces),("hund","hus"))
        self.assertEqual(p.pieces[0].linker,"e")


if __name__=='__main__':unittest.main()
