# EXP007 protocol — learned byte-safe compound boundaries on held-out pseudowords

**Pre-registered before fitting; derived from EXP006 only.** Does a training-only character-gap boundary predictor recover enough segment positions for the EXP006 all-component classifier to work **without oracle test boundaries**? This is still an *authored synthetic fixture*, not real Swedish morphology, semantic tokenization or generative language modeling.

## Frozen input and leakage policy
- Use unchanged EXP006 `experiments/interior_identifiability/fixture.py` and exactly its 432 training, 144 validation and 144 test compounds, disjoint context IDs, balanced 3/4 component counts and three categories. Never fit a boundary detector from evaluation-set words or labels.
- All candidate positions are **Unicode-codepoint gaps** inside each full word; gold positives are the exact cumulative character lengths of authored constituent spans. Convert to UTF-8 byte positions only after selecting valid codepoint gaps if a later byte consumer needs them. No UTF-8 continuation-byte cuts.
- Every component starts with an authored role/cue pattern (`lv`, `åra/öka/äta`, `nm`, `ht`). This makes the task unusually easy and is deliberately an upper-bound engineering diagnostic.

## Frozen boundary models
1. `learned`: `DictVectorizer` over left/right Unicode 1-, 2- and 3-character windows and their paired 1-, 2-character forms for *every* internal gap. `LogisticRegression(max_iter=1000, C=1, class_weight='balanced', random_state=0)`. One fit on the training gap annotations; no tuning.
2. `shuffled` negative control: identical model, but per training word shuffle its binary gap labels using NumPy `Generator(11)`, preserving positive-count per word. One fit, never uses held-out gap labels.
3. `uniform`: no fit; put two cuts near 1/3 and 2/3 of the codepoint length, a deterministic 3-part guess. No count oracle.

- For each learned model, report raw threshold-0.5 gap precision/recall/F1, plus a bounded decoder that keeps all probabilities >=0.5 but enforces **2 or 3 internal boundaries** (the task-wide allowed 3/4 constituents), adding highest-probability candidates until 2 and removing lowest until 3. **Do not** use any per-example oracle component count.
- Report exact-boundary-match fraction, per-count precision/recall and predicted-cut-count distributions on test, and validation separately. The uniform baseline uses its two gaps directly.

## Downstream frozen comparison
- Refit the exact EXP006 `all` 1,024-feature byte-histogram + `LogisticRegression(max_iter=1000,C=10,random_state=0)` model on **training rows with oracle boundaries** (this is a source-consistent replication, not a fresh independent training seed).
- At inference compare using `oracle`, `learned`, `shuffled` and `uniform` segmented components. Preserve full UTF-8 word surface; decode each word from predicted spans. Map 3 components to slots 0/1/3 and 4 components to 0/1/2/3. No gold boundaries or labels at inference.
- Include independent char TF-IDF (2–5) logistic reference on full words, as in EXP006; no boundary requirement. Report exact test denominators, accuracy, proper multiclass log loss and by-count breakdown.
- Do **not** retune the all-component classifier on test; do not infer relative language-model quality.

## Evidence budget and interpretation
- Exactly two boundary fits (true/shuffled) and two classifier fits (all + char TF-IDF), **four fits total**; plus deterministic uniform heuristic and segmentation ablations. Exactly 2 CPU-affinity cores, numeric-library threads 2. Record convergence, source git/SHA-256, runtime versions and original full JSON receipt and failed attempts.
- Source files and seed/parameters committed **before** fits. Gold boundary F1 is 1.0 by definition. Results can be negative: if learned boundaries fail or are too easy, retain the result and explain what information the fixture exposes.
- **No release promotion**. Real evaluation next needs independent, rights-verified Swedish compounds and human/equivalent gold boundaries, frequency/corpus-domain-disjoint holdout, compression metrics and separate causal next-byte bits-per-byte.
