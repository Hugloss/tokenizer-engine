"""Admission controls for the EvalShot producer (issue #112).

Synthetic manifests only, via the documented test-seam ``pin``.
No EvalShot source, gold or rationale is embedded; the pinned
production manifests are verified by SHA-256 at run time, never
copied into this repository. Fake transports only -- no model.
"""
from contextlib import redirect_stderr, redirect_stdout
import io
import hashlib
import http.server
import json
import tempfile
import threading
import unittest
from unittest.mock import patch
from pathlib import Path

from tokenizer_engine.evalshot_producer import (
    SuitePin, build_prompt, main, parse_choice, produce_predictions,
    validate_endpoint, validate_inputs)


def make_manifest(cases=("t1", "t2")):
    rows = []
    for case_id in cases:
        for arm in ("original", "swapped"):
            rows.append({
                "id": case_id, "arm": arm, "text": f"text {case_id}",
                "focus": "fokus", "occurrence": 0,
                "options": [{"id": "a", "meaning": "first meaning"},
                            {"id": "b", "meaning": "second meaning"}],
            })
    raw = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    return raw.encode("utf-8")


def make_pin(raw, cases=("t1", "t2")):
    return SuitePin("synthetic", hashlib.sha256(raw).hexdigest(),
                    frozenset(cases), 2 * len(cases))


class ValidateInputsTests(unittest.TestCase):
    def test_valid_manifest_passes(self):
        raw = make_manifest()
        rows = validate_inputs(raw, pin=make_pin(raw))
        self.assertEqual(len(rows), 4)

    def test_hash_drift_rejected(self):
        raw = make_manifest()
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            validate_inputs(raw, pin=SuitePin("synthetic", "0" * 64,
                                              frozenset({"t1", "t2"}), 4))

    def test_gold_or_extra_field_rejected(self):
        raw = make_manifest()
        rows = [json.loads(line) for line in raw.decode().splitlines()]
        rows[0]["gold_choice"] = "a"
        altered = "".join(json.dumps(r) + "\n" for r in rows).encode()
        with self.assertRaisesRegex(ValueError, "only id/arm"):
            validate_inputs(altered, pin=make_pin(altered))

    def test_duplicate_pair_rejected(self):
        raw = make_manifest()
        rows = [json.loads(line) for line in raw.decode().splitlines()]
        rows[1] = dict(rows[0])
        altered = "".join(json.dumps(r) + "\n" for r in rows).encode()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_inputs(altered, pin=make_pin(altered))

    def test_unknown_suite_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown EvalShot suite"):
            validate_inputs(b"x", "nope")


class EndpointTests(unittest.TestCase):
    def test_loopback_accepted(self):
        for url in ("http://127.0.0.1:8000/v1/chat/completions",
                    "http://localhost/v1/chat/completions",
                    "http://[::1]:9000/v1/chat/completions"):
            self.assertEqual(validate_endpoint(url), url)

    def test_remote_https_and_credentials_rejected(self):
        for url in ("https://127.0.0.1/v1/chat/completions",
                    "http://example.com/v1/chat/completions",
                    "http://user@127.0.0.1/v1/chat/completions",
                    "http://127.0.0.1/v1/chat/completions?x=1",
                    "http://127.0.0.1/v1/completions"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_endpoint(url)


class PromptAndChoiceTests(unittest.TestCase):
    def test_prompt_uses_only_model_facing_fields(self):
        prompt = build_prompt({
            "id": "t1", "arm": "original", "text": "T", "focus": "F",
            "occurrence": 2, "options": [{"id": "a", "meaning": "m1"},
                                         {"id": "b", "meaning": "m2"}]})
        self.assertIn("T", prompt)
        self.assertIn("m1", prompt)
        self.assertNotIn("gold", prompt.lower())

    def test_parse_choice_strict(self):
        self.assertEqual(parse_choice("a"), "a")
        self.assertIsNone(parse_choice(" abstain "))
        for bad in ("A", "maybe", "a\nb", "", 1, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_choice(bad)


class ProduceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "predictions.jsonl"
        self.raw = make_manifest()
        self.pin = make_pin(self.raw)
        self.calls = []

    def tearDown(self):
        self.tmp.cleanup()

    def transport(self, answers=("a", "b", "abstain", "a")):
        def send(request):
            self.calls.append(request)
            return answers[len(self.calls) - 1]
        return send

    def run_produce(self, **overrides):
        kwargs = dict(endpoint="http://127.0.0.1:8000/v1/chat/completions",
                      model="test-model", output_path=self.out,
                      transport=self.transport(), pin=self.pin)
        kwargs.update(overrides)
        return produce_predictions(self.raw, "synthetic", **kwargs)

    def test_happy_path_writes_create_once_predictions(self):
        receipt = self.run_produce()
        self.assertEqual(receipt["requests"], 4)
        self.assertTrue(all(c["max_tokens"] == 16 and "reasoning_effort" not in c
                            for c in self.calls))
        self.assertFalse(receipt["model_attested"])
        lines = self.out.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 4)
        first = json.loads(lines[0])
        self.assertEqual(set(first), {"id", "arm", "choice_id"})
        self.assertEqual(json.loads(lines[2])["choice_id"], None)
        self.assertEqual(len(self.calls), 4)

    def test_second_run_refused_create_once(self):
        self.run_produce()
        with self.assertRaisesRegex(ValueError, "refuse to overwrite"):
            self.run_produce(transport=self.transport())

    def test_max_tokens_bound_recorded_and_sent(self):
        receipt = self.run_produce(max_tokens=8)
        self.assertEqual(receipt["max_tokens"], 8)
        self.assertTrue(all(call["max_tokens"] == 8 for call in self.calls))
        with self.assertRaisesRegex(ValueError, "max_tokens"):
            self.run_produce(max_tokens=0, transport=self.transport())

    def test_effort_round_trip_and_token_headroom(self):
        for level in ("low", "medium", "high", None):
            with self.subTest(level=level):
                self.calls.clear()
                dest = Path(self.tmp.name) / str(level)
                sidecar = dest.with_suffix(".json")
                receipt = self.run_produce(
                    output_path=dest, receipt_path=sidecar, max_tokens=512,
                    reasoning_effort=level)
                self.assertEqual(len(self.calls), 4)
                for request in self.calls:
                    self.assertEqual(request["max_tokens"], 512)
                    self.assertEqual("reasoning_effort" in request, level is not None)
                    self.assertEqual(request.get("reasoning_effort"), level)
                self.assertEqual(receipt["reasoning_effort"], level)
                self.assertEqual(json.loads(sidecar.read_bytes())["reasoning_effort"], level)

    def test_unserializable_request_budget_precedes_transport(self):
        import sys
        limit = sys.get_int_max_str_digits()
        if limit:
            with self.assertRaisesRegex(ValueError, "receipt metadata"):
                self.run_produce(max_requests=10 ** limit, receipt_path=self.out.with_suffix(".json"))
            self.assertEqual(self.calls, [])

    def test_unencodable_receipt_fails_before_transport(self):
        sidecar = self.out.with_suffix(".json")
        for options in (dict(output_path=self.out.with_name("pred-\udcff"), receipt_path=sidecar),
                        dict(receipt_path=self.out.with_name("receipt-\udcff"))):
            with self.assertRaisesRegex(ValueError, "receipt metadata"):
                self.run_produce(**options)
        self.assertEqual(self.calls, [])
        self.assertEqual(list(self.out.parent.iterdir()), [])

    def test_invalid_budget_or_effort_precedes_transport(self):
        for options in ({"max_tokens": 513}, {"max_tokens": True},
                        {"reasoning_effort": "extreme"}, {"reasoning_effort": []},
                        {"reasoning_effort": "low", "disable_thinking": True}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.run_produce(**options)
        self.assertEqual(self.calls, [])
        self.assertFalse(self.out.exists())

    def test_local_ling001_requires_explicit_budget_revision_and_private_record(self):
        sidecar = self.out.with_suffix(".json")
        options = dict(endpoint="http://127.0.0.1/v1/chat/completions",
                       model="fixture", output_path=self.out, transport=self.transport(),
                       model_revision="private-rev", receipt_path=sidecar, max_requests=4)
        pin = SuitePin("ling001", self.pin.sha256, self.pin.case_ids, self.pin.rows)
        with patch("tokenizer_engine.evalshot_producer.SUITE_PINS", {"ling001": pin}):
            for change in (dict(model_revision=None), dict(model_revision=" "),
                           dict(max_requests=None), dict(max_requests=3), dict(receipt_path=None)):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    produce_predictions(self.raw, "ling001", **(options | change))
                self.assertEqual(self.calls, [])
                self.assertFalse(sidecar.exists())
                self.assertFalse(self.out.exists())
            produce_predictions(self.raw, "ling001", **options)
        record = json.loads(sidecar.read_text())
        self.assertEqual(record["max_requests"], 4)
        self.assertEqual(record["model_revision_requested"], "private-rev")
        self.assertIsNone(record["model_revision_attested"])
        self.assertFalse(record["model_attested"])
        self.assertNotIn("private-rev", self.out.read_text())
        self.assertNotIn("private-rev", json.dumps(self.calls))

    def test_cli_effort_and_private_metadata(self):
        inp = self.out.with_suffix(".inputs")
        inp.write_bytes(self.raw)
        args = ["--suite", "ling001", "--model", "private-fixture",
                "--inputs", str(inp), "--output", str(self.out),
                "--endpoint", "http://127.0.0.1/v1/chat/completions",
                "--model-revision", "private-rev", "--max-requests", "48",
                "--receipt", str(self.out.with_suffix(".json")),
                "--reasoning-effort", "low", "--max-tokens", "512"]
        stream = io.StringIO()
        with patch("tokenizer_engine.evalshot_producer.produce_predictions") as produce:
            produce.return_value = dict(suite="ling001", requests=48, prompt_version="fixture",
                                        model_attested=False, hosted=False,
                                        model_requested="private-fixture", output_path=str(self.out))
            with redirect_stdout(stream):
                self.assertEqual(main(args), 0)
            self.assertEqual(produce.call_args.kwargs["reasoning_effort"], "low")
            self.assertEqual(produce.call_args.kwargs["max_tokens"], 512)
            self.assertEqual(produce.call_args.kwargs["model_revision"], "private-rev")
            self.assertNotIn("private-rev", stream.getvalue())
            self.assertNotIn("private-fixture", stream.getvalue())
            self.assertNotIn(str(self.out), stream.getvalue())
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(args + ["--disable-thinking"])
            produce.assert_called_once()

    def test_disable_thinking_and_receipt_sidecar(self):
        receipt_file = Path(self.tmp.name) / "receipt.json"
        receipt = self.run_produce(disable_thinking=True,
                                   receipt_path=receipt_file)
        self.assertTrue(receipt["disable_thinking"])
        self.assertEqual(receipt["receipt_path"], str(receipt_file))
        self.assertTrue(all(
            call.get("chat_template_kwargs") == {"enable_thinking": False}
            for call in self.calls))
        self.assertEqual(json.loads(receipt_file.read_text())["requests"], 4)
        # Existing receipt sidecar is refused before any request.
        self.calls.clear()
        with self.assertRaisesRegex(ValueError, "refuse to overwrite"):
            self.run_produce(output_path=Path(self.tmp.name) / "other.jsonl",
                             receipt_path=receipt_file,
                             transport=self.transport())
        self.assertEqual(self.calls, [])

    def test_rejections_happen_before_any_request(self):
        for overrides in (
                {"endpoint": "http://example.com/v1/chat/completions"},
                {"max_requests": 2},
                {"timeout": 0},
                {"model": ""},
        ):
            with self.subTest(overrides=overrides):
                self.calls.clear()
                with self.assertRaises(ValueError):
                    self.run_produce(**overrides)
                self.assertEqual(self.calls, [])

    def test_bad_hash_happens_before_any_request(self):
        self.calls.clear()
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            produce_predictions(self.raw, "synthetic",
                                endpoint="http://127.0.0.1/v1/chat/completions",
                                model="m", output_path=self.out,
                                transport=self.transport(),
                                pin=SuitePin("synthetic", "0" * 64,
                                             frozenset({"t1", "t2"}), 4))
        self.assertEqual(self.calls, [])

    def test_admission_precedes_transport(self):
        with patch("tokenizer_engine.evalshot_producer._default_transport") as network:
            with self.assertRaisesRegex(ValueError, "custom pins"):
                self.run_produce(transport=None)
            network.assert_not_called()
        with self.assertRaisesRegex(ValueError, "must differ"):
            self.run_produce(receipt_path=self.out)
        with self.assertRaises(FileNotFoundError):
            self.run_produce(receipt_path=self.out.parent / "absent" / "receipt")
        self.assertEqual(self.calls, [])

    def test_publication_failure_does_not_leave_unpaired_predictions(self):
        sidecar = self.out.parent / "receipt"
        def race(request):
            sidecar.write_text("other")
            return "a"
        with self.assertRaisesRegex(ValueError, "publish"):
            self.run_produce(transport=race, receipt_path=sidecar)
        self.assertFalse(self.out.exists())
        self.assertEqual(sidecar.read_text(), "other")

    def test_incomplete_answer_writes_nothing(self):
        def bad_transport(request):
            self.calls.append(request)
            return "perhaps"
        with self.assertRaises(ValueError):
            self.run_produce(transport=bad_transport)
        self.assertFalse(self.out.exists())


class HostedModeTests(unittest.TestCase):
    HOSTED = "https://hosted.example.invalid/v1/chat/completions"
    BASE = "https://hosted.example.invalid"

    def test_hosted_requires_flag_key_and_base(self):
        with self.assertRaises(ValueError):
            validate_endpoint(self.HOSTED, hosted=True)  # no key/base
        with self.assertRaises(ValueError):
            validate_endpoint(self.HOSTED, api_key="k")  # no flag
        with self.assertRaises(ValueError):
            validate_endpoint("https://other.example.invalid/v1/chat/completions",
                              hosted=True, api_key="k", hosted_base=self.BASE)
        with self.assertRaises(ValueError):
            validate_endpoint("http://127.0.0.1:8000/v1/chat/completions",
                              hosted=True, api_key="k", hosted_base=self.BASE)
        with self.assertRaises(ValueError):
            validate_endpoint(self.HOSTED, hosted=True, api_key="k",
                              hosted_base="https://hosted.example.invalid:8443")
        with self.assertRaises(ValueError):
            validate_endpoint(self.HOSTED, hosted_base=self.BASE)  # no flag
        self.assertEqual(
            validate_endpoint(self.HOSTED, hosted=True, api_key="k",
                              hosted_base=self.BASE),
            self.HOSTED)

    def test_hosted_run_reads_key_file_and_marks_receipt(self):
        raw = make_manifest()
        with tempfile.TemporaryDirectory() as tmp:
            key_file = Path(tmp) / "key"
            key_file.write_text("test-key\n", encoding="utf-8")
            out = Path(tmp) / "predictions.jsonl"
            calls = []

            def send(request):
                calls.append(request)
                return "a"

            receipt = produce_predictions(
                raw, "synthetic", endpoint=self.HOSTED, model="test-model",
                output_path=out, transport=send, hosted=True,
                api_key_file=key_file, hosted_base=self.BASE,
                pin=make_pin(raw))
            self.assertTrue(receipt["hosted"])
            self.assertEqual(receipt["endpoint_host"],
                             "hosted.example.invalid")
            self.assertNotIn("test-key", json.dumps(receipt))
            self.assertEqual(len(calls), 4)
            # Key file without hosted mode is refused before any request.
            with self.assertRaisesRegex(ValueError, "requires hosted"):
                produce_predictions(
                    raw, "synthetic",
                    endpoint="http://127.0.0.1:8000/v1/chat/completions",
                    model="m", output_path=Path(tmp) / "other.jsonl",
                    transport=send, api_key_file=key_file, pin=make_pin(raw))


class LoopbackTransportTests(unittest.TestCase):
    """Default urllib transport against a fake local HTTP server."""

    def test_truncated_choice_is_not_a_completed_answer(self):
        from tokenizer_engine.evalshot_producer import _default_transport
        with patch("urllib.request.build_opener") as factory:
            response = factory.return_value.open.return_value.__enter__.return_value
            response.read.return_value = b'{"choices":[{"finish_reason":"length","message":{"content":"a"}}]}'
            send = _default_transport("http://127.0.0.1/v1/chat/completions", 1.0)
            with self.assertRaisesRegex(ValueError, "incomplete"):
                send({})
            factory.return_value.open.assert_called_once()
            response.read.return_value = b'{"choices":[{"message":{"content":"a"}}]}'
            with self.assertRaisesRegex(ValueError, "incomplete"):
                send({})

    def test_default_transport_round_trip(self):
        requests = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers["Content-Length"])
                requests.append(json.loads(self.rfile.read(length)))
                body = json.dumps({"choices": [{"finish_reason": "stop", "message": {
                    "content": "b"}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            raw = make_manifest()
            with tempfile.TemporaryDirectory() as tmp, patch(
                    "tokenizer_engine.evalshot_producer.SUITE_PINS", {"synthetic": make_pin(raw)}):
                out = Path(tmp) / "predictions.jsonl"
                receipt = produce_predictions(
                    raw, "synthetic",
                    endpoint=f"http://127.0.0.1:{server.server_port}"
                             "/v1/chat/completions",
                    model="fake-local", output_path=out)
                self.assertEqual(receipt["requests"], 4)
                self.assertEqual(len(requests), 4)
                self.assertEqual(requests[0]["model"], "fake-local")
                self.assertEqual(requests[0]["temperature"], 0)
                self.assertTrue(all(
                    json.loads(line)["choice_id"] == "b"
                    for line in out.read_text(encoding="utf-8").splitlines()))
        finally:
            server.shutdown()
            server.server_close()

    def test_cli_rejects_unknown_suite_and_missing_model(self):
        # Admission-before-HTTP is covered by ProduceTests; here the
        # CLI surface itself must refuse unpinned suites / bad args
        # without writing anything.
        with tempfile.TemporaryDirectory() as tmp:
            inputs = Path(tmp) / "inputs.jsonl"
            inputs.write_bytes(make_manifest())
            out = Path(tmp) / "predictions.jsonl"
            with self.assertRaises(SystemExit):
                main(["--suite", "synthetic", "--inputs", str(inputs),
                      "--endpoint", "http://127.0.0.1/v1/chat/completions",
                      "--model", "m", "--output", str(out)])
            with self.assertRaises(SystemExit):
                main(["--suite", "ling001", "--inputs", str(inputs),
                      "--endpoint", "http://127.0.0.1/v1/chat/completions",
                      "--output", str(out)])
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
