# WSD001 — Safe context-bound sense router: implementation/verification

**Status:** completed local engineering verification on 2026-12-14, no real Swedish word-sense disambiguation model trained and no semantic-accuracy or latency improvement claimed. PR #17 is separate from ongoing compound routing/tokenizer PRs #13 and #15.

## Provenance
- Pre-implementation protocol was committed at `a1ebcf994a9a6bbfb44cc18243ff409b259e23ef` before the new module and tests.
- Versioned reusable module: `src/tokenizer_engine/sense_router.py` (Git blob `5f42ec0859b6288e3778e52bb5048e4d6cc74b76`).
- Versioned focused test source: `tests/test_sense_router.py` (Git blob `5ac0800daa03a6a6cc7f0dac77e005276f0ac482`).
- Frozen EXP012 source/receipt unchanged; its `sense_fusion.py` source hash remains `b042c52c202130282d76e94189ec2209c2d7aadf`.
- Standard library only, no pretrained NLP, no licensed dictionary ingestion, no CI training, no real Swedish held-out score.

## Verified controls (same checked local files as Git blobs)
Exactly **2 CPU cores (0, 1)**. CPython 3.13.5. No failures, errors or skips.

| Suite | Tests | Result |
| --- | ---: | --- |
| New WSD001 source-bound router | 15 | PASS |
| Unmodified merged EXP012 public fusion | 9 | PASS |
| Unmodified EXP012 benchmark/auditor tests | 15 | PASS |
| **Total** | **39** | **PASS** |

Additionally the original **123/123 authored EXP012 predictions** passed the source-fingerprint auditor after WSD001 was added. The new router's 15 tests include a fixed-seed **128-case Unicode multi-mention edit/offset loop** (128 iterations are internal to one test; not 128 independent training examples). WSD001 changes no original EXP012 benchmark scores.

### Independent logical/reuse controls

- Two occurrences of `bilade` in the same source text may be routed to *different* senses and different approved expansions with correct codepoint/byte positions.
- No signals, conflicting signals, mismatched templates, conflicting templates, invalid Unicode and stale source text fail closed. `bilade upp` -> `mejslade upp` never creates a doubled `upp`.
- Two separate provider names sharing family `statistical` count as **one vote**. A third provider with the same family still does not satisfy the default two-family policy. Family independence itself is **not established** by the code.
- **Deterministic component-op reduction:** for one mention with **32 matching templates**, precomputed following-word evidence is requested **once**, versus 32 lookups in the initial local implementation. Only a logical method-call count is claimed; no microbenchmark timing or real-world speedup is claimed.
- The output retains the original byte-exact string and provides a separate optional derived string with inspected per-edit records. Explicit sources and all competing sense scores remain visible.

## Reproduce

```bash
PYTHONPATH=src taskset -c 0,1 python -m unittest discover \
  -s tests -p test_sense_router.py -v

# Existing EXP012 controls, not rewritten:
PYTHONPATH=src:experiments/contextual_senses taskset -c 0,1 \
  python -m unittest discover -s tests -p test_sense_fusion.py -v
PYTHONPATH=src:experiments/contextual_senses taskset -c 0,1 \
  python -m unittest discover -s experiments/contextual_senses -p 'test_*.py' -v
PYTHONPATH=src:experiments/contextual_senses taskset -c 0,1 \
  python experiments/contextual_senses/audit.py \
  experiments/contextual_senses/receipt_012.json.xz
```

**Scope limitation:** only the focused suites above were executed locally. This is not a full repository regression run and there is no hosted check.

## Limitations and next work

The router is **not** a Swedish syntactic parser and does not establish that an approved paraphrase is grammatical in every context. Template guards are exact word-surface constraints; a human or independent morphology/parsing source must provide correct forms. The API does **not** learn provider reliability, calibrate probabilities, or guarantee that separately declared evidence families are statistically independent. Benchmarks requiring real language performance, polysemy, synonym precision, out-of-vocabulary compounds, domain shifts and calibrated selective expansion require a separate preregistered dataset and fit. Retain the six exploratory coverage failures from EXP012 as negative evidence; this change does not repair or relabel them.
