"""WSD014 first-party synthetic algorithm and provenance tests; no publisher data."""

from dataclasses import replace
import hashlib
import json
import unittest

from experiments.swewic_char_context.model import (
    CharContextCompiler, GRAM_SIZES, token_grams,
)
from experiments.swewic_char_context.evaluate import (
    _decisions, _paired, _scores, _selected, GRID,
)
from experiments.swewic_evaluation.source_preflight import read_jsonl
from experiments.swewic_prediction.baselines import (
    ContextFeatureCompiler, choose_threshold,
)


def focus(text, term="bilade"):
    offset = text.index(term)
    return {
        "context": text,
        "word": {"text": term,
                 "location": {"start": offset, "stop": offset + len(term)}},
    }


def row(a, b, same, term="bilade"):
    return {
        "first": focus(a, term),
        "second": focus(b, term),
        "label": "same_sense" if same else "different_sense",
        "meta": {"hidden_label_proxy": "MUST_NOT_BE_A_FEATURE"},
    }


def split(name, rows):
    raw = "".join(json.dumps(item, ensure_ascii=False) + "\n"
                  for item in rows).encode("utf-8")
    return read_jsonl(raw, split=name,
                      expected_sha256=hashlib.sha256(raw).hexdigest(),
                      expected_count=len(rows))


class TrainOnlyCharacterContextTests(unittest.TestCase):
    def setUp(self):
        self.train = split("train", [
            row("Vi bilade genom skogsvägen.", "Jag bilade över skogsvägar.", True),
            row("De bilade upp byggmaterialet.", "Hon bilade till Åbo.", False),
            row("Jag bilade till Västerås.", "De bilade ner till Europa.", True),
            row("Byggaren bilade bort betongen.", "Hon bilade genom Norge.", False),
        ])
        self.dev = split("dev", [
            row("Jag bilade till Helsingfors.", "De bilade upp golvet.", False),
            row("Åsa bilade till Oslo.", "Vi bilade genom Finland.", True),
        ])
        self.words = ContextFeatureCompiler(self.train)
        self.char = CharContextCompiler(self.train, self.words)

    def test_padded_gram_sizes_and_accent_surfaces(self):
        self.assertEqual(GRAM_SIZES, (3, 4, 5))
        grams = token_grams("skogsvägen")
        self.assertTrue(grams["^sk"])
        self.assertTrue(grams["gen$"])
        self.assertTrue(all(3 <= len(term) <= 5 for term in grams))
        self.assertTrue(token_grams("ö")["^ö$"])
        self.assertFalse(token_grams(""))
        with self.assertRaises(ValueError):
            token_grams("\ud800")
        with self.assertRaises(ValueError):
            token_grams("x" * 257)

    def test_same_context_is_one_and_disjoint_is_zero(self):
        a = self.train.cases[0].first
        self.assertAlmostEqual(self.char.similarity(a, a), 1.0, places=14)
        p = self.train.cases[0]
        self.assertAlmostEqual(self.char.score_pair(p),
                               self.char.similarity(p.second, p.first),
                               places=14)
        self.assertTrue(0 <= self.char.score_pair(p) <= 1)

    def test_training_idf_is_read_only_and_dev_cannot_fit(self):
        with self.assertRaisesRegex(ValueError, "train only"):
            CharContextCompiler(self.dev, self.words)
        unknown = ContextFeatureCompiler(self.train)
        changed = replace(self.train, source_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "matching original train"):
            CharContextCompiler(changed, unknown)
        with self.assertRaises(TypeError):
            self.char.idf["forbidden"] = 1.0
        with self.assertRaises(TypeError):
            self.char.prepared_grams["forged"] = {}

    def test_exact_focus_exclusion_and_prepared_index_reuse(self):
        pair = self.train.cases[0]
        grams = self.char.grams_for(pair.first)
        self.assertIs(grams, self.char.grams_for(pair.first))
        self.assertTrue("skogsvägen" not in grams)
        self.assertFalse(any(g in grams for g in token_grams("bilade")
                             if "bilad" in g))
        key = (pair.first.document.sha256,
               pair.first.mention.start, pair.first.mention.end)
        self.assertIs(self.char.prepared_grams[key], grams)
        self.assertEqual(self.char.training_occurrences, 2 * len(self.train.cases))
        self.assertEqual(len(self.char.feature_inventory_sha256), 64)

    def test_test_data_and_gold_permutations_cannot_update_train_features(self):
        old_idf = dict(self.char.idf)
        old_sha = self.char.feature_inventory_sha256
        original = self.char.score_pair(self.dev.cases[0])
        modified_gold = replace(self.dev.cases[0], gold_same=True)
        self.assertEqual(original, self.char.score_pair(modified_gold))
        _scores(self.dev.cases, self.words, self.char)
        self.assertEqual(dict(self.char.idf), old_idf)
        self.assertEqual(self.char.feature_inventory_sha256, old_sha)

    def test_train_fitting_rejects_mismatched_compilers(self):
        another = split("train", [
            row("Jag bilade till Norge.", "Vi bilade upp golvet.", False)
        ])
        with self.assertRaisesRegex(ValueError, "matching original train"):
            CharContextCompiler(another, self.words)
        with self.assertRaises(TypeError):
            self.char.grams_for("not a focus")

    def test_fixed_three_scores_and_declared_half_half_blend(self):
        scores = _scores(self.dev.cases, self.words, self.char)
        self.assertEqual(set(scores), {"word_idf", "char_idf", "blend_50_50"})
        self.assertEqual(len(scores["word_idf"]), 2)
        for word, char, blend in zip(scores["word_idf"], scores["char_idf"],
                                     scores["blend_50_50"]):
            self.assertAlmostEqual(blend, .5 * (word + char), places=14)
        thresholds = {
            k: choose_threshold(self.dev, x, grid=GRID)[0]
            for k, x in scores.items()
        }
        predictions = _decisions(scores, thresholds)
        self.assertEqual(set(predictions), set(scores))
        self.assertEqual(tuple(len(x) for x in predictions.values()), (2, 2, 2))
        self.assertEqual(len(GRID), 21)

    def test_dev_only_minimum_gain_and_fixed_tie_rule(self):
        self.assertEqual(_selected({"word_idf": 273, "char_idf": 277,
                                    "blend_50_50": 277}), ("blend_50_50", False))
        self.assertEqual(_selected({"word_idf": 273, "char_idf": 278,
                                    "blend_50_50": 277}), ("char_idf", True))
        self.assertEqual(_selected({"word_idf": 280, "char_idf": 276,
                                    "blend_50_50": 281}), ("blend_50_50", False))
        with self.assertRaises(ValueError):
            _selected({"word_idf": 500, "char_idf": 500})

    def test_exact_paired_source_identity_and_counting(self):
        cases = self.dev.cases
        controls = {
            "word_idf": (False, True),
            "char_idf": (False, False),
            "blend_50_50": (True, True),
        }
        paired = _paired(cases, controls, scope="WSD014:synthetic")
        self.assertEqual(paired["char_idf"]["total"], 2)
        self.assertEqual(paired["char_idf"]["baseline_only_correct"], 1)
        self.assertEqual(paired["char_idf"]["candidate_only_correct"], 0)
        self.assertEqual(paired["blend_50_50"]["candidate_minus_baseline_correct"], -1)
        self.assertEqual(paired["char_idf"]["gold_sha256"],
                         paired["blend_50_50"]["gold_sha256"])

    def test_unicode_offset_controls_and_malformed_text(self):
        original = split("train", [
            row("Åsa 🐎 bilade ner till Umeå.", "Vi bilade genom Småland.", True),
            row("NUL\x00 här bilade till Oslo.", "De bilade till Malmö.", True),
        ])
        baseline = ContextFeatureCompiler(original)
        model = CharContextCompiler(original, baseline)
        for case in original.cases:
            self.assertTrue(0 <= model.score_pair(case) <= 1)
            for item in (case.first, case.second):
                doc, mention = item.document, item.mention
                self.assertEqual(
                    doc.byte_offsets[mention.start],
                    len(doc.text[:mention.start].encode("utf-8")))
        with self.assertRaises((ValueError, UnicodeEncodeError)):
            split("train", [row("Jag bilade \ud800 till Oslo.",
                                "Hon bilade upp golvet.", False)])


if __name__ == "__main__":
    unittest.main()
