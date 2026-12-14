# EXP012 — Hybrid per-occurrence Swedish sense expansion (authored diagnostic)

**2026-12-14 — completed offline, synthetic diagnostic; NO model release or real-Swedish WSD claim.**

## Provenance and comparison

- Protocol was committed **before implementation** at [`6261aed`](https://github.com/Hugloss/tokenizer-engine/commit/6261aed3499ba35b393209942a209e58f109dec3), and 38 authored cases were frozen at [`1c821de`](https://github.com/Hugloss/tokenizer-engine/commit/1c821de0368526c0176b8b65ddeaa7f6651263a8). No outside corpus or pretrained weights used.
- 8 dev + 8 validation + **22 test sentences**; 41 total `bilade` mentions, including **25 test occurrences** (11 travel, 9 demolition, 5 insufficient-context). Three test sentences contain two different sense labels for the *same* surface form.
- No model fitting, no numerical hyperparameter selection, no test-guided threshold tuning; fixed heuristic signal strengths, capped per named source, with explicit margin and abstention. The two signal sources are derived from correlated surface patterns and **must not be construed as independent evidence or calibrated probabilities**.
- Majority (always travel) and deliberately leaky whole-sentence keyword policy are negative controls. The latter cannot assign different senses to two occurrences in one sentence.
- An early **grammar-safety error** in the illustrative fixture gloss (`bröt upp` inserted before an existing `upp` -> `bröt upp upp`) was caught before the final receipt. The frozen fixture is unchanged; [`AMENDMENT_012_01.md`](AMENDMENT_012_01.md) documents using the inflected verb `mejslade` in the replacement span and keeping particles in original text. This is not a general paraphrase-generation solution.

## Frozen authored test results (25 verb occurrences)

| Method | Exact decisions (incl. correct abstentions) | Resolved coverage | Correct of resolved | Unsafe expansions | Correctly preserved ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: |
| Always travel | 11/25 (**44%**) | 25/25 | 11/25 | **14** | 0/5 |
| Global keyword | 15/25 (**60%**) | 22/25 | 12/22 | **10** | 3/5 |
| **Hybrid selective** | **25/25 (100%)** | **20/25 (80%)** | **20/20** | **0** | **5/5** |

For reference, the hybrid scored 8/8 on authored dev and 8/8 on authored validation, with two abstentions in each. These near-perfect numbers are *by-design* diagnostics over very short, manually composed sentences where contextual cues (`till` vs. a direct material object) are easy to engineer. They do **not** estimate generalization, genuine semantic reasoning, language-model quality, or even unobserved grammatical constructions. Splits reuse the same targeted words and grammar templates; no independent source/sense disjointness is claimed.

The exact same surface `bilade` appears twice with different senses in T09, T10 and T21. The hybrid scores each occurrence independently, derives `original word spans` once for the sentence and returns fully inspectable per-source evidence and alternatives. It leaves the original UTF-8 bytes intact; paraphrased output is a separately rendered, non-reversible derived text.

Illustration: `Jag bilade upp golvet och bilade ner till Europa.` -> `Jag mejslade upp golvet och körde bil ner till Europa.` This validates the authored sense/offset policy, not fluent rewriting in unrestricted Swedish.

## Critical post-freeze negative controls (NOT pooled with test)

After evaluating the originally frozen set, seven **new, explicitly exploratory** probes were written in [`challenges.py`](challenges.py). These are not a second blinded test set. **Six of six** contexts judged to have a resolvable sense lead the fixed hybrid to abstain because its surface-relation features do not recognize that construction. The seventh (genuinely ambiguous) correctly abstains.

| Example | Authored reading | Fixed hybrid |
| --- | --- | --- |
| `Jag bilade runt hela Öland.` | Travel | **Abstains — missed** |
| `Vi bilade genom Tyskland.` | Travel | **Abstains — missed** |
| `Jag bilade med bilmaskinen i källaren.` | Demolition | **Abstains — missed** |
| `Jag bilade upp ett spår i betongen.` | Demolition | **Abstains — missed** |
| `Vi bilade längs kusten.` | Travel | **Abstains — missed** |
| `Jag bilade upp en gammal platta.` | Demolition | **Abstains — missed** |
| `Jag bilade upp utan att säga vart.` | Unclear | Correctly abstains |

These six failures are **coverage failures, not incorrect forced expansions**. The baseline intentionally trades recall for low forced-expansion risk. It has only two correlated heuristic sources. These results explicitly rule out promoting it as a general Swedish meaning selector.

## Public, reusable and inspectable API

`tokenizer_engine.sense_fusion` adds only standard-library primitives: `word_spans`, `find_mentions`, `resolve_sense`, `render_expansions`, `SenseCandidate`, `SenseEvidence`, `SenseScore`, `SenseDecision`, `TextSpan`. Consumers can pass scored evidence from independently licensed lexical resources, POS/dependency models, compound analyses, contextual embeddings, or trained risk heads. The library stores **no lexical data, Swedish rules, hidden model weights, downloaded models or private sentences**. Consumers can cache and reuse exposed word spans and evidence for each sentence, rather than recomputing them for each occurrence.

Guardrails: exact source-codepoint spans, UTF-8 validation, no overlapping rewrites, highest vote per `(sense,source)` capped at 3.0, unknown/contradictory/unsupported candidates abstain, all alternative scores/evidence remain visible. `render_expansions` is explicitly **not** a lossless tokenizer.

## Evidence, replay and next direction

- Complete **79,163-byte** deterministic JSON receipt preserved losslessly in [`receipt_012.json.xz`](receipt_012.json.xz), compressed **3,588 bytes**. Original SHA-256 `d4a7259f721985f6aad3b84c6b64facb56d1a038a673770c36d7ba08538e0e76`; XZ SHA-256 `775b6e302e7c03680e920a7bab95e2a4ad83d10f4c3a6b6c123af9c8be56a4ca`.
- Per-row evidence: **123 predictions** = (8+8+25 occurrences) × 3 policies. Source SHA-256s for frozen protocol, fixture, amendment, public module and benchmark are in the receipt. [`audit.py`](audit.py) independently verifies canonical authored labels/spans, all baselines, evidence score arithmetic, threshold decisions, aggregated totals, source fingerprints and bounded single-stream XZ integrity.
- Exactly two CPU cores `[0,1]`, CPython 3.13.5, standard library only. Focused library tests **9/9 PASS**; EXP012 experiment and corruption-control tests **15/15 PASS**; audit **123/123 rows** verified. No hosted Actions, no trained weights. **Full repository regression suite NOT run**; no timing/speedup claim.

```bash
PYTHONPATH=src:experiments/contextual_senses taskset -c 0,1 \
  python -m unittest discover -s tests -p 'test_sense_fusion.py' -v
PYTHONPATH=src:experiments/contextual_senses taskset -c 0,1 \
  python -m unittest discover -s experiments/contextual_senses -p 'test_*.py' -v
PYTHONPATH=src:experiments/contextual_senses taskset -c 0,1 \
  python experiments/contextual_senses/audit.py \
  experiments/contextual_senses/receipt_012.json.xz
PYTHONPATH=src:experiments/contextual_senses taskset -c 0,1 \
  python experiments/contextual_senses/challenges.py
```

**Next independent study:** acquire reviewed real public Swedish contextual examples with traceable lexicographic sense IDs, train a *context-aware expansion gate* on training data with abstention cost, and evaluate on an untouched source/document/sense-disjoint split. Compare broader alternative providers (Sparv SALDO WSD, dependency analysis, semantic similarity, inflection-safe paraphrase candidates), then measure precision vs coverage/fluency and wrong-synonym rates. Språkbanken's documented available Sparv analyses are a public reference: <https://spraakbanken.gu.se/sparv/user-manual/available-analyses/>. No Sparv resources were actually loaded in this experiment.
