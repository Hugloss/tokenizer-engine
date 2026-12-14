# EXP031 — Reusable conservative snapshot from already analyzed lexical source

**Completed first exact-checkout component experiment.** Full conservative
decisions and source-work diagnostics can be reused without a second
lexical trie traversal, while the original one-shot snapshot-only path
remains preferable when consumers do not need source diagnostics.

## Frozen protocol and public contracts

The [precommitted protocol](PROTOCOL_031.md) pins
41a63b7d633f026ec01214b80daa6ed924a62552 as the source baseline,
the original EXP026 fictional dataset SHA256
7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8,
four explicitly selected cohorts, nine rotated paired three-arm rounds
per cohort, exactly two CPU affinity cores, hash seed 0, and a 1.05×
matched-workload threshold.

**Original two-pass arm** obtains streaming lexical diagnostics and then
calls existing prepare_compound; it produces the complete conservative
snapshot but scans the original trie a second time. **New one-pass arm**
calls prepare_streaming_compound, producing the *same complete snapshot*
plus the same lexical strategy and source counts in one scan. **Third
control arm** calls only prepare_compound and does not provide diagnostic
evidence; it is cheaper functionality and **must not** be used as an
equal-work baseline to claim speedup.

The independent public
compile_compound_snapshot_from_analyses(tokenizer,word,ranked)
now provides a reusable exact decision/SHA256 snapshot from trusted,
already-ranked original full-width evidence. The existing EXP028
prepare_adaptive_compound uses the same helper, eliminating duplicate
conservative-decision construction without changing the historical
CompoundTokenizer or EXP027/EXP028/EXP030 rankers.

## Exact-source benchmark result

[Successful GitHub benchmark #49332902449](https://github.com/Hugloss/tokenizer-engine/actions/runs/49332902449),
Python 3.11.18, CPU affinity [0,1], hash seed 0.
All four source-matched cohorts exceeded the preregistered 1.05×
two-pass/one-pass threshold, with complete original snapshot parity.

| Fictional component cohort | Two-pass complete ms | New one-pass complete ms | Snapshot-only ms | Matched-work speedup | Source callbacks two→one |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sparse (20 forms) | 3.257 | 2.031 | 1.794 | **1.604×** | 322→161 |
| Dense (3 forms) | 32.028 | 16.198 | 16.200 | **1.977×** | 96→48 |
| Unicode (16 forms) | 2.520 | 1.554 | 1.374 | **1.621×** | 238→119 |
| Unknown (16 forms) | 0.868 | 0.629 | 0.535 | **1.380×** | 256→128 |

The two scan-count values are **observed** by a separate counting
subclass over each cohort's unique words, not inferred from code
comments or timed proxy calls. Across the four cohorts, the new API
avoids **456 trie-source-position callbacks** versus the matched
two-pass workflow. Every original-snapshot, candidate, Unicode/byte,
known-word abstention and k1/3/8/16 slice comparison passed:
**440 complete recorded equality checks**.

The original complete lossless
[receipt_031.json](receipt_031.json)
retains **36 rotated timing triplets / 108 original individual timing
samples**, all source/fixture SHA256 identities, full source callback
accounting, exact public-output checks and favorable and unfavorable
arms. The [independent receipt auditor](audit.py) validates every
source pin, original timing observation and recorded callback count
and rejects corrupted benchmark evidence.

## Engineering decision and limitations

**Accept the one-scan explicit multi-consumer helper.** It is useful
when consumers need a full decision/snapshot *and* derived lexical
strategy/source-work metadata. The unchanged historical
prepare_compound is still cheaper or tied if a consumer needs only
a snapshot. The helper does **not** make arbitrary externally
fabricated rankings trustworthy; structural validation does not
prove the provenance of the caller-provided rank. The caller must
supply an authentic complete full-width result.

No model is trained, source data downloaded or proprietary corpus
included. No real Swedish segmentation, WSD prediction, classifier
accuracy, causal language-model bits-per-byte, token fertility,
production vLLM throughput or peak memory improvements are claimed.
The original default and earlier experimental rankers remain intact.
