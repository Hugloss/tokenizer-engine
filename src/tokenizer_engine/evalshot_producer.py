"""EvalShot LING001 / SWLANGDEV001 public-only inference producer.

Admission and transport only. This module never grades, never
copies EvalShot gold or rationales, and never scores: prediction
JSONL produced here is handed to EvalShot's own scorer
(``python -m benchmarks.linguistic_meaning score`` /
``python -m benchmarks.swedish_language score``) with the pinned
subject repo/commit. No local model, no hosted endpoint and no
verified accuracy is implied by importing or unit-testing this
module; the default transport is exercised only when a caller
explicitly selects a model and a bounded budget.

Admission (all checked *before* any HTTP request is sent):

- The model-facing input export (``python -m benchmarks... inputs``
  at the pinned EvalShot commit) must match the pinned SHA-256,
  row count and case-identity set for the suite. Any drift in
  source bytes, cohort identity or option order fails closed.
- Rows may contain exactly ``id, arm, text, focus, occurrence,
  options``; options are exactly ``a``/``b`` with meanings. Gold,
  rationale or any other field is rejected.
- Default operation requires plain ``http`` on loopback
  (``localhost`` / ``127.0.0.1`` / ``::1``) at
  ``/v1/chat/completions`` -- no credentials, no remote host, no
  TLS-terminating proxy. A separate hosted opt-in requires the exact
  operator-authorized HTTPS base and key file. The transport disables proxies
  and redirects, sends exactly one request per row (no retries),
  and enforces a bounded timeout.
- Output predictions are create-once: an existing output path is
  refused, and the file is written only after every row answered.

The ``pin`` parameter on the validation/production functions is a
test seam for synthetic manifests with an injected transport only.
"""
from __future__ import annotations

from contextlib import ExitStack
import hashlib
import os
import re
import tempfile
from types import MappingProxyType
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

EVALSHOT_COMMIT = "db3e2c764439b36a8e6db4eeed54768c3ad81225"
PROMPT_VERSION = "evalshot-producer-v1"
MAX_INPUT_BYTES = 1_000_000
MAX_LINE_BYTES = 16_384
MAX_OUTPUT_TOKENS = 512
REASONING_EFFORTS = ("low", "medium", "high")
ARMS = ("original", "swapped")
_LOOPBACK_HOSTS = frozenset(("localhost", "127.0.0.1", "::1"))
# Hosted mode is opt-in per run: the operator supplies the exact
# authorized base with --hosted-base (plus --api-key-file). No
# provider host is named in this package; the base is checked
# against the endpoint on every call. Operational receipts are private. Hosted mode still requires the
# pinned public manifest, fixed prompt, one request per row and
# a bounded budget.


@dataclass(frozen=True)
class SuitePin:
    """Frozen identity of one EvalShot model-input manifest."""

    suite: str
    sha256: str
    case_ids: frozenset
    rows: int


SUITE_PINS = MappingProxyType({
    "ling001": SuitePin(
        "ling001",
        "ca21768c712a7157c295c053da139d81089369826b1f9e6333bef57f0a7d8cf8",
        frozenset((
            "ling001-axp4", "ling001-bk93", "ling001-cp64", "ling001-dt20",
            "ling001-ea98", "ling001-fm09", "ling001-gb57", "ling001-hz51",
            "ling001-jr35", "ling001-kd05", "ling001-lq32", "ling001-mn8x",
            "ling001-nv41", "ling001-pu60", "ling001-qe71", "ling001-rp86",
            "ling001-sx73", "ling001-tw50", "ling001-uz24", "ling001-vx07",
            "ling001-wc81", "ling001-xn34", "ling001-yk28", "ling001-yv76",
        )),
        48,
    ),
    "swlangdev001": SuitePin(
        "swlangdev001",
        "c2f78eb2b6c8ae7c8b12c07babdc89743dda419aa409240c43ec83f9a1aa4c1e",
        frozenset((
            "swdev1-as09", "swdev1-be96", "swdev1-bn48", "swdev1-bx31",
            "swdev1-cf59", "swdev1-cy16", "swdev1-db74", "swdev1-dv81",
            "swdev1-fa05", "swdev1-fz39", "swdev1-gw85", "swdev1-hg20",
            "swdev1-hi73", "swdev1-ht13", "swdev1-jl53", "swdev1-kx27",
            "swdev1-lo62", "swdev1-lu67", "swdev1-me71", "swdev1-mp46",
            "swdev1-mv72", "swdev1-nq83", "swdev1-nv04", "swdev1-om63",
            "swdev1-pe90", "swdev1-pk45", "swdev1-qa18", "swdev1-qr92",
            "swdev1-r8cd", "swdev1-rp24", "swdev1-sr06", "swdev1-ta09",
            "swdev1-tk80", "swdev1-tv41", "swdev1-uc87", "swdev1-wu64",
            "swdev1-wv35", "swdev1-xd50", "swdev1-yq12", "swdev1-zx30",
        )),
        80,
    ),
})


def _pin_for(suite: str, pin: SuitePin | None) -> SuitePin:
    if pin is not None:
        return pin
    try:
        return SUITE_PINS[suite]
    except KeyError:
        raise ValueError(f"unknown EvalShot suite {suite!r}") from None


def _unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON object key")
        value[key] = item
    return value


def _bounded_text(value, name: str) -> str:
    if (type(value) is not str or not value or value != value.strip()
            or len(value) > 4096):
        raise ValueError(f"invalid {name}")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        raise ValueError(f"invalid Unicode in {name}") from None
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"control character in {name}")
    return value


def validate_inputs(raw: bytes, suite: str = "ling001",
                    *, pin: SuitePin | None = None) -> tuple[dict, ...]:
    """Validate a model-facing input export against its pinned identity."""
    resolved = _pin_for(suite, pin)
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_INPUT_BYTES:
        raise ValueError("invalid or oversized input manifest")
    if hashlib.sha256(raw).hexdigest() != resolved.sha256:
        raise ValueError(f"{resolved.suite} input manifest SHA-256 mismatch")
    if not raw.endswith(b"\n"):
        raise ValueError("input manifest must end with a newline")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise ValueError("input manifest is not strict UTF-8") from None
    lines = text.split("\n")[:-1]
    if len(lines) != resolved.rows:
        raise ValueError(
            f"{resolved.suite} manifest must have {resolved.rows} rows")
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for line in lines:
        if not 1 <= len(line.encode("utf-8")) <= MAX_LINE_BYTES:
            raise ValueError("invalid input manifest line length")
        try:
            row = json.loads(line, object_pairs_hook=_unique_object,
                             parse_constant=_reject_constant)
        except ValueError:
            raise ValueError("invalid JSON in input manifest") from None
        if not isinstance(row, dict) or set(row) != {
                "id", "arm", "text", "focus", "occurrence", "options"}:
            raise ValueError(
                "model-facing rows may contain only id/arm/text/focus/"
                "occurrence/options (gold or rationale fields are forbidden)")
        if row["arm"] not in ARMS:
            raise ValueError("invalid arm")
        if type(row["occurrence"]) is not int or row["occurrence"] < 0:
            raise ValueError("invalid occurrence")
        _bounded_text(row["id"], "id")
        _bounded_text(row["text"], "text")
        _bounded_text(row["focus"], "focus")
        options = row["options"]
        if (not isinstance(options, list) or len(options) != 2
                or any(not isinstance(o, dict) or set(o) != {"id", "meaning"}
                       for o in options)
                or [o["id"] for o in options] != ["a", "b"]):
            raise ValueError("options must be exactly a and b with meanings")
        for option in options:
            _bounded_text(option["meaning"], "option meaning")
        key = (row["id"], row["arm"])
        if key in seen:
            raise ValueError("duplicate (id, arm) row")
        seen.add(key)
        rows.append(row)
    expected = {(case_id, arm) for case_id in resolved.case_ids for arm in ARMS}
    if seen != expected:
        raise ValueError("manifest case identities or arms drifted from pin")
    return tuple(rows)


def _reject_constant(value: str):
    raise ValueError(f"nonfinite JSON value {value!r} is forbidden")


def _normalize_base(base: str) -> str:
    """Canonicalize an operator-supplied hosted base (no path/port)."""
    if type(base) is not str:
        raise ValueError("hosted base must be a string")
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+/?", base):
        raise ValueError("invalid hosted base")
    parsed = urlparse(base.rstrip("/"))
    if (parsed.scheme != "https" or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.port is not None or parsed.query or parsed.fragment
            or parsed.path not in ("", "/")):
        raise ValueError(
            "hosted base must be https://<host> with no port, "
            "credentials, query, fragment or path")
    return f"https://{parsed.hostname}"


def validate_endpoint(endpoint: str, *, hosted: bool = False,
                      api_key: str | None = None,
                      hosted_base: str | None = None) -> str:
    """Accept loopback, or -- when ``hosted`` -- an operator base.

    Loopback mode: plain ``http`` on localhost/127.0.0.1/::1 at
    ``/v1/chat/completions``, no credentials, query or fragment.
    Hosted mode: ``https`` on exactly the operator-supplied
    ``hosted_base`` plus ``/v1/chat/completions``, no explicit
    port, no credentials in the URL, and a nonempty API key
    supplied separately (header only, never in the URL or
    receipt).
    """
    if type(endpoint) is not str:
        raise ValueError("endpoint must be a string")
    if type(hosted) is not bool:
        raise TypeError("hosted must be a boolean")
    if not endpoint.isascii() or not endpoint.isprintable() or any(
            x in endpoint for x in (" ", ";", "?", "#", "\\")):
        raise ValueError("invalid endpoint")
    parsed = urlparse(endpoint)
    if parsed.username is not None or parsed.password is not None \
            or parsed.query or parsed.fragment:
        raise ValueError("endpoint must not carry credentials, query "
                         "or fragment")
    if hosted:
        if (parsed.scheme != "https" or parsed.port is not None
                or parsed.path != "/v1/chat/completions"
                or type(api_key) is not str or not api_key.strip()
                or len(api_key) > 4096 or not api_key.isascii() or not api_key.isprintable()
                or hosted_base is None
                or f"https://{parsed.hostname}" != _normalize_base(hosted_base)):
            raise ValueError(
                "hosted endpoint must be https://<hosted_base>/"
                "v1/chat/completions, with an API key supplied "
                "separately")
        return endpoint
    if hosted_base is not None or api_key is not None:
        raise ValueError("hosted_base requires hosted=True")
    if (parsed.scheme != "http" or parsed.hostname not in _LOOPBACK_HOSTS
            or parsed.path != "/v1/chat/completions"):
        raise ValueError(
            "endpoint must be http://<loopback>/v1/chat/completions "
            "(use hosted=True with --hosted-base for an on-prem endpoint)")
    if parsed.port is not None and not 1 <= parsed.port <= 65535:
        raise ValueError("invalid endpoint port")
    return endpoint


def build_prompt(row: dict) -> str:
    """Fixed prompt from model-facing fields only (see PROMPT_VERSION)."""
    options = "\n".join(
        f"{option['id']}: {option['meaning']}" for option in row["options"])
    return (
        f"Text: {row['text']}\n"
        f"Focus: {row['focus']} (occurrence {row['occurrence']})\n"
        f"Which option describes the focus?\n{options}\n"
        "Answer with exactly one of: a, b, abstain"
    )


def parse_choice(content: object) -> str | None:
    """Strict answer parsing: exactly a, b or abstain; anything else fails."""
    if type(content) is not str:
        raise ValueError("model response content must be a string")
    answer = content.strip()
    if answer in ("a", "b"):
        return answer
    if answer == "abstain":
        return None
    raise ValueError("model answer is not exactly a, b or abstain")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D102 - admission
        raise urllib.error.HTTPError(args[0].full_url, 0, "redirect refused",
                                     None, None)


def _default_transport(endpoint: str, timeout: float, *,
                      api_key: str | None = None):
    """Proxy-free, redirect-free single-shot transport.

    Loopback endpoints send no credentials. Hosted allowlisted
    endpoints send the operator-supplied API key as an
    ``Authorization`` header only; it is never placed in the URL,
    the request body or any receipt.
    """
    def transport(request: dict) -> str:
        body = json.dumps(request, ensure_ascii=False).encode("utf-8")
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), _NoRedirect())
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        http = urllib.request.Request(
            endpoint, data=body, method="POST", headers=headers)
        try:
            with opener.open(http, timeout=timeout) as response:
                raw = response.read(MAX_INPUT_BYTES + 1)
                if len(raw) > MAX_INPUT_BYTES:
                    raise ValueError("oversized inference response")
                payload = json.loads(raw, object_pairs_hook=_unique_object,
                                     parse_constant=_reject_constant)
        except (urllib.error.URLError, OSError, ValueError):
            raise ValueError("model request failed") from None
        try:
            choices = payload["choices"]
            if not isinstance(choices, list) or len(choices) != 1:
                raise ValueError("expected one completion")
            choice = choices[0]
            if not isinstance(choice, dict) or choice.get("finish_reason") != "stop":
                raise ValueError("incomplete model response")
            return choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError("malformed local model response") from exc
    return transport


def produce_predictions(raw: bytes, suite: str, *, endpoint: str, model: str,
                        output_path: str | Path,
                        model_revision: str | None = None,
                        transport=None, timeout: float = 30.0,
                        max_requests: int | None = None,
                        disable_thinking: bool = False,
                        receipt_path: str | Path | None = None,
                        max_tokens: int = 16,
                        hosted: bool = False,
                        api_key_file: str | Path | None = None,
                        hosted_base: str | None = None,
                        reasoning_effort: str | None = None,
                        pin: SuitePin | None = None) -> dict:
    """Run one bounded local-model request per admitted row.

    Every admission check runs before the first request. Returns a
    receipt describing what was requested (model id as requested --
    not host-attested); the prediction JSONL is written create-once
    only after all rows answered. ``disable_thinking`` sends
    ``chat_template_kwargs.enable_thinking=False`` (vLLM thinking
    models); servers that ignore it still answer the fixed prompt.
    ``receipt_path`` additionally persists the receipt JSON,
    create-once. The effort option is a request, never proof of how a
    backend spent its budget. Grading is EvalShot's job.
    """
    if pin is not None and (transport is None or pin.suite != suite or suite in SUITE_PINS):
        raise ValueError("custom pins require a separate fixture suite and injected transport")
    resolved = _pin_for(suite, pin)
    rows = validate_inputs(raw, suite, pin=pin)
    api_key = None
    if api_key_file is not None:
        if not hosted:
            raise ValueError("api_key_file requires hosted=True")
        try:
            with Path(api_key_file).open(encoding="utf-8") as handle:
                key_text = handle.read(4098)
            if len(key_text) > 4097:
                raise ValueError("key too long")
            api_key = key_text.strip()
        except (OSError, ValueError):
            raise ValueError("cannot read API key file") from None
        if not api_key:
            raise ValueError("API key file is empty")
    if hosted and api_key is None:
        raise ValueError("hosted mode requires api_key_file")
    validate_endpoint(endpoint, hosted=hosted, api_key=api_key,
                      hosted_base=hosted_base)
    _bounded_text(model, "model")
    if model_revision is not None:
        _bounded_text(model_revision, "model revision")
    if suite == "ling001" and not hosted:
        if model_revision is None or max_requests is None or receipt_path is None:
            raise ValueError("local LING001 requires model revision, request budget and receipt")
    if type(timeout) not in (int, float) or not 0 < timeout <= 120:
        raise ValueError("timeout must be within (0, 120] seconds")
    if type(disable_thinking) is not bool:
        raise TypeError("disable_thinking must be a boolean")
    if type(max_tokens) is not int or not 1 <= max_tokens <= MAX_OUTPUT_TOKENS:
        raise ValueError(f"max_tokens must be within 1..{MAX_OUTPUT_TOKENS}")
    if reasoning_effort is not None:
        if type(reasoning_effort) is not str or reasoning_effort not in REASONING_EFFORTS:
            raise ValueError("reasoning_effort must be low, medium or high")
        if disable_thinking:
            raise ValueError("reasoning_effort conflicts with disable_thinking")
    budget = resolved.rows if max_requests is None else max_requests
    if type(budget) is not int or budget < resolved.rows:
        raise ValueError("request budget below the full cohort size")
    output = Path(output_path)
    receipt_file = Path(receipt_path) if receipt_path is not None else None
    paths = [output] if receipt_file is None else [output, receipt_file]
    receipt = {
        "suite": resolved.suite,
        "evalshot_commit": EVALSHOT_COMMIT,
        "inputs_sha256": resolved.sha256,
        "prompt_version": PROMPT_VERSION,
        "model_requested": model,
        "model_revision_requested": model_revision,
        "model_revision_attested": None,
        "model_attested": False,
        "max_requests": budget,
        "endpoint": endpoint,
        "timeout_seconds": float(timeout),
        "disable_thinking": disable_thinking,
        "reasoning_effort": reasoning_effort,
        "max_tokens": max_tokens,
        "hosted": hosted,
        "endpoint_host": urlparse(endpoint).hostname,
        "output_path": str(output),
    }
    # Only the row count and output digest remain unknown before inference.
    try:
        json.dumps(receipt, ensure_ascii=False).encode("utf-8")
        if receipt_file is not None:
            str(receipt_file).encode("utf-8")
    except ValueError:
        raise ValueError("receipt metadata must be encodable as UTF-8 JSON") from None
    if len({p.resolve() for p in paths}) != len(paths):
        raise ValueError("prediction and receipt destinations must differ")
    if any(os.path.lexists(p) for p in paths):
        raise ValueError("refuse to overwrite existing output")
    with ExitStack() as stack:
        # Stage privately in each destination directory before any request.
        staged = [stack.enter_context(tempfile.NamedTemporaryFile(
            dir=p.parent, mode="w", encoding="utf-8", newline="\n")) for p in paths]
        send = transport if transport is not None else _default_transport(
            endpoint, float(timeout), api_key=api_key)
        predictions: list[dict] = []
        for row in rows:
            request = {
                "model": model,
                "messages": [{"role": "user", "content": build_prompt(row)}],
                "temperature": 0,
                "max_tokens": max_tokens,
            }
            if disable_thinking:
                request["chat_template_kwargs"] = {"enable_thinking": False}
            if reasoning_effort is not None:
                request["reasoning_effort"] = reasoning_effort
            content = send(request)
            predictions.append({
                "id": row["id"], "arm": row["arm"],
                "choice_id": parse_choice(content),
            })
        rendered = "".join(
            json.dumps(prediction, ensure_ascii=False, sort_keys=True) + "\n"
            for prediction in predictions)
        receipt["requests"] = len(predictions)
        receipt["output_sha256"] = hashlib.sha256(rendered.encode("utf-8")).hexdigest()
        staged[0].write(rendered)
        if receipt_file is not None:
            staged[1].write(json.dumps(receipt, ensure_ascii=False, sort_keys=True) + "\n")
            receipt["receipt_path"] = str(receipt_file)
        for f in staged:
            f.flush()
        published = []
        try:
            for f, path in zip(staged, paths, strict=True):
                os.link(f.name, path)
                published.append((f, path))
        except OSError:
            for f, path in published:
                if path.exists() and os.path.samefile(f.name, path):
                    path.unlink()
            raise ValueError("unable to publish output pair") from None
    return receipt


def main(argv=None) -> int:
    """CLI: admit a pinned manifest and query an explicit local model.

    Example (only with a local loopback model running)::

        python -m tokenizer_engine.evalshot_producer --suite ling001 \
            --inputs ling001_inputs.jsonl \
            --endpoint http://127.0.0.1:8000/v1/chat/completions \
            --model MODEL --model-revision REVISION --max-requests 48 \
            --receipt private-receipt.json --output predictions.jsonl

    The manifest must be the unmodified EvalShot ``inputs`` export at
    the pinned commit; anything else is rejected before any request.
    Prints only aggregate status fields. Grading remains EvalShot's job.
    """
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", required=True, choices=sorted(SUITE_PINS))
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--model-revision",
                        help="requested server revision for private records only, "
                             "required with --receipt and --max-requests for local LING001")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--max-requests", type=int, default=None)
    thinking = parser.add_mutually_exclusive_group()
    thinking.add_argument("--disable-thinking", action="store_true",
                          help="send chat_template_kwargs.enable_thinking=False")
    thinking.add_argument("--reasoning-effort", choices=REASONING_EFFORTS,
                          help="request a backend effort level (omitted by default)")
    parser.add_argument("--max-tokens", type=int, default=16,
                        help=f"per-request output limit (1..{MAX_OUTPUT_TOKENS}, default 16)")
    parser.add_argument("--hosted", action="store_true",
                        help="use the operator-supplied on-prem https "
                             "base (requires --hosted-base and "
                             "--api-key-file)")
    parser.add_argument("--hosted-base", default=None,
                        help="exact authorized https://<host> base for "
                             "hosted mode; the endpoint must sit on it")
    parser.add_argument("--api-key-file", type=Path, default=None,
                        help="file containing the hosted API key; the "
                             "key is sent as a header only")
    parser.add_argument("--receipt", type=Path, default=None,
                        help="also persist the receipt JSON, create-once")
    args = parser.parse_args(argv)
    if args.suite == "ling001" and not args.hosted and (
            not args.model_revision or args.max_requests is None or args.receipt is None):
        parser.error("local LING001 requires --model-revision, --max-requests and --receipt")
    try:
        with args.inputs.open("rb") as stream:
            raw = stream.read(MAX_INPUT_BYTES + 1)
    except OSError:
        parser.error("cannot read inputs manifest")
    receipt = produce_predictions(
        raw, args.suite, endpoint=args.endpoint, model=args.model,
        model_revision=args.model_revision,
        output_path=args.output, timeout=args.timeout,
        max_requests=args.max_requests,
        disable_thinking=args.disable_thinking,
        receipt_path=args.receipt,
        max_tokens=args.max_tokens,
        hosted=args.hosted,
        api_key_file=args.api_key_file,
        hosted_base=args.hosted_base,
        reasoning_effort=args.reasoning_effort)
    print(json.dumps({key: receipt[key] for key in (
        "suite", "requests", "prompt_version", "model_attested", "hosted")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
