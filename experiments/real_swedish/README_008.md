# EXP008 — review packet, reproduction and non-promotions

**Scope:** real-Swedish *segmentation* study preregistered; **preflight tool finished on fictional controls only**. No gold CSV was loaded, no fits occurred and no real-word tokenizer was promoted. The current branch is named \`research/real-swedish-exp006\` historically, but the canonical study is **EXP008**.

## Current resources

| Evidence | Path or owner | Qualification |
| --- | --- | --- |
| Frozen protocol | [PROTOCOL_008.md](PROTOCOL_008.md) | Pre-CSV, pre-fit hypotheses and denominators |
| Leakage/normalization amendment | [AMENDMENT_008_01.md](AMENDMENT_008_01.md) | Pre-CSV, pre-fit clarification |
| Source and rights | [SOURCE_READINESS_008.md](SOURCE_READINESS_008.md) | Publisher metadata only; NO original CSV SHA-256 |
| Theoretical feasibility | [FEASIBILITY_008.md](FEASIBILITY_008.md) | Exact hash-probability algebra, not corpus results |
| Certified split/scorer | [preflight.py](preflight.py) | Domain experiment utility, accepts **reviewed inputs**, no guessed CSV parser |
| Negative controls | [test_preflight.py](test_preflight.py) | 29 offline tests on fictional IDs and ordinary Swedish strings |
| Machine verification | [VERIFICATION_008.json](VERIFICATION_008.json) | Two pinned test runs at 29/29; exact Git blobs match tested files |

Canonical data-intake issue: [Hugloss/data-index #446](https://github.com/Hugloss/data-index/issues/446). Original-byte retrieval and transport evidence belong to \`Hugloss/data-acquisition\`; this repo must **never become a second source catalog or corpus warehouse**.

## Why the preflight is intentionally independent of CSV structure

The source browser lists CoDeRooMor v.01 lemgram/morpheme CSV files but their original **bytes cannot be obtained in this execution environment**, and the paper's illustrative morphology columns are not proof of the CSV schema. Therefore:

- No unreviewed parser, automatic \`RealRoot\` assumption or fake publisher checksum has been added.
- \`ReviewedWord\` is a *domain review handoff*: a stable per-entry source ID, verbatim Unicode surface, **all** reviewed underlying root occurrence IDs, observed **codepoint** boundary positions and formation mechanism.
- \`ReviewedAlias\` adds a root/allomorph equivalence **only** with a nonempty independent reviewer evidence reference.
- Inconclusive homograph analyses, mixed root buckets, missing roots, inconsistent NFC variants and malformed word formations receive a **visible exclusion reason**, not a silently altered label.
- Reversible codepoint-to-byte conversion reuses \`tokenizer_engine.utf8.encode_utf8\`; the original spelling is not silently NFC-normalized during baseline fitting.
- All non-privileged baselines must see the **same exact train-only word surfaces**, not validation/test words or new word forms introduced after split inspection; the student teacher objective is constrained to known *train source IDs*. A test-time external dictionary analyzer must be separately marked **privileged**, with coverage.
- Predictors must supply exactly one result per certified row, including explicit \`None\` abstentions. Macro F1 treats an abstention on a compound as a failure, and root-lexeme controls penalize abstention separately. The scorer does **not** make a segmentation/model prediction.
- The paired bootstrap estimates the difference of **per-compound-word** F1s under the fixed seed, not a significance claim without an adequate real held-out sample.

## Test command

From a checkout with the tokenizer-engine source importable, run:

\`\`\`bash
PYTHONPATH=src python -m unittest discover -s experiments/real_swedish -p 'test_*.py' -v
\`\`\`

Local test qualification: **Python 3.13.5**, CPU affinity **0,1**, \`PYTHONHASHSEED=0\` and \`123\`, **27 passed / zero failures / zero skips on each run**. Source blob SHA-1 and SHA-256 verified against the committed experiment files and the existing tokenizer-engine UTF-8 codec. See [VERIFICATION_008.json](VERIFICATION_008.json).

These were *isolated exact file snapshots*, not a complete checkout; therefore **full repository qualification remains outstanding**. The test matrix also includes 12 seeded 80-word root-split property batches plus exhaustive enumeration of all 32 possible internal-boundary subsets on a five-gap fictional word. No GitHub Actions or heavy remote training was used. No measured training speedup is claimed.

## Blocking gates before any performance conclusion

1. Obtain and preserve original publisher CSV bytes and rights notes in \`data-acquisition\`, pin SHA-256, audit real headers and annotation alignment; do not mirror the corpus here.
2. Build reviewed word and allomorph identity manifests, freeze split feasibility and exact eligible/excluded denominators and prove source/surface/family isolation. The frozen root hash is intentionally strict and may exclude most multi-root words (see [FEASIBILITY_008.md](FEASIBILITY_008.md)); do **not** retune the salt after scores.
3. Match BPE, Unigram, Morfessor, lexical DP and teacher/student arms on training exposure, CPU and vocabulary budgets, with teacher-known test words stratified as privileged lookup.
4. Save immutable **every-fit** receipts (including negative results, failures, abstentions), independently replay held-out scoring and record model costs. Report full cohort coverage and limitations, not just surviving easy examples.
5. Only consider a tokenizer promotion after a **reproducible, significant real-compound held-out improvement** over appropriate baselines without test-time oracle boundaries. Next-byte prediction requires a separate strictly causal experiment and is **out of scope here**.

**Current research outcome:** sources and protocol identified; split/score machinery qualified on offline fictional controls; **model evidence = none, strict-root real-data feasibility = unknown, no promotion**.

See the [prospective training-only teacher implementation](AMENDMENT_008_TEACHER.md) for the separate offline checks and remaining real-data gates.
