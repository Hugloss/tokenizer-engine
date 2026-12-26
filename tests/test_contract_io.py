"""Contract serialization conformance (A7): canonical JSON, round-trip
identity, validation with paths, unknown-field preservation, and a
pinned-version consumer adapter simulation. Authored fixtures only.
"""
import json
import unittest
from dataclasses import replace

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.contract import (
    RelationAssertion, SourceText, Span, Transformation,
)
from tokenizer_engine.contract_io import (
    ContractFormatError, ContractPayload, dumps, loads, payload_sha256,
)


def compound_payload(word="klavatrana"):
    tokenizer = CompoundTokenizer({
        "klava": 1000, "trana": 1000, "klavatrana": 1,
        "snö": 1000, "väg": 1000, "telefon": 1,
    })
    source, decision = tokenizer.decide_contract(word, language="sv")
    return ContractPayload(
        source=source, decisions=(decision,),
        producer_name="tokenizer_engine.compounds",
        producer_version="0.1.0.dev0",
        config_fingerprint=decision.provenance.config_fingerprint)


class RoundTripTests(unittest.TestCase):
    def test_one_shot_inputs_and_mutable_attributes_keep_their_evidence(self):
        original = compound_payload("xyz")
        decision, = original.decisions
        hypothesis = decision.safe
        attributes = [["unknown", True]]
        annotation = replace(hypothesis.annotations[0], attributes=attributes)
        hypothesis = replace(hypothesis, annotations=iter([annotation]))
        decision = replace(decision, safe=hypothesis, suggested=hypothesis,
                           alternatives=iter([hypothesis]), evidence=iter(decision.evidence))
        payload = replace(original, decisions=iter([decision]))
        attributes[0][0] = "invalid"
        self.assertEqual(loads(dumps(payload)), original)
        self.assertEqual(dumps(payload), dumps(original))

    def test_inflected_single_piece_preserves_edit_and_literal_whole(self):
        tokenizer = CompoundTokenizer({"bok": 100, "boken": 1},
                                      allow_head_inflection=True)
        source, decision = tokenizer.decide_contract("boken")
        payload = loads(dumps(ContractPayload(source, (decision,))))
        ranked = payload.decisions[0].alternatives
        self.assertEqual([(h.annotations[0].kind, h.annotations[0].label,
                           h.annotations[0].attribute("edit")) for h in ranked[:2]],
                         [("compound.piece", "bok", "head_inflection_en"),
                          ("compound.whole", "boken", None)])
        self.assertEqual(ranked[0].annotations[0].span.surface(source), "boken")

    def test_round_trip_identity_all_statuses(self):
        for word in ("klavatrana", "snösväg", "telefon", "xyz", ""):
            payload = compound_payload(word)
            text = dumps(payload)
            back = loads(text)
            self.assertEqual(back, payload, word)
            self.assertEqual(dumps(back), text, word)
            self.assertEqual(len(payload_sha256(text)), 64)

    def test_canonical_form_sorted_compact_unicode_literal(self):
        text = dumps(compound_payload("snösväg"))
        self.assertIn("snösväg", text)          # not \u-escaped
        self.assertNotIn(", ", text)            # no insignificant space
        self.assertTrue(text.startswith('{"contract_version"'))
        # Reordered input canonicalizes to the same bytes.
        shuffled = json.dumps(json.loads(text), ensure_ascii=True, indent=2)
        self.assertEqual(dumps(loads(shuffled)), text)

    def test_relations_and_transformations_round_trip(self):
        source = SourceText("CNC-fräsmaskin", language="sv")
        payload = ContractPayload(
            source=source,
            relations=(RelationAssertion(
                "cnc", "computer numerical control", "abbreviation",
                context_span=Span.of(source, 0, 3), context="parts", sense_id="cnc.1"),),
            transformations=(Transformation(
                Span.of(source, 4, 14), "fräsmaskin", "identity_check",
                reversible=True),))
        text = dumps(payload)
        self.assertEqual(loads(text), payload)
        self.assertEqual(dumps(loads(text)), text)

    def test_bytes_input_accepted(self):
        text = dumps(compound_payload())
        self.assertEqual(loads(text.encode("utf-8")), loads(text))
        with self.assertRaises(ContractFormatError):
            loads(b"\xff\xfe{}")


class PreservationTests(unittest.TestCase):
    def test_unknown_fields_preserved_at_every_level(self):
        envelope = json.loads(dumps(compound_payload()))
        envelope["future_envelope_field"] = {"nested": [1, 2]}
        envelope["decisions"][0]["future_decision_field"] = "x"
        envelope["decisions"][0]["safe"]["annotations"][0]["future"] = True
        text = json.dumps(envelope)
        back = loads(text)
        reemitted = json.loads(dumps(back))
        self.assertEqual(reemitted["future_envelope_field"], {"nested": [1, 2]})
        self.assertEqual(
            reemitted["decisions"][0]["future_decision_field"], "x")
        self.assertTrue(
            reemitted["decisions"][0]["safe"]["annotations"][0]["future"])
        self.assertEqual(dumps(loads(dumps(back))), dumps(back))

    def test_extension_keys_that_resemble_paths_remain_opaque(self):
        obj = json.loads(dumps(compound_payload()))
        obj["decisions[0]"] = {}
        obj["decisions"][0]["future"] = 1
        self.assertEqual(json.loads(dumps(loads(json.dumps(obj)))), obj)

    def test_unknown_kind_and_reason_preserved_flagged(self):
        envelope = json.loads(dumps(compound_payload()))
        envelope["decisions"][0]["reason"] = "future_reason"
        # This novel safe hypothesis no longer matches a ranked alternative.
        envelope["decisions"][0]["safe"]["rank"] = -1
        envelope["decisions"][0]["status"] = "abstained"
        envelope["decisions"][0]["safe"]["annotations"][0]["kind"] = "future.kind"
        back = loads(json.dumps(envelope))
        decision = back.decisions[0]
        self.assertFalse(decision.reason_is_registered)
        self.assertFalse(decision.safe.annotations[0].is_registered)
        self.assertIn("future_reason", dumps(back))


class RejectionTests(unittest.TestCase):
    def _mutated(self, mutate):
        envelope = json.loads(dumps(compound_payload()))
        mutate(envelope)
        return json.dumps(envelope)

    def test_major_version_rejected_and_pinnable(self):
        text = self._mutated(
            lambda e: e.update(contract_version="1.0.0"))
        with self.assertRaises(ContractFormatError) as ctx:
            loads(text)
        self.assertIn("contract_version", str(ctx.exception))
        # A consumer pinned to major 1 accepts it; pinned to 0 rejects.
        self.assertEqual(loads(text, accept_major=1).contract_version, "1.0.0")
        with self.assertRaises(ContractFormatError):
            loads(dumps(compound_payload()), accept_major=1)
        with self.assertRaises(ContractFormatError):
            loads(self._mutated(lambda e: e.update(contract_version="0.1")))
        for pin in (True, 1.0):
            with self.assertRaisesRegex(ContractFormatError, "accept_major"):
                loads(text, accept_major=pin)

    def test_writer_refuses_unreadable_metadata(self):
        source = SourceText("ok")
        for version in ("future", 123):
            with self.assertRaisesRegex(ContractFormatError, "contract_version"):
                dumps(ContractPayload(source, contract_version=version))
        for name in (True, "\ud800"):
            with self.assertRaisesRegex(ContractFormatError, "producer.name"):
                dumps(ContractPayload(source, producer_name=name))

    def test_ranked_references_preserve_attribute_types(self):
        obj = json.loads(dumps(compound_payload("xyz")))
        decision = obj["decisions"][0]
        for field in ("safe", "suggested"):
            attributes = decision[field]["annotations"][0]["attributes"]
            self.assertIs(attributes["unknown"], True)
            attributes["unknown"] = 1
            with self.assertRaisesRegex(ContractFormatError, field):
                loads(json.dumps(obj))
            attributes["unknown"] = True

    def test_surface_mismatch_names_path(self):
        def mutate(e):
            e["decisions"][0]["safe"]["annotations"][0]["span"]["surface"] = "zzz"
        with self.assertRaises(ContractFormatError) as ctx:
            loads(self._mutated(mutate))
        self.assertIn("decisions[0].safe.annotations[0].span.surface",
                      str(ctx.exception))

    def test_byte_offset_corruption_rejected(self):
        def mutate(e):
            e["decisions"][0]["suggested"]["annotations"][0]["span"]["byte_end"] += 1
        with self.assertRaises(ContractFormatError):
            loads(self._mutated(mutate))

    def test_partition_gap_rejected(self):
        def mutate(e):
            anns = e["decisions"][0]["suggested"]["annotations"]
            anns[0]["span"]["end"] -= 1
            anns[0]["span"]["byte_end"] -= 1
            anns[0]["span"]["surface"] = anns[0]["span"]["surface"][:-1]
        with self.assertRaises(ContractFormatError):
            loads(self._mutated(mutate))

    def test_envelope_and_source_digest_required(self):
        for field in ("producer", "decisions", "relations", "transformations"):
            with self.assertRaisesRegex(ContractFormatError, field):
                loads(self._mutated(lambda e: e.pop(field)))
        for digest in (False, None, "", 0, []):
            with self.assertRaisesRegex(ContractFormatError, "source.sha256"):
                loads(self._mutated(lambda e: e["source"].update(sha256=digest)))

    def test_noncanonical_values_rejected_with_paths(self):
        for value in (float("nan"), float("inf"), "\ud800"):
            with self.assertRaisesRegex(ContractFormatError, "future"):
                loads(self._mutated(lambda e: e.update(future=value)))
        with self.assertRaisesRegex(ContractFormatError, "duplicate"):
            loads('{"source":1,"source":2}')
        with self.assertRaisesRegex(ContractFormatError, "score.value"):
            loads(self._mutated(lambda e: e["decisions"][0]["safe"]["score"].update(value=10**400)))

    def test_source_hash_mismatch_rejected(self):
        with self.assertRaises(ContractFormatError):
            loads(self._mutated(
                lambda e: e["source"].update(sha256="0" * 64)))

    def test_missing_and_mistyped_fields_rejected(self):
        with self.assertRaises(ContractFormatError):
            loads(self._mutated(lambda e: e.pop("source")))
        with self.assertRaises(ContractFormatError):
            loads(self._mutated(
                lambda e: e["decisions"][0].update(status="bogus")))
        # bool is not an integer offset
        with self.assertRaises(ContractFormatError):
            loads(self._mutated(
                lambda e: e["decisions"][0]["span"].update(start=True)))
        with self.assertRaises(ContractFormatError):
            loads("{not json")
        with self.assertRaises(ContractFormatError):
            loads("[1,2]")

    def test_probability_without_calibration_rejected(self):
        def mutate(e):
            score = e["decisions"][0]["suggested"]["score"]
            score["kind"] = "probability"
            score.pop("calibration_ref", None)
        with self.assertRaises(ContractFormatError):
            loads(self._mutated(mutate))


class ConsumerAdapterTests(unittest.TestCase):
    """Simulates a downstream consumer pinned to contract major 0."""

    def consume(self, text):
        payload = loads(text, accept_major=0)
        features = []
        for decision in payload.decisions:
            # Consumer uses safe output only; abstention is explicit.
            features.append({
                "status": decision.status,
                "labels": [a.label for a in decision.safe.annotations],
                "surfaces": [a.span.surface(payload.source)
                             for a in decision.safe.annotations],
            })
        return features

    def test_consumer_reads_safe_output(self):
        self.assertEqual(
            self.consume(dumps(compound_payload("klavatrana"))),
            [{"status": "abstained", "labels": ["klavatrana"],
              "surfaces": ["klavatrana"]}])
        self.assertEqual(
            self.consume(dumps(compound_payload("snösväg"))),
            [{"status": "accepted", "labels": ["snö", "väg"],
              "surfaces": ["snös", "väg"]}])

    def test_consumer_rejects_unpinned_major_loudly(self):
        envelope = json.loads(dumps(compound_payload()))
        envelope["contract_version"] = "2.0.0"
        with self.assertRaises(ContractFormatError):
            self.consume(json.dumps(envelope))


if __name__ == "__main__":
    unittest.main()
