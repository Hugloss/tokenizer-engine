"""SEM003 — Public-only local vLLM paired SEM002 inference adapter.

No private datasets, remote hosts, proxies, redirects, training, model
downloads or background tasks. The exact original 36 authored public
SEM001/SEM002 cases are the ONLY model-facing inputs authorized here.

A complete local inference receipt is produced only after all 72
original/swapped requests finish normally and paired scoring passes.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from types import MappingProxyType
from urllib import request

from benchmarks.context_challenges.run_local_chat_choice import (
    MAX_REPLY_BYTES, NoRedirect, local_chat_endpoint,
    parse_choice_reply, require_loopback_chat_endpoint,
)
from benchmarks.semantic_counterbalance import benchmark as semantic


DEFAULT_MAX_TOKENS = 96
DEFAULT_TIMEOUT = 15.0
EXPECTED_CALLS = 72
SYSTEM_INSTRUCTION = (
    "Interpret the highlighted Swedish word or expression in its original "
    "sentence. Select the meaning of the offered option that fits the given "
    "context best. Answer ONLY with one JSON object "
    "{\"choice_id\":\"a\"} or {\"choice_id\":\"b\"}. "
    "If the context cannot safely select one interpretation, answer ONLY "
    "{\"choice_id\":null}. Do not repeat the sentence, explain your choice, "
    "or use facts not provided in the original context."
)


class _QuietParser(argparse.ArgumentParser):
    def error(self, message):
        print("SEM003 invalid command", file=sys.stderr)
        raise SystemExit(2)


@lru_cache(maxsize=1)
def _frozen_public_inputs() -> dict[tuple[str, str], dict]:
    """Compile the two exact ORIGINAL public prompt sets once per process."""
    cases = semantic.load_public_cases()
    result = {}
    for order in ("original", "swapped"):
        for case in semantic.model_inputs(cases, order=order):
            result[case["id"], order] = case
    if len(result) != EXPECTED_CALLS:
        raise AssertionError("invalid original public prompt count")
    return MappingProxyType({
        identity: MappingProxyType(dict(case))
        for identity,case in result.items()
    })


def require_sem002_public_case(case: dict, order: str) -> None:
    """Direct HTTP sender admission. No arbitrary/private text even via API."""
    if type(case) is not dict or order not in ("original", "swapped"):
        raise ValueError("only the original public SEM002 variants are accepted")
    try:
        expected = _frozen_public_inputs().get((case.get("id"), order))
    except TypeError as exc:
        raise ValueError("invalid original public input identity") from exc
    if expected is None or case != expected:
        raise ValueError("only the original public SEM002 prompt is accepted")


def _validate_inference_options(model: str, timeout: float, max_tokens: int,
                                disable_thinking: bool) -> None:
    if (type(model) is not str or not 1 <= len(model) <= 256
            or any(ord(char) < 33 or ord(char) == 127 for char in model)):
        raise ValueError("invalid local model identifier")
    if (type(timeout) not in (int, float)
            or not math.isfinite(timeout) or not 0 < timeout <= 300):
        raise ValueError("timeout must be a finite value within bounds")
    if type(max_tokens) is not int or not 1 <= max_tokens <= 512:
        raise ValueError("invalid bounded model reply length")
    if type(disable_thinking) is not bool:
        raise ValueError("disable_thinking must be a plain bool")


def choose_public_semantic_case(
    opener, endpoint: str, model: str, case: dict, *,
    order: str, timeout: float, max_tokens: int,
    disable_thinking: bool, api_key: str | None,
) -> str | None:
    """Bounded HTTP send, independently restricted at its lowest entry point."""
    require_sem002_public_case(case, order)
    require_loopback_chat_endpoint(endpoint)
    _validate_inference_options(model, timeout, max_tokens, disable_thinking)
    if api_key is not None and type(api_key) is not str:
        raise ValueError("invalid optional local API key")
    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": SYSTEM_INSTRUCTION},
            {"role": "user", "content": json.dumps(
                case, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            )},
        ],
    }
    if disable_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    req = request.Request(
        endpoint, data=json.dumps(
            payload, ensure_ascii=False, separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8"), headers=headers, method="POST",
    )
    with opener.open(req, timeout=timeout) as response:
        raw = response.read(MAX_REPLY_BYTES + 1)
    return parse_choice_reply(raw, {"a", "b"})


def predict_paired_public(
    cases: tuple[dict, ...], *, model: str, endpoint: str,
    timeout: float = DEFAULT_TIMEOUT,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    disable_thinking: bool = False,
    api_key: str | None = None,
    opener=None,
) -> dict:
    """Exactly 72 requests; no partial receipt or partial quality report.

    Alternate case-first variant to avoid a simple systematic temporal
    confound. The server may still be nondeterministic; this is NOT a
    trained model result until the user's actual local service is tested.
    """
    if type(cases) is not tuple or cases != semantic.load_public_cases():
        raise ValueError("only the complete frozen public SEM001 cases are permitted")
    require_loopback_chat_endpoint(endpoint)
    _validate_inference_options(model, timeout, max_tokens, disable_thinking)
    if opener is None:
        opener = request.build_opener(request.ProxyHandler({}), NoRedirect())
    original_cases = semantic.model_inputs(cases, order="original")
    swapped_cases = semantic.model_inputs(cases, order="swapped")
    predictions: dict[str, dict[str, str | None]] = {
        "original": {}, "swapped": {},
    }
    submitted = 0
    for i, (left, right) in enumerate(zip(
        original_cases, swapped_cases, strict=True
    )):
        if left["id"] != right["id"]:
            raise AssertionError("the original public pair ID changed")
        order = (
            (("original",left), ("swapped",right)) if i % 2 == 0
            else (("swapped",right), ("original",left))
        )
        for variant, case in order:
            selected = choose_public_semantic_case(
                opener, endpoint, model, case, order=variant,
                timeout=timeout, max_tokens=max_tokens,
                disable_thinking=disable_thinking, api_key=api_key,
            )
            predictions[variant][case["id"]] = selected
            submitted += 1
    if submitted != EXPECTED_CALLS:
        raise AssertionError("paired public benchmark ended incomplete")
    report = semantic.score_paired(
        cases, predictions["original"], predictions["swapped"],
    )
    if report["paired"]["n"] != 36:
        raise AssertionError("not all original public questions were scored")
    # Keep model ID as a hash only; never persist local source paths, host,
    # API keys, raw prompts or unbounded server response text.
    return {
        "status": "complete",
        "scope": "public_nonblind_sem003_local_model_pair",
        "source_sha256":semantic.PUBLIC_CASES_SHA256,
        "model_identifier_sha256":sha256(model.encode("utf-8")).hexdigest(),
        "inference_options": {
            "temperature":0,
            "timeout_seconds":float(timeout),
            "max_tokens":max_tokens,
            "disable_thinking":disable_thinking,
        },
        "requests_completed":submitted,
        "original_inputs_sha256":report["original_inputs_sha256"],
        "swapped_inputs_sha256":report["swapped_inputs_sha256"],
        "original_predictions":[
            {"id":case["id"],
             "predicted_choice":predictions["original"][case["id"]]}
            for case in cases
        ],
        "swapped_predictions":[
            {"id":case["id"],
             "predicted_choice":predictions["swapped"][case["id"]]}
            for case in cases
        ],
        "score":report,
    }


def save_complete_receipt(path: Path, receipt: dict) -> None:
    """One local atomic, no-overwrite 0600 receipt; never partial JSONL pairs."""
    if (not isinstance(path, Path) or path.exists()
            or not path.parent.is_dir()):
        raise ValueError("output must be a new local file in an existing directory")
    expected = {
        "status","scope","source_sha256","model_identifier_sha256",
        "inference_options","requests_completed","original_inputs_sha256",
        "swapped_inputs_sha256","original_predictions","swapped_predictions",
        "score",
    }
    if (type(receipt) is not dict or set(receipt) != expected
            or receipt["status"] != "complete"
            or receipt["scope"] != "public_nonblind_sem003_local_model_pair"
            or type(receipt["requests_completed"]) is not int
            or receipt["requests_completed"] != EXPECTED_CALLS
            or receipt["source_sha256"] != semantic.PUBLIC_CASES_SHA256
            or type(receipt["model_identifier_sha256"]) is not str
            or len(receipt["model_identifier_sha256"]) != 64
            or any(c not in "0123456789abcdef"
                   for c in receipt["model_identifier_sha256"])):
        raise ValueError("a complete exact public paired receipt is required")
    opts = receipt["inference_options"]
    if (type(opts) is not dict or set(opts) != {
            "temperature","timeout_seconds","max_tokens","disable_thinking"}
            or type(opts["temperature"]) is not int
            or opts["temperature"] != 0):
        raise ValueError("invalid paired original inference options")
    _validate_inference_options(
        "source_pinned_model", opts["timeout_seconds"],
        opts["max_tokens"], opts["disable_thinking"],
    )
    cases = semantic.load_public_cases()
    choices = {}
    for kind in ("original","swapped"):
        rows = receipt[kind + "_predictions"]
        if type(rows) is not list or len(rows) != len(cases):
            raise ValueError("incomplete public variant predictions")
        if any(
            type(row) is not dict or set(row) != {"id","predicted_choice"}
            or row["id"] != case["id"]
            for row,case in zip(rows,cases,strict=True)
        ):
            raise ValueError("source IDs or prediction schema changed")
        choices[kind] = {row["id"]:row["predicted_choice"] for row in rows}
    evaluated = semantic.score_paired(
        cases, choices["original"], choices["swapped"],
    )
    if (receipt["score"] != evaluated
            or receipt["original_inputs_sha256"]
                != evaluated["original_inputs_sha256"]
            or receipt["swapped_inputs_sha256"]
                != evaluated["swapped_inputs_sha256"]):
        raise ValueError("paired public score source identity mismatch")
    temporary = None
    try:
        fd, temporary = tempfile.mkstemp(
            prefix=".sem003-public-", suffix=".json",
            dir=path.parent,
        )
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump(receipt, output, ensure_ascii=False,
                      sort_keys=True, separators=(",", ":"), allow_nan=False)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.link(temporary, path)   # Atomic create; never overwrite existing.
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)


def run(argv: list[str] | None = None) -> int:
    parser = _QuietParser(
        description="Public-only paired Swedish semantic benchmark using local vLLM")
    parser.add_argument("--model", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", required=True)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--disable-thinking", action="store_true")
    args = parser.parse_args(argv)
    try:
        endpoint = local_chat_endpoint(args.base_url)
        output = Path(args.output)
        if output.exists() or not output.parent.is_dir():
            raise ValueError("output cannot overwrite a prior receipt")
        cases = semantic.load_public_cases()
        report = predict_paired_public(
            cases, model=args.model, endpoint=endpoint,
            timeout=args.timeout, max_tokens=args.max_tokens,
            disable_thinking=args.disable_thinking,
            api_key=os.environ.get("TOKENIZER_LOCAL_VLLM_API_KEY"),
        )
        save_complete_receipt(output, report)
        # Terminal report intentionally excludes model name, host, API key,
        # exact prompts, case IDs and any unvalidated private filenames.
        print(json.dumps({
            "status":"complete",
            "public_cases":36,
            "requests_completed":report["requests_completed"],
            "both_correct":report["score"]["paired"]["both_correct"],
            "both_correct_accuracy":report["score"]["paired"][
                "both_correct_accuracy"
            ],
            "semantic_consistency":report["score"]["paired"][
                "semantic_consistency"
            ],
            "answerable_both_coverage":report["score"]["paired"][
                "answerable_both_coverage"
            ],
        }, sort_keys=True, separators=(",", ":"), allow_nan=False))
        return 0
    except Exception:
        # No private rows are ever allowed, but never leak response bodies,
        # model names/paths, URL, credentials or tracebacks to console.
        print("SEM003 local public benchmark rejected input", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(run())
