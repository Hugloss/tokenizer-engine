"""Authored inputs only. No external files, model installs or downloads needed."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock

from preflight import ReviewedWord, certify, family_bucket
from sparv_teacher import (Analysis, batch_loss, load_sparv, observe, prepare_training,
                           training_observations)


def fixture():
    def root(group):
        return next(f"r{i}" for i in range(1000) if family_bucket(f"r{i}") == group)

    train, dev, test = map(root, ("train", "validation", "test"))
    rows = [ReviewedWord("a", "råhus", (train, train), (2,), "compound"),
            ReviewedWord("b", "råhus", (train, train), (2,), "compound"),
            ReviewedWord("c", "qxyz", (train,), (), "root"),
            ReviewedWord("v", "dev", (dev, dev), (1,), "compound"),
            ReviewedWord("excluded", "mixed", (test, train), (2,), "compound")]
    for i in range(50):
        rows.append(ReviewedWord(f"t{i}", f"test{i}", (test, test), (2,), "compound"))
        rows.append(ReviewedWord(f"r{i}", f"root{i}", (test,), (), "root"))
    return tuple(rows)


def analyze(s):
    if s == "råhus":
        return False, (Analysis(("rå", "hus"), ("L1", "L2"), 0.9),
                       Analysis(("råh", "us"), ("L3", "L4"), 0.1))
    return False, ()


def prepare():
    words = fixture()
    return prepare_training(words, (), analyze, expected_manifest=certify(words).input_manifest_sha256)


class TeacherTests(unittest.TestCase):
    def test_calls_are_train_only_and_deduplicated(self):
        words = fixture()
        spy = Mock(side_effect=analyze)
        rows, observations, counts = prepare_training(
            words, (), spy, expected_manifest=certify(words).input_manifest_sha256)
        self.assertEqual([x.args for x in spy.call_args_list], [("qxyz",), ("råhus",)])
        self.assertEqual(counts["matched_exposures"], 1)
        self.assertEqual(counts["teacher_abstained_surfaces"], 1)
        self.assertEqual(len(observations[1].alternatives), 2)
        self.assertEqual(observations[1].byte_offsets, (3,))
        self.assertEqual(rows[1].teacher, (2,))
        self.assertEqual(rows[1].wrong, (1,))
        self.assertEqual(rows[0].teacher, rows[0].wrong)

    def test_refuse_before_analysis(self):
        spy = Mock()
        words = fixture()
        for subset, pin in [(words, "changed"), (words[:-1], certify(words[:-1]).input_manifest_sha256)]:
            with self.assertRaises(ValueError):
                training_observations(subset, (), spy, expected_manifest=pin)
        spy.assert_not_called()

    def test_abstentions(self):
        word = SimpleNamespace(surface="abcde", source_id="fixture")
        for parts, status in [([], "no_analysis"), ([("abc", "de"), ("ab", "cde")], "ambiguous"),
                              ([("ab", "de")], "nonliteral"), ([tuple("abcde")], "over_capacity")]:
            result = observe(word, lambda s: (True, tuple(Analysis(p, p, 1.) for p in parts)))
            self.assertEqual((result.status, result.gaps), (status, ()))

    def test_manifest_digest_checked_first(self):
        with TemporaryDirectory() as td:
            (Path(td) / "provenance.json").write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "digest"):
                load_sparv(td, manifest_sha256="0" * 64)

    def test_neural_arms(self):
        try:
            import torch
        except ImportError:
            self.skipTest("requires neural extra")
        from tokenizer_engine.neural import segment_pool
        rows, _, _ = prepare()
        logits = torch.tensor([[0., 0., 0., 0., 0.], [0., -1., 1., 0., 0.]], requires_grad=True)
        mask = torch.tensor([[True]*4 + [False], [True]*5])
        result = segment_pool(torch.ones(2, 5, 3), mask, logits)
        gold, teacher, wrong = [batch_loss(result, rows, a) for a in ("gold", "teacher", "wrong")]
        self.assertLess(gold.item(), teacher.item())
        self.assertLess(teacher.item(), wrong.item())
        teacher.backward()
        self.assertTrue(torch.isfinite(logits.grad).all())

    def test_control_and_combining_mark_abstentions(self):
        from sparv_teacher import _control
        self.assertEqual(_control("ab", (1,)), ())
        word = SimpleNamespace(surface="a\u030ab", source_id="fixture")
        result = observe(word, lambda s: (False, (Analysis(("a", "\u030ab"), ("a", "b"), 1.),)))
        self.assertEqual(result.status, "combining_mark")

    def test_fit_requires_permission_and_matches_exposures(self):
        from unittest.mock import patch
        from sparv_teacher import fit_matched
        words = fixture()
        pin = certify(words).input_manifest_sha256
        with self.assertRaises(PermissionError):
            fit_matched(words, (), analyze, expected_manifest=pin, permission_ref="")
        with self.assertRaisesRegex(ValueError, "no matched"):
            fit_matched(words, (), lambda s: (False, ()), expected_manifest=pin,
                        permission_ref="authored")
        try:
            import torch
        except ImportError:
            self.skipTest("requires neural extra")
        with patch("exp008_neural.EPOCHS", 1), patch("exp008_neural.SEEDS", (11,)):
            models, _, _, counts = fit_matched(
                words, (), analyze, expected_manifest=pin, permission_ref="authored")
        self.assertEqual(counts["matched_exposures"], 1)
        self.assertEqual(set(models), {(11, name) for name in ("gold", "teacher", "wrong")})
        self.assertFalse(torch.equal(models[11, "teacher"].head.weight,
                                     models[11, "wrong"].head.weight))

    def test_capacity_checked_before_queries(self):
        from dataclasses import replace
        words = tuple(replace(w, boundaries=(1, 2, 3, 4)) if w.source_id == "t0" else w
                      for w in fixture())
        spy = Mock()
        with self.assertRaisesRegex(ValueError, "capacity"):
            prepare_training(words, (), spy, expected_manifest=certify(words).input_manifest_sha256)
        spy.assert_not_called()

    def test_model_reader_rejects_unexpected_classes(self):
        import io
        import pickle
        from sparv_teacher import _ModelReader
        with self.assertRaisesRegex(ValueError, "model class"):
            _ModelReader(io.BytesIO(pickle.dumps(Path("fixture")))).load()
