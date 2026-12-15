"""SEM003 — public-only local vLLM paired runner, entirely fake HTTP.

These tests do NOT call real inference or claim Swedish semantic quality.
Every authorized case is one of two exact original SEM001 public variants.
"""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from benchmarks.context_challenges.run_local_chat_choice import (
    NoRedirect, local_chat_endpoint,
)
from benchmarks.semantic_counterbalance import benchmark as semantic
from benchmarks.semantic_counterbalance import run_local_vllm as adapter


PUBLIC_ENDPOINT = "http://127.0.0.1:8000/v1/chat/completions"


class _FakeResponse:
    def __init__(self, content: bytes):
        self.content = content

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self, size: int):
        return self.content[:size]


class _FakeServer:
    """Strictly in-memory fake HTTP server, never a trained LLM."""

    def __init__(self, mode="oracle", *, fail_at=None, malformed=None):
        self.mode = mode
        self.fail_at = fail_at
        self.malformed = malformed
        self.calls = []
        self.rows = semantic.load_public_cases()
        self.gold = {c["id"]:c["gold_choice"] for c in self.rows}
        self.original = {c["id"]:c for c in semantic.model_inputs(
            self.rows,order="original")}
        self.swapped = {c["id"]:c for c in semantic.model_inputs(
            self.rows,order="swapped")}

    def open(self, request, timeout):
        self.calls.append((request, timeout))
        payload=json.loads(request.data.decode("utf-8"))
        case=json.loads(payload["messages"][1]["content"])
        self.assert_public(case)
        original = case == self.original[case["id"]]
        swapped = case == self.swapped[case["id"]]
        if original == swapped:
            raise AssertionError("case was neither exact original nor swapped")
        if self.fail_at is not None and len(self.calls) == self.fail_at:
            raise TimeoutError("no response from local test server")
        if self.mode == "oracle":
            gold=self.gold[case["id"]]
            selected=gold if original else semantic.swap_choice(gold)
        elif self.mode == "always_a":
            selected="a"
        elif self.mode == "abstain":
            selected=None
        else:
            raise AssertionError("unrecognized fake response policy")
        if self.malformed is not None:
            if self.malformed == "invalid_choice":
                selected="c"
            if self.malformed == "bad_utf8":
                return _FakeResponse(b"\xff")
            if self.malformed == "too_big":
                return _FakeResponse(b"x" * 32770)
        content=json.dumps({"choice_id":selected},separators=(",",":"))
        result={
            "choices":[{
                "finish_reason":"length" if self.malformed == "length" else "stop",
                "message":{"content":content},
            }]
        }
        if self.malformed == "multiple":
            result["choices"].append(result["choices"][0])
        if self.malformed == "bad_json":
            return _FakeResponse(b"not-json")
        return _FakeResponse(json.dumps(result).encode("utf-8"))

    def assert_public(self,case):
        self_rows={row["id"]:row for row in self.rows}
        if type(case) is not dict or set(case)!=semantic.MODEL_INPUT_FIELDS:
            raise AssertionError("public-only HTTP source schema violated")
        if case["id"] not in self_rows:
            raise AssertionError("unknown public input ID")
        for forbidden in (
            "gold_choice","rationale","phenomenon","group",
            "source_path","private_source_id",
        ):
            if forbidden in case:
                raise AssertionError("private or gold model input field")


class LocalSemanticRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=semantic.load_public_cases()

    def _execute(self,mode="oracle",*,disable_thinking=False,opener=None):
        fake=opener or _FakeServer(mode)
        result=adapter.predict_paired_public(
            self.cases,model="local-model-author-fixture",
            endpoint=PUBLIC_ENDPOINT,timeout=8,max_tokens=96,
            disable_thinking=disable_thinking,opener=fake,
        )
        return result,fake

    def test_exact_72_fake_http_oracle_pair_and_alternating_order(self):
        report,fake=self._execute()
        self.assertEqual(len(fake.calls),72)
        self.assertEqual(report["requests_completed"],72)
        self.assertEqual(report["score"]["paired"]["both_correct"],36)
        self.assertEqual(report["score"]["paired"]["same_semantic_meaning"],36)
        self.assertEqual(report["score"]["paired"]["answerable_both_correct"],30)
        self.assertEqual(report["score"]["paired"]["underspecified_both_abstained"],6)
        self.assertEqual(report["score"]["original_accuracy"],1.)
        self.assertEqual(report["score"]["swapped_semantic_accuracy"],1.)
        self.assertEqual(report["source_sha256"],semantic.PUBLIC_CASES_SHA256)
        self.assertEqual(report["model_identifier_sha256"],sha256(
            b"local-model-author-fixture").hexdigest())
        first_four=[
            json.loads(json.loads(request.data)["messages"][1]["content"])
            for request,_ in fake.calls[:4]
        ]
        self.assertEqual(
            [x["id"] for x in first_four],
            [self.cases[0]["id"],self.cases[0]["id"],
             self.cases[1]["id"],self.cases[1]["id"]],
        )
        a=semantic.model_inputs(self.cases,order="original")
        b=semantic.model_inputs(self.cases,order="swapped")
        self.assertEqual(first_four,[a[0],b[0],b[1],a[1]])
        self.assertEqual(len(report["original_predictions"]),36)
        self.assertEqual(len(report["swapped_predictions"]),36)
        self.assertEqual(report["score"],semantic.score_paired(
            self.cases,
            {p["id"]:p["predicted_choice"] for p in report["original_predictions"]},
            {p["id"]:p["predicted_choice"] for p in report["swapped_predictions"]},
        ))

    def test_mandatory_position_and_abstention_negative_controls(self):
        fixed,server=self._execute("always_a")
        self.assertEqual(len(server.calls),72)
        self.assertEqual(fixed["score"]["original_accuracy"],15/36)
        self.assertEqual(fixed["score"]["swapped_semantic_accuracy"],15/36)
        self.assertEqual(fixed["score"]["paired"]["both_correct"],0)
        self.assertEqual(fixed["score"]["paired"]["semantic_consistency"],0)
        blank,server=self._execute("abstain")
        self.assertEqual(blank["score"]["paired"]["both_correct"],6)
        self.assertEqual(blank["score"]["paired"]["same_semantic_meaning"],36)
        self.assertEqual(blank["score"]["paired"]["answerable_both_coverage"],0)
        self.assertEqual(blank["score"]["paired"]["underspecified_both_abstained"],6)

    def test_request_fields_are_only_exact_original_public_prompt(self):
        report,fake=self._execute("oracle",disable_thinking=True)
        for req,timeout in fake.calls:
            self.assertEqual(req.full_url,PUBLIC_ENDPOINT)
            self.assertEqual(req.get_method(),"POST")
            self.assertEqual(timeout,8)
            prompt=json.loads(req.data.decode("utf-8"))
            self.assertEqual(prompt["model"],"local-model-author-fixture")
            self.assertEqual(prompt["temperature"],0)
            self.assertEqual(prompt["max_tokens"],96)
            self.assertEqual(prompt["chat_template_kwargs"],{
                "enable_thinking":False})
            self.assertEqual([x["role"] for x in prompt["messages"]],
                             ["system","user"])
            self.assertNotIn("gold_choice",req.data.decode("utf-8"))
            self.assertNotIn("rationale",req.data.decode("utf-8"))
            self.assertNotIn("private_source_id",req.data.decode("utf-8"))
        self.assertTrue(report["inference_options"]["disable_thinking"])

    def test_direct_http_entrypoint_rejects_private_or_modified_sources(self):
        fake=_FakeServer()
        case=dict(semantic.model_inputs(self.cases,order="original")[0])
        corrupt=[
            dict(case,text="PRIVAT HEMLIG: "+case["text"]),
            dict(case,candidate_a="private meaning"),
            dict(case,gold_choice="a"),
            dict(case,occurrence=999),
            dict(case,id="unlisted-id"),
            dict(case,private_source_id="secret"),
        ]
        for item in corrupt:
            with self.subTest(case=repr(item)[:70]),self.assertRaises(ValueError):
                adapter.choose_public_semantic_case(
                    fake,PUBLIC_ENDPOINT,"local-model-author-fixture",item,
                    order="original",timeout=8,max_tokens=96,
                    disable_thinking=False,api_key=None,
                )
        with self.assertRaises(ValueError):
            adapter.choose_public_semantic_case(
                fake,PUBLIC_ENDPOINT,"local-model-author-fixture",case,
                order="swapped",timeout=8,max_tokens=96,
                disable_thinking=False,api_key=None)
        self.assertEqual(fake.calls,[])

    def test_full_batch_rejects_any_nonpublic_tuple_before_network(self):
        fake=_FakeServer()
        cases=list(self.cases)
        cases[0]=dict(cases[0],text="HEMLIG PRIVAT TEXTRAD")
        for bad in (tuple(cases),tuple(self.cases[:-1]),
                    tuple(reversed(self.cases)),(object(),)):
            with self.subTest(cases=len(bad)),self.assertRaises(ValueError):
                adapter.predict_paired_public(
                    bad,model="local-model",endpoint=PUBLIC_ENDPOINT,
                    opener=fake)
        self.assertEqual(fake.calls,[])

    def test_remote_url_and_redirect_both_rejected_before_http(self):
        fake=_FakeServer()
        public=dict(semantic.model_inputs(self.cases,order="original")[0])
        for url in (
            "https://example.com/v1/chat/completions",
            "http://10.1.1.2:8000/v1/chat/completions",
            "http://127.0.0.1:8000/v1/other",
            "http://127.0.0.1:8000/v1/chat/completions?private=1",
        ):
            with self.subTest(url=url),self.assertRaises(ValueError):
                adapter.choose_public_semantic_case(
                    fake,url,"local-model",public,order="original",
                    timeout=8,max_tokens=96,
                    disable_thinking=False,api_key=None)
        self.assertEqual(fake.calls,[])
        self.assertIsNone(NoRedirect().redirect_request(
            None,None,302,"redirect",{},"http://example.com"))
        self.assertEqual(local_chat_endpoint("http://127.0.0.1:8000"),
                         PUBLIC_ENDPOINT)

    def test_untrusted_timeout_tokens_and_thinking_flags_rejected(self):
        public=dict(semantic.model_inputs(self.cases,order="original")[0])
        fake=_FakeServer()
        cases=(
            {"timeout":0},
            {"timeout":float("nan")},
            {"timeout":301},
            {"timeout":True},
            {"max_tokens":0},
            {"max_tokens":513},
            {"max_tokens":True},
            {"disable_thinking":1},
            {"model":"bad model"},
            {"model":"bad\nmodel"},
        )
        for options in cases:
            kwargs={
                "timeout":8,"max_tokens":96,"disable_thinking":False,
                "model":"local-model",
            }
            kwargs.update(options)
            with self.subTest(kwargs=str(options)),self.assertRaises(ValueError):
                adapter.choose_public_semantic_case(
                    fake,PUBLIC_ENDPOINT,kwargs["model"],public,
                    order="original",
                    timeout=kwargs["timeout"],max_tokens=kwargs["max_tokens"],
                    disable_thinking=kwargs["disable_thinking"],api_key=None)
        self.assertEqual(fake.calls,[])

    def test_nonstopping_and_corrupt_model_replies_never_become_predictions(self):
        for kind in ("length","invalid_choice","multiple",
                     "bad_json","bad_utf8","too_big"):
            fake=_FakeServer("oracle",malformed=kind)
            with self.subTest(kind=kind),self.assertRaises(ValueError):
                adapter.predict_paired_public(
                    self.cases,model="local-model",endpoint=PUBLIC_ENDPOINT,
                    opener=fake)
            self.assertEqual(len(fake.calls),1)

    def test_midbatch_timeout_creates_no_partial_local_receipt(self):
        with tempfile.TemporaryDirectory() as work:
            target=Path(work)/"never-partial.json"
            fake=_FakeServer("oracle",fail_at=6)
            with patch.object(adapter.request,"build_opener",return_value=fake):
                out,err=io.StringIO(),io.StringIO()
                with redirect_stdout(out),redirect_stderr(err):
                    status=adapter.run([
                        "--model","local-model",
                        "--output",str(target),
                        "--timeout","8",
                    ])
            self.assertEqual(status,2)
            self.assertEqual(out.getvalue(),"")
            self.assertEqual(err.getvalue(),
                             "SEM003 local public benchmark rejected input\n")
            self.assertFalse(target.exists())
            self.assertEqual(len(fake.calls),6)
            self.assertFalse(any(Path(work).iterdir()))

    def test_one_atomic_receipt_is_private_and_never_overwritten(self):
        receipt,fake=self._execute()
        with tempfile.TemporaryDirectory() as work:
            output=Path(work)/"paired-meaning.json"
            adapter.save_complete_receipt(output,receipt)
            original=output.read_bytes()
            self.assertEqual(stat.S_IMODE(output.stat().st_mode),0o600)
            self.assertNotIn(b"local-model-author-fixture",original)
            self.assertNotIn(b"127.0.0.1",original)
            self.assertNotIn(b"Authorization",original)
            self.assertNotIn(self.cases[0]["text"].encode("utf-8"),original)
            parsed=json.loads(original)
            self.assertEqual(parsed["score"],receipt["score"])
            self.assertEqual(parsed["requests_completed"],72)
            self.assertEqual(len(parsed["swapped_predictions"]),36)
            with self.assertRaises(ValueError):
                adapter.save_complete_receipt(output,receipt)
            self.assertEqual(output.read_bytes(),original)

    def test_atomic_save_rejects_forged_gold_private_text_or_score(self):
        receipt,_=self._execute()
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"forged.json"
            for change in (
                lambda p:p.update(raw_private_text="HEMLIG"),
                lambda p:p.update(requests_completed=71),
                lambda p:p["score"]["paired"].update(both_correct=35),
                lambda p:p["original_predictions"][0].update(
                    predicted_choice="bad"),
                lambda p:p["original_predictions"][0].update(id="unknown"),
                lambda p:p.update(source_sha256="bad"),
                lambda p:p["inference_options"].update(max_tokens=999),
            ):
                candidate=json.loads(json.dumps(receipt))
                change(candidate)
                with self.subTest(change=str(change)),self.assertRaises(ValueError):
                    adapter.save_complete_receipt(path,candidate)
                self.assertFalse(path.exists())

    def test_cli_no_http_for_existing_output_and_invalid_args_are_redacted(self):
        with tempfile.TemporaryDirectory() as work:
            output=Path(work)/"already.json"
            output.write_text("unchanged",encoding="utf-8")
            fake=_FakeServer()
            with patch.object(adapter.request,"build_opener",return_value=fake):
                out,err=io.StringIO(),io.StringIO()
                with redirect_stdout(out),redirect_stderr(err):
                    status=adapter.run(["--model","secret-model",
                                        "--output",str(output)])
            self.assertEqual(status,2)
            self.assertEqual(fake.calls,[])
            self.assertEqual(output.read_text(),"unchanged")
            self.assertEqual(err.getvalue(),
                             "SEM003 local public benchmark rejected input\n")
            self.assertNotIn("secret-model",err.getvalue())
            for args in (
                ["--model","local","--output",str(output),"--cases","HEMLIG"],
                ["--model","local"],
                ["--model","secret\nmodel","--output",str(output),
                 "--private","/HEMLIG"],
            ):
                with redirect_stderr(io.StringIO()) as stderr:
                    with self.assertRaises(SystemExit) as caught:
                        adapter.run(args)
                self.assertEqual(caught.exception.code,2)
                self.assertEqual(stderr.getvalue(),"SEM003 invalid command\n")

    def test_cli_success_is_only_aggregate_and_excludes_keys(self):
        with tempfile.TemporaryDirectory() as work:
            target=Path(work)/"completed.json"
            server=_FakeServer("oracle")
            with patch.object(adapter.request,"build_opener",return_value=server):
                with patch.dict(os.environ,{"TOKENIZER_LOCAL_VLLM_API_KEY":"SECRET-LOCAL-TOKEN"}):
                    out,err=io.StringIO(),io.StringIO()
                    with redirect_stdout(out),redirect_stderr(err):
                        result=adapter.run([
                            "--model","LOCAL-PRIVATE-MODEL-NAME",
                            "--output",str(target),
                            "--disable-thinking",
                        ])
            self.assertEqual(result,0,err.getvalue())
            self.assertEqual(len(server.calls),72)
            report=json.loads(out.getvalue())
            self.assertEqual(report["public_cases"],36)
            self.assertEqual(report["requests_completed"],72)
            self.assertEqual(report["both_correct"],36)
            self.assertEqual(report["both_correct_accuracy"],1.)
            self.assertEqual(report["semantic_consistency"],1.)
            self.assertEqual(err.getvalue(),"")
            self.assertNotIn("LOCAL-PRIVATE-MODEL-NAME",out.getvalue())
            self.assertNotIn("SECRET-LOCAL-TOKEN",out.getvalue())
            self.assertNotIn(self.cases[0]["text"],out.getvalue())
            saved=target.read_text(encoding="utf-8")
            self.assertNotIn("LOCAL-PRIVATE-MODEL-NAME",saved)
            self.assertNotIn("SECRET-LOCAL-TOKEN",saved)
            self.assertNotIn("127.0.0.1",saved)
            self.assertTrue(all(
                req.get_header("Authorization")=="Bearer SECRET-LOCAL-TOKEN"
                for req,_ in server.calls))

    def test_mocked_local_network_opener_disables_proxies_and_redirects(self):
        fake=_FakeServer()
        with patch.object(adapter.request,"build_opener",return_value=fake) as spy:
            result=adapter.predict_paired_public(
                self.cases,model="local",endpoint=PUBLIC_ENDPOINT)
        self.assertEqual(len(fake.calls),72)
        args=spy.call_args.args
        self.assertEqual(len(args),2)
        self.assertIsInstance(args[0],adapter.request.ProxyHandler)
        self.assertEqual(args[0].proxies,{})
        self.assertIsInstance(args[1],NoRedirect)
        self.assertEqual(result["requests_completed"],72)


if __name__=="__main__":
    unittest.main()
