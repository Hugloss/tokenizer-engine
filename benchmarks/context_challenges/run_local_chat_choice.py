"""Run public meaning-choice cases against a trusted LOOPBACK chat-completions server.

This executable intentionally does not support private datasets, remote hosts,
redirects, proxies, or unbounded inference. It is not a network sandbox.
"""

from __future__ import annotations

import argparse
from functools import lru_cache
import ipaddress
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from urllib import error, parse, request

from .meaning_choice import PUBLIC_CASES, load_cases, model_inputs, score

MAX_REPLY_BYTES = 32_768
SYSTEM_INSTRUCTION = (
    'Select the single interpretation that best fits the highlighted focus word '
    'in its sentence context. Answer ONLY with a JSON object {"choice_id":"a"} '
    'where the value is one of the offered option IDs. If the context does not '
    'determine a single safe interpretation, answer ONLY {"choice_id":null}. '
    'Do not explain your answer, repeat the input, or guess from insufficient context.'
)


class ModelReplyError(ValueError):
    """The server returned a structurally unusable model response."""


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def local_chat_endpoint(base_url: str) -> str:
    """Allow only explicit HTTP(S) loopback origins with an optional /v1 path."""
    if type(base_url) is not str:
        raise ValueError('base URL must be a string')
    parsed = parse.urlsplit(base_url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('only loopback HTTP(S) origins are supported')
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError('invalid port') from exc
    if port is not None and not 1 <= port <= 65535:
        raise ValueError('invalid port')
    if parsed.query or parsed.fragment or parsed.path not in ('', '/', '/v1', '/v1/'):
        raise ValueError('URL must be the origin or its /v1 root')
    hostname = parsed.hostname
    try:
        loopback = ipaddress.ip_address(hostname).is_loopback
    except ValueError:
        loopback = hostname == 'localhost'
    if not loopback:
        raise ValueError('remote model endpoints are intentionally disabled')
    prefix = f'{parsed.scheme}://{parsed.netloc}'
    return prefix + '/v1/chat/completions'


def require_loopback_chat_endpoint(endpoint: str) -> None:
    parts = parse.urlsplit(endpoint)
    expected = local_chat_endpoint(f'{parts.scheme}://{parts.netloc}')
    if endpoint != expected:
        raise ValueError('only the exact local chat-completions endpoint is supported')


def parse_choice_reply(payload: bytes, options: set[str]) -> str | None:
    if not isinstance(payload, bytes) or len(payload) > MAX_REPLY_BYTES:
        raise ModelReplyError('invalid response payload')
    try:
        response = json.loads(payload.decode('utf-8', errors='strict'))
        choices = response['choices']
        if type(choices) is not list or len(choices) != 1:
            raise ModelReplyError('expected one choice')
        completion = choices[0]
        if completion.get('finish_reason') != 'stop':
            raise ModelReplyError('model did not finish normally')
        text = completion['message']['content']
        if type(text) is not str or len(text) > 1024:
            raise ModelReplyError('model must return a short JSON string')
        obj = json.loads(text)
        if type(obj) is not dict or set(obj) != {'choice_id'}:
            raise ModelReplyError('expected a single choice_id field')
        selected = obj['choice_id']
        if selected is not None and (type(selected) is not str or selected not in options):
            raise ModelReplyError('unknown interpretation')
        return selected
    except (UnicodeDecodeError, KeyError, TypeError, json.JSONDecodeError, IndexError, AttributeError) as exc:
        raise ModelReplyError('malformed model response') from exc


@lru_cache(maxsize=1)
def _public_inputs_by_id() -> dict[str, dict]:
    with PUBLIC_CASES.open(encoding='utf-8') as source:
        canonical = load_cases(source)
    return {entry['id']: entry for entry in model_inputs(canonical)}


def require_public_model_input(case: dict) -> None:
    # The *lowest* HTTP-capable function rejects any text/options not from
    # the frozen public fixture, even if a caller bypasses the CLI and batch.
    if type(case) is not dict:
        raise ValueError('only authored public model input is accepted')
    try:
        expected = _public_inputs_by_id().get(case.get('id'))
    except TypeError as exc:
        raise ValueError('only authored public model input is accepted') from exc
    if expected is None or case != expected:
        raise ValueError('only authored public model input is accepted')


def choose_for_public_case(opener, endpoint: str, model: str, case: dict, *,
                           timeout: float, max_tokens: int, disable_thinking: bool,
                           api_key: str | None) -> str | None:
    require_public_model_input(case)
    require_loopback_chat_endpoint(endpoint)
    # The only fields sent to the server are these public model_inputs fields.
    prompt = {
        'model': model, 'temperature': 0, 'max_tokens': max_tokens,
        'messages': [
            {'role':'system','content':SYSTEM_INSTRUCTION},
            {'role':'user','content':json.dumps(case, ensure_ascii=False,
                                               separators=(',',':'), allow_nan=False)},
        ],
    }
    if disable_thinking:
        prompt['chat_template_kwargs'] = {'enable_thinking': False}
    headers = {'Content-Type':'application/json'}
    if api_key:
        headers['Authorization'] = f'Bearer {api_key}'
    req = request.Request(endpoint, data=json.dumps(prompt, ensure_ascii=False).encode('utf-8'),
                          headers=headers, method='POST')
    with opener.open(req, timeout=timeout) as response:
        raw = response.read(MAX_REPLY_BYTES + 1)
    return parse_choice_reply(raw, {choice['id'] for choice in case['options']})


def _require_frozen_public_cohort(cases: tuple[dict, ...]) -> None:
    # Defense in depth: even a direct library call must not upload private text.
    # Re-read only the small public fixture; this is not in the per-case loop.
    with PUBLIC_CASES.open(encoding='utf-8') as source:
        canonical = load_cases(source)
    if type(cases) is not tuple or cases != canonical:
        raise ValueError('only the exact authored public benchmark can be sent')


def predict_all_public(cases: tuple[dict, ...], *, model: str, endpoint: str,
                       timeout: float = 15, max_tokens: int = 96,
                       disable_thinking: bool = False, api_key: str | None = None):
    # Reject accidental programmatic use with any non-public sample before HTTP.
    _require_frozen_public_cohort(cases)
    require_loopback_chat_endpoint(endpoint)
    opener = request.build_opener(request.ProxyHandler({}), NoRedirect())
    predictions = {}
    start = time.monotonic()
    for case in model_inputs(cases):
        predictions[case['id']] = choose_for_public_case(
            opener, endpoint, model, case, timeout=timeout,
            max_tokens=max_tokens, disable_thinking=disable_thinking, api_key=api_key,
        )
    return predictions, time.monotonic() - start


def save_predictions(path: Path, predictions: dict[str, str | None]) -> None:
    """Preserve prior receipts and write only on full successful completion."""
    if path.exists() or not path.parent.is_dir():
        raise ValueError('output already exists or parent directory is missing')
    temp = None
    try:
        fd, temp = tempfile.mkstemp(prefix='.meaning-choice-', suffix='.jsonl', dir=path.parent)
        os.chmod(temp, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            for ident, choice in predictions.items():
                stream.write(json.dumps({'id':ident,'choice_id':choice},
                                        ensure_ascii=False, separators=(',',':')) + '\n')
        os.link(temp, path)  # fail if a receipt appeared concurrently; no overwrite
    finally:
        if temp is not None and os.path.exists(temp):
            os.unlink(temp)


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Public-only local vLLM/OpenAI-style chat choice benchmark')
    parser.add_argument('--model', required=True, help='local served model name')
    parser.add_argument('--base-url', default='http://127.0.0.1:8000', help='loopback origin or /v1 root')
    parser.add_argument('--output', required=True, help='new prediction JSONL receipt file')
    parser.add_argument('--timeout', type=float, default=15.0, help='per-example HTTP seconds')
    parser.add_argument('--max-tokens', type=int, default=96, help='bounded answer token budget')
    parser.add_argument('--disable-thinking', action='store_true', help='send opt-in vLLM enable_thinking=false')
    args = parser.parse_args(argv)
    try:
        if (type(args.model) is not str or not 1 <= len(args.model) <= 256 or
                any(ord(c) < 33 for c in args.model)):
            raise ValueError('model identifier invalid')
        if not 0 < args.timeout <= 300 or not 1 <= args.max_tokens <= 512:
            raise ValueError('time/token bounds are invalid')
        endpoint = local_chat_endpoint(args.base_url)
        output = Path(args.output)
        if output.exists() or not output.parent.is_dir():
            raise ValueError('output must be a new file under an existing directory')
        with PUBLIC_CASES.open(encoding='utf-8') as source:
            cases = load_cases(source)
        predictions, elapsed = predict_all_public(
            cases, model=args.model, endpoint=endpoint, timeout=args.timeout,
            max_tokens=args.max_tokens, disable_thinking=args.disable_thinking,
            api_key=os.environ.get('TOKENIZER_LOCAL_VLLM_API_KEY'),
        )
        report = score(cases, predictions, private=False)
        save_predictions(output, predictions)
        print(json.dumps({'status':'complete','cases':len(cases),
                          'elapsed_seconds':round(elapsed, 2),'metrics':report},
                         ensure_ascii=False, sort_keys=True, allow_nan=False))
        return 0
    except Exception as exc:
        # Never echo HTTP response bodies, prompts, model output, credentials,
        # local source paths, headers, tracebacks, or partial predictions.
        print(f'public local model benchmark failed: {type(exc).__name__}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(run())
