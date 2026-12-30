import json
from hashlib import sha256
import unittest
from types import SimpleNamespace
from experiments.compound_editorial_qualification import (
    GuardedCompound, read_emea, read_lexin, freeze_editorial)
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer


def receipt(raw, source, name):
    r = json.dumps(dict(source_id=source, original_filename=name,
        sha256=sha256(raw).hexdigest(), bytes_verified=len(raw),
        training_authorized=False, operator_use_scope="private, no training")).encode()
    return r, sha256(r).hexdigest()


class TestEditorial(unittest.TestCase):
    def test_emea_markers_and_nonreversible(self):
        raw = b"fiktionhusen\tfiktion|s+hus(en)\nfantom\tfantom\nfantomspel\tfantom+spel\n"
        rb, pin = receipt(raw, "TOK-D065", "candidates.sv.txt")
        rows, counts = read_emea(raw, rb, receipt_sha=pin)
        self.assertEqual(counts["nonreversible_or_nonlexical"], 1)
        self.assertEqual(sum(r.positive for r in rows), 1)
        self.assertEqual(next(r.boundaries for r in rows if r.positive), (6,))

    def test_lexin_xml_identity_and_scope(self):
        raw = b'<Dictionary><Article ArticleID="1"><Lemma Value="fantom"/><Lexeme><Compound ArticleID="2">fantom|spel</Compound></Lexeme></Article><Article ArticleID="2"><Lemma Value="fantom|spel"/></Article></Dictionary>'
        rb, pin = receipt(raw, "TOK-D069", "swe_swe.xml")
        rows, links, counts = read_lexin(raw, rb, receipt_sha=pin)
        self.assertEqual(counts["unique_linked_identity"], 1)
        self.assertEqual(rows[0].boundaries, (6,))
        self.assertEqual(links[rows[0].word], "2")
        primary = SimpleNamespace(partition_of=lambda word: None)
        arms, pairs, report = freeze_editorial((), rows, links, prior={"fantom"}, primary=primary,
                                                 cp_train=(), cp_valid=())
        self.assertEqual(report["lexin"]["surface_novel"]["positive"], 1)
        self.assertEqual(report["lexin"]["strict"]["positive"], 0)
        self.assertFalse(pairs)

    def test_guard_does_not_assert_derivation_from_suffix(self):
        entries = {"fantom": "noun", "skap": "noun", "fantomskap": "noun",
                   "spel": "noun"}
        tokenizer = CompoundTokenizer({w:10.0 for w in entries}, split_penalty=0.2, whole_bonus=0)
        morph = MorphologyAnalyzer(entries, rule_profile="productive")
        guard = GuardedCompound(tokenizer, morph, entries)
        self.assertTrue(tokenizer.analyze("fantomskap")[0].is_compound)
        decision = guard.analyze("fantomskap")[0]
        self.assertFalse(decision.is_compound)
        self.assertTrue(decision.verify_round_trip())
        self.assertTrue(guard.analyze("fantomspel")[0].is_compound)
