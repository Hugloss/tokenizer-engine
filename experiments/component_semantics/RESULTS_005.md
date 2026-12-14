# Experiment 005 — all-component pooling and component pair supervision

**32/32 preregistered fits completed:** 5 neural models × 3 seeds × 2 tracks, plus 2 deterministic TF-IDF/LR fits.
All neural heads allocate 23,468 parameters and use 20 epochs, 180 optimizer steps per fit. Source was frozen before fitting.

| Track | Model | Clean recombination | Unseen modifier | Unseen head | Both unseen | Both-unseen log loss ↓ |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| cued | Character TF-IDF/LR | 100.00% | 100.00% | 100.00% | 100.00% | 1.4353 |
| cued | Global pooling | 100.00% | 100.00% | 100.00% | 100.00% | 0.0023 |
| cued | First + last components | 100.00% | 100.00% | 100.00% | 100.00% | 0.0048 |
| cued | All components | 100.00% | 100.00% | 100.00% | 100.00% | 0.0050 |
| cued | All + true component pairs | 100.00% | 99.63% | 100.00% | 100.00% | 0.0679 |
| cued | All + shuffled pairs (negative control) | 100.00% | 99.81% | 100.00% | 100.00% | 0.0151 |
| opaque | Character TF-IDF/LR | 100.00% | 28.33% | 7.22% | 5.56% | 2.4963 |
| opaque | Global pooling | 100.00% | 56.11% | 12.22% | 5.56% | 6.6398 |
| opaque | First + last components | 100.00% | 33.52% | 7.41% | 2.78% | 15.1654 |
| opaque | All components | 100.00% | 39.81% | 10.93% | 6.48% | 14.1516 |
| opaque | All + true component pairs | 100.00% | 45.74% | 5.00% | 3.70% | 9.0457 |
| opaque | All + shuffled pairs (negative control) | 99.81% | 35.00% | 3.15% | 0.00% | 11.9939 |

### Opaque both-unseen accuracy by component count

| Model | 2 parts (n=12) | 3 parts (n=12) | 4 parts (n=12) |
| --- | ---: | ---: | ---: |
| Character TF-IDF/LR | 16.67% | 0.00% | 0.00% |
| Global pooling | 5.56% | 5.56% | 5.56% |
| First + last components | 2.78% | 2.78% | 2.78% |
| All components | 8.33% | 11.11% | 0.00% |
| All + true component pairs | 5.56% | 2.78% | 2.78% |
| All + shuffled pairs (negative control) | 0.00% | 0.00% | 0.00% |

## Interpretation

All cued-track models reach 100% on clean recombination and both-unseen accuracy, so a head-to-head accuracy advantage is **not established**. The cued fixture contains overt class-relevant spelling prefixes and is deliberately easy.

In opaque-track both-unseen cases, every model remains near the 8.33% random-guess reference, or below it. Neural probability scores are often much worse than a uniform 12-class log-loss reference (ln(12) ≈ 2.4849).

Pair-supervision did not fix the opaque unseen-component problem. Wrongly paired components are retained as a negative control; neither positive nor shuffled auxiliaries justify model promotion.

For 3–4 component words, the all-component primitive retains interior spans, but this experiment does **not** show that retaining them improves classification over first/last pooling. It is an implementational capability with independently checked gradients.

The component segmentation is an **oracle provided by the synthetic fixture** even at test. Real-world segmentation errors, real morphological meaning, and causal language-model behavior are untested.

## Evidence and reproducibility

- [Cohort-level metrics, 32 per-run both-unseen counts and SHA-256 receipt index](summary_005.json). Full per-cohort per-run totals remain in the raw archive.
- [Frozen pre-fit protocol](PROTOCOL_005.md).
- [Deterministic fixture](fixture.py), [benchmark runner](benchmark.py), and local mathematical/fixture tests.
- The 32 synthetic raw JSON receipts are preserved in an external deterministic `exp005.tar.xz` archive delivered with the experiment handoff; this PR does **not** contain that binary archive. Each raw receipt's SHA-256 is recorded in the index. No model checkpoints or private corpora are included.
- Some cued runs used CPU cores 0–1 while later runs used cores 2–3; every run used exactly two cores. Wall times are retained but no speedup is claimed.
- No hosted GitHub Actions were used. This is not a full release qualification or an improvement over established tokenizers.

## Follow-up question

Next experiment should move from oracle boundaries to learned or external-compound-teacher boundaries and use **independently sourced real Swedish compounds** with rights, full-source deduplication and a dictionary-disjoint holdout. The cued task needs harder legitimate uncertainty; do not modify this consumed test dataset.
