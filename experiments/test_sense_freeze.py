"""Authored controls for the separate pre-inference commitment; no sources."""
from copy import deepcopy
from hashlib import sha256
import unittest

from tokenizer_engine.sense_id_eval import SenseIdCase, SenseIdPrediction

from .receipt import receipt_sha256
from .sense_freeze import (PriorExposure, audit_frozen_authored, freeze_sha256,
                           prepare_freeze, run_frozen_authored)


def inputs():
    cases = (SenseIdCase("Månen är rund. Månen lyser.", "månen", ("moon", "moon")),
             SenseIdCase("En stol står här.", "stol", ("chair",)))
    inventory = {"månen": ["moon", "other-moon"], "stol": ["chair", "other-chair"]}
    documents = ("new:one", "new:two")
    prior = PriorExposure({"old:one"}, {sha256(b"Old document.").hexdigest()},
                          {"äldre"}, {"old-sense"})
    settings = dict(source_review_sha256="1"*64, exposure_review_sha256="2"*64,
                    commit="a"*40, configuration={"deterministic": True, "rank": 1})
    return cases, inventory, documents, prior, settings


class SenseFreezeTests(unittest.TestCase):
    def setUp(self):
        self.cases, self.inventory, self.documents, self.prior, self.settings = inputs()

    def freeze(self):
        return prepare_freeze(self.cases, self.inventory, self.documents, self.prior,
                              **self.settings)

    def run_frozen(self, freeze, predict, *, digest=None, created="2027-01-01T00:00:00Z"):
        return run_frozen_authored(self.cases, self.inventory, self.documents,
                                   self.prior, predict, freeze=freeze,
                                   trusted_freeze_sha256=digest or freeze_sha256(freeze),
                                   created_utc=created, **self.settings)

    def test_roundtrip(self):
        frozen = self.freeze()
        self.assertEqual(frozen["counts"], dict(cases=2, documents=2, occurrences=3,
                                                surfaces=2, senses=4))
        self.assertFalse(frozen["source_authorization_verified"])
        self.assertFalse(frozen["historical_exposure_complete"])
        answers = iter([SenseIdPrediction("moon", 0.9),
                        SenseIdPrediction(None), SenseIdPrediction("other-chair", 0.3)])
        receipt = self.run_frozen(frozen, lambda *_: next(answers))
        audit_frozen_authored(frozen, receipt, trusted_freeze_sha256=freeze_sha256(frozen),
                             trusted_receipt_sha256=receipt_sha256(receipt))
        self.assertEqual(receipt["arms"]["producer"]["metrics"]["accuracy"], 1/3)
        self.assertFalse(receipt["promotion_eligible"])
        reordered = {s: list(reversed(v)) for s, v in reversed(list(self.inventory.items()))}
        self.inventory = reordered
        self.assertEqual(freeze_sha256(frozen), freeze_sha256(self.freeze()))

    def test_no_predict_on_changed_frozen_input(self):
        frozen = self.freeze()
        for change in (
                lambda: self.settings.update(configuration={"rank": 2}),
                lambda: self.settings.update(source_review_sha256="3"*64),
                lambda: self.settings.update(exposure_review_sha256="4"*64),
                lambda: self.settings.update(commit="b"*40),
                lambda: setattr(self, "documents", ("new:replacement", "new:two")),
                lambda: self.inventory["månen"].append("new-sense"),
                lambda: setattr(self, "cases", (SenseIdCase(self.cases[0].text, "månen",
                     ("other-moon", "moon")), self.cases[1])),
                lambda: setattr(self, "prior", PriorExposure({"old:one", "old:extra"},
                    self.prior.document_sha256, self.prior.surfaces, self.prior.sense_ids))):
            self.setUp()
            change()
            with self.assertRaises(ValueError):
                self.run_frozen(frozen, lambda *_: self.fail("prediction before freeze match"))

    def test_overlap_axes_fail_closed(self):
        for prior in (
                PriorExposure({"new:one"}, self.prior.document_sha256,
                              self.prior.surfaces, self.prior.sense_ids),
                PriorExposure(self.prior.document_ids,
                    {sha256(self.cases[0].text.encode()).hexdigest()},
                    self.prior.surfaces, self.prior.sense_ids),
                PriorExposure(self.prior.document_ids, self.prior.document_sha256,
                              {"MA\u030aNEN"}, self.prior.sense_ids),
                # Exposed candidate ID even though no gold occurrence uses it.
                PriorExposure(self.prior.document_ids, self.prior.document_sha256,
                              self.prior.surfaces, {"other-chair"})):
            self.prior = prior
            with self.assertRaisesRegex(ValueError, "exposure overlap"):
                self.freeze()

    def test_preflight_invalid(self):
        for change in (
                lambda: self.settings.update(commit="abcd123"),
                lambda: self.settings.update(source_review_sha256=""),
                lambda: self.settings.update(configuration={"rank": float("nan")}),
                lambda: setattr(self, "documents", ("new:one", "new:one")),
                lambda: self.inventory.update({"unused": ["unused-sense"]}),
                lambda: setattr(self, "cases", (SenseIdCase(self.cases[0].text, "månen",
                     ("moon",)), self.cases[1])),
                lambda: setattr(self, "cases", (self.cases[0], self.cases[0])),
                lambda: self.inventory.update({"MÅNEN": ["alien"]})):
            self.setUp()
            with self.assertRaises(ValueError):
                change()
                self.freeze()

    def test_same_document_may_have_distinct_target_spans_only(self):
        text = "Månen lyser över en stol."
        self.cases = (SenseIdCase(text, "månen", ("moon",)),
                      SenseIdCase(text, "stol", ("chair",)))
        self.documents = ("new:one", "new:one")
        self.assertEqual(self.freeze()["counts"]["documents"], 1)
        self.cases = (self.cases[0], self.cases[1], self.cases[0])
        self.documents = ("new:one", "new:one", "new:one")
        with self.assertRaisesRegex(ValueError, "repeated occurrence"):
            self.freeze()

    def test_missing_exposure_axis(self):
        with self.assertRaisesRegex(ValueError, "missing prior exposure axis"):
            PriorExposure(set(), self.prior.document_sha256,
                          self.prior.surfaces, self.prior.sense_ids)

    def test_bad_digest_or_timestamp_prevents_prediction(self):
        frozen = self.freeze()
        for kwargs in ({"digest": "9"*64}, {"created": "not-a-date"}):
            with self.assertRaises(ValueError):
                self.run_frozen(frozen, lambda *_: self.fail("prediction before admission"), **kwargs)

    def test_wrong_receipt_binding_even_with_valid_arithmetic(self):
        frozen = self.freeze()
        receipt = self.run_frozen(frozen, lambda *_: SenseIdPrediction(None))
        # Change configuration in an otherwise arithmetically valid receipt.
        altered = deepcopy(receipt)
        altered["arms"]["producer"]["config_sha256"] = "9"*64
        with self.assertRaisesRegex(ValueError, "does not bind"):
            audit_frozen_authored(frozen, altered, trusted_freeze_sha256=freeze_sha256(frozen),
                                 trusted_receipt_sha256=receipt_sha256(altered))

    def test_detect_mismatched_gold_even_if_claimed_cohort_digest_unchanged(self):
        old = self.freeze()
        self.cases = (SenseIdCase(self.cases[0].text, "månen", ("other-moon", "moon")),
                      self.cases[1])
        new = self.freeze()
        receipt = self.run_frozen(new, lambda *_: SenseIdPrediction(None))
        # Forged claimed cohort hash: all row-based arithmetic remains valid.
        receipt["data"]["cohort_sha256"] = old["cohort_sha256"]
        with self.assertRaisesRegex(ValueError, "does not bind"):
            audit_frozen_authored(old, receipt, trusted_freeze_sha256=freeze_sha256(old),
                                 trusted_receipt_sha256=receipt_sha256(receipt))
