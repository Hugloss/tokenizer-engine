# EXP008 — source readiness, benchmarking gaps and ownership checks

**Audit date: 2026-12-14. Evidence level: publisher metadata + method documentation, NOT original-byte verification or an experiment.** This is an experiment-local *readiness memo*, not a competing data-index catalog. No per-word data, downloaded original corpus or trained model is committed.

## Why this follows the merged and ongoing work

- **EXP005** is merged into `main` at `9bc6463aeb0b8eb8915d76887df535e6fa4f3ad6`; its all-slot vs first/last and pair-supervision synthetic controls **did not** establish a gain on both-unseen opaque components. The all-slot API used authored true boundaries.
- **EXP006** has already been claimed by open [PR #3](https://github.com/Hugloss/tokenizer-engine/pull/3): an interior-component synthetic diagnostic. It reports high all-slot accuracy but a stronger character TF-IDF control and sensitivity to shifted boundaries.
- **EXP007** has already been claimed by open [PR #4](https://github.com/Hugloss/tokenizer-engine/pull/4): a train-only learned-gap diagnostic still on synthetic forms, stacked on #3. No real Swedish, causal LM or superiority claim follows.
- This separate PR was initially labelled EXP006 before the live PR check; its protocol was **renamed to EXP008 before any original data were acquired, models fitted or metrics produced**. The first protocol version remains inspectable in Git history at `08c3518` and the corrected version in `PROTOCOL_008.md`. The branch name is legacy; **the study ID is EXP008**. No competing EXP006 files remain in the final tree.

## Reviewed public sources

| Role | Publisher / primary resource | Publisher statements reviewed | Evidence and limitations |
| --- | --- | --- | --- |
| Human-reviewed gold | [CoDeRooMor v.01](https://sprakbanken.se/en/resources/coderoomor), [paper](https://aclanthology.org/2021.nodalida-main.18/) | 16,230 lemgrams, roots, derivations, compounds, binding morphemes; CSV lemgram/morpheme views; publisher lists **CC BY 4.0** | Original CSV **not acquired**; exact headers, source SHA-256, license notices and coverage unverified. A source card/license cannot prove label quality of every row or authorize republishing underlying learner essay text. |
| Source-pin independent corroboration | [`spraakbanken/metadata` at `07b4b5fde`](https://github.com/spraakbanken/metadata/blob/07b4b5fdecb56d2117d9d4d0c80a2eb9b10bd2ef/yaml/lexicon/coderoomor.yaml) | Publisher Git blob `553931663c966634716f4484f469596205cf43aa` declares edition, four downloadable URLs, rights metadata, and updated `2021-04-13` | Pin is **metadata bytes**, not a checksum of the CSV contents. The website says 1.96 MB / 856 KB for the two CSV views; these are page descriptions, not observed files. |
| Lexical evidence / teacher input | [SALDO](https://spraakbanken.gu.se/en/resources/saldo) and [SALDO morphology](https://spraakbanken.gu.se/en/resources/saldom) | Publisher metadata lists lexica and CC BY 4.0; SALDO also contains semantic associations / morphology | **Overlap risk:** CoDeRooMor lemgrams/senses are SALDO-linked. A full-word match in an external lexicon is a privileged lookup, not OOV generalization. Exact teacher lexicon bytes, version, rights and coverage pending. |
| External compound analyzer | [Sparv SALDO compound analysis](https://spraakbanken.gu.se/sparv/user-manual/available-analyses/) and [scoring FAQ](https://spraakbanken.gu.se/faq/hur-fungerar-sparvs-sammansattningsanalys) | SALDO morphology, NST pronunciation lexicon, Korp statistics; accepts compound candidates and ranks them; labels `saldo.complemgram` / `saldo.compwf` | Must pin tool/models and check all *underlying* components' licensing. It does not natively output CoDeRooMor gold's full derivational morphemes. Teacher-only whole-word lookup must be scored separately. |
| BPE / Unigram | [Google SentencePiece](https://github.com/google/sentencepiece), [paper](https://aclanthology.org/D18-2012/) | Established BPE / Unigram training + reversible tokenization with control of vocabulary size | **Token** boundaries and *word-formation morpheme* boundaries optimize different objectives; record both boundary accuracy and token cost rather than assigning a single universal score. |
| Morphology baseline | [Morfessor 2.0](https://morfessor.readthedocs.io/en/latest/) | Unsupervised / semi-supervised morphological segmentation, BSD-style license | Same train surfaces and fixed tuning budget required. Later training on CoDeRooMor gold would be a **supervised** condition and must be compared separately. |
| Corpus reference, not automatic gold | [SUC 3.0](https://sprakbanken.se/en/resources/suc3) | Partly research-license-gated; SUCX variant is scrambled and accessible without the same restrictions | **Do not substitute** SUC for annotated compound boundaries, and do not ingest restricted SUC originals simply because a corpus page exists. |

## Physical access and verification inventory

1. Publisher landing page located and checked against independent publisher-maintained metadata YAML. **PASS: description/license/date metadata consistent at this level only.**
2. Attempted retrieval of `https://svn.spraakbanken.gu.se/sb-arkiv/pub/coderoomor/CodeRoomor_v01_lemgramView.csv` in the present container. **BLOCKED: host DNS resolution failure.** No inference about permanent server status or content availability. Original byte size/SHA-256 = **UNKNOWN**.
3. No CSV source in this workspace; neither downloadable CSV headers nor the row-by-row morphological field encoding was inspected. The 2021 paper shows an illustrative *table* with `Lemgram, Sense, POS, Analysis, Segment., Pattern, RealRoot, WordForm, CEFR`, not a validated machine CSV schema. **BLOCKED: reader/parser contract not frozen.**
4. All disjoint-root splits, duplicate/sense audits, exact eligible counts and teacher coverage are **UNCOMPUTED**. Strict-root benchmark viability is UNKNOWN. Do not invent supports.
5. Official BPE, Unigram, Morfessor, supervised, teacher and no-split models: **0 finished fits**, **0 verified predictions**, **0 test cases**; no wall-time/speed claims.
6. No GitHub Actions, remote training, source rights promotion or production tokenizer API changes executed.
7. No raw publisher bytes, model weights, sample snippets or mixed data indexing were committed into the package.

## Important experimental hazards

- **Representation vs identifiability:** EXP005 proved a synthetic information-limit negative control. More pooling does not impart unknown meanings; EXP008 measures *segmentation*.
- **Linguistic gold versus unsupervised tokens:** A word may be tokenized efficiently with a boundary that is not linguistically annotated. Compare morphological boundary F1, byte-perfect reconstruction and compression/token counts as **separate** measures.
- **Compound versus derivation:** CoDeRooMor includes both. Sparv's **compound-only** supervision should not be misreported as complete morpheme supervision. Preserve unscored and unsupported derivational cases, not silently exclude them from aggregate inventory.
- **Linking morphemes:** Compounds with linking `s`/`o` can have a third morpheme even for two lexical roots. Report linguistic count, tokenizer count and exact offsets separately.
- **Surface vs root novelty:** Holding out complete words while retaining their roots is recombination, not dictionary-disjoint generalization. Root-overlap-free and teacher-unknown cohorts must be independently checked.
- **External teacher privileges:** SALDO may index the complete test word. Require in-lexicon / unseen-full-word / unknown-constituent stratification and an inference-time teacher diagnostic only when labelled *privileged*.
- **Data access gate:** Source metadata and cited research do not authorize a claim that the actual CSV bytes have been downloaded, validated, hashed or trained on.

## Repository ownership and next admissible actions

- `Hugloss/data-index`: canonical dataset source identity, edition/rights catalog, pinned checksums *once obtained*, discovery gaps.
- `Hugloss/data-acquisition`: network retrieval, immutable originals, source-byte receipts. This GitHub review did **not** operate its download pipeline.
- `Hugloss/tokenizer-engine`: EXP008 preregistration, dataset-specific reader after source inspection, leakage-safe splits, train/eval implementation, finite per-fit receipts and independent audits. No `classification-engine` imports or taxonomy labels.
- After publisher CSV is retrieved: verify file checksum, headers, encoding and annotation alignment; review rights, lock cohorts and numerical implementation *before fitting*. Use two cores; preserve failures, no hosted heavy Actions. A dataset infeasibility finding is itself a research result and should remain visible.

**Outcome of this cycle: research-source discovery and experimental risk specification complete, but performance evaluation NOT STARTED. No tokenizer model is promoted.**


## Integration note after the historical source review

The historical non-teacher runs remain provisional. The proposed branch
reported an exploratory 60-compound and 447-control root split. That raw
count combines controls and omits the later exposure exclusions. It cannot
qualify the strict evaluation. The [teacher adapter](AMENDMENT_008_TEACHER.md)
has passed authored checks with verified external models. Before any real
comparison, verify [permission scope](../../docs/PERMISSIONS_DISPOSITION.md),
frozen eligible counts and teacher coverage separately. No historical
approval is extended by this note.
