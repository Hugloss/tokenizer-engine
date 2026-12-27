# EXP008 non-teacher baselines — aggregate results

> **Historical report, unverified.** [EXP063 approval](../compound_allomorphs/ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

Run 2026-12-27 under `AMENDMENT_008_BASELINES.md` (frozen before
fitting) on the CoDeRooMor v.01 lemgram view. No teacher,
no neural supervised arm. Aggregates only; the receipt stays in
private storage. H1 (teacher vs no-teacher) remains untested —
these are the comparators it will be measured against.

## Recombination cohort (surface-disjoint test: 930 compounds)

| Baseline | Macro boundary F1 | Exact-word | Simplex false-split | Derivation split |
| --- | ---: | ---: | ---: | ---: |
| whole_word | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| char_lexicon_dp | 0.6729 | 0.5151 | 0.0888 | 0.4569 |
| sentencepiece_bpe_400 | 0.3459 | 0.0097 | 0.9882 | 1.0000 |
| sentencepiece_bpe_800 | 0.4031 | 0.0387 | 0.9606 | 0.9990 |
| sentencepiece_bpe_1600 | 0.4528 | 0.0925 | 0.9250 | 0.9970 |
| sentencepiece_unigram_400 | 0.4137 | 0.0194 | 0.9901 | 1.0000 |
| sentencepiece_unigram_800 | 0.4820 | 0.0634 | 0.9744 | 0.9949 |
| sentencepiece_unigram_1600 | 0.5427 | 0.1194 | 0.9448 | 0.9929 |
| morfessor_baseline | 0.7075 | 0.3634 | 0.7278 | 0.9563 |

## Strict root-disjoint cohort (146 compounds, roots unseen in train)

| Baseline | Macro boundary F1 | Exact-word | Simplex false-split | Derivation split |
| --- | ---: | ---: | ---: | ---: |
| whole_word | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| char_lexicon_dp | 0.0046 | 0.0000 | 0.0440 | 0.0782 |
| sentencepiece_bpe_400 | 0.2845 | 0.0000 | 0.9853 | 1.0000 |
| sentencepiece_bpe_800 | 0.3104 | 0.0000 | 0.9688 | 1.0000 |
| sentencepiece_bpe_1600 | 0.3244 | 0.0000 | 0.9523 | 0.9989 |
| sentencepiece_unigram_400 | 0.2558 | 0.0000 | 0.9963 | 1.0000 |
| sentencepiece_unigram_800 | 0.2712 | 0.0000 | 0.9908 | 1.0000 |
| sentencepiece_unigram_1600 | 0.2904 | 0.0000 | 0.9817 | 1.0000 |
| morfessor_baseline | 0.3318 | 0.0068 | 0.8862 | 0.9824 |

## Reading

- On recombination, the train-only lexicon DP and Morfessor
  dominate (F1 0.67–0.71); SentencePiece optimizes token cost,
  not morpheme boundaries, and splits nearly every simplex word
  (as preregistered, these are different objectives).
- On strict root-disjoint, the lexicon DP collapses (F1 0.0046):
  unseen roots cannot be found in a train-only dictionary.
  Morfessor (0.3318) and SentencePiece (~0.29–0.32) degrade much
  less, but exact-word accuracy is ~0 for every baseline.
- `>4`-part gold compounds are rare (0.2% recombination, 0%
  root-disjoint), so the 1–4 segment-count API limit of the
  neural supervised arm is not a material denominator loss here.
- No baseline is promoted; H1/H2 await the teacher admission.
  The DP's recombination advantage is expected — it uses
  training gold boundaries directly — and is not evidence of
  generalization.
