# EXP005 — all-component representations and training-only pair supervision

**Preregistered on the EXP005 branch before any model fits.** Source-owner: tokenizer-engine; domain classification remains a synthetic experimental consumer, not a package API.

## Rationale and hypotheses

In EXP004, the variable-count model's expected pooled representation retained only the **first and last** component means. Interior components could influence contextual features and boundary scores but had no independent feature slot. A boundary teacher learned high clean-recombination segmentation without recovering class meaning on unseen constituent pairs.

This experiment asks whether exposing *every component* or training a **same-component-in-different-compounds** representation objective helps on unfamiliar full words. A separately authored synthetic dataset is used; results must not be presented as real Swedish, genuine semantic reasoning or generative tokenization.

Hypotheses: (H1) complete component representation may outperform first/last pooling for three-/four-part inputs, (H2) pair supervision may improve robustness on unseen constituents **when a transferable regularity exists**, and (H3) with random opaque previously unseen constituents and no independent meaning source, no method should reliably assign their arbitrary classes. Failure to beat a trivial baseline is a valid result.

## Core primitive

Add `tokenizer_engine.components.pool_components(features, mask, boundaries, max_components=4)` for **externally supplied observed segment boundaries**. Return one vector and length per segment plus a padding mask. The function is differentiable in features; it does not itself infer boundaries. Byte indices must already be aligned to UTF-8 codepoints by the consumer if needed.

Add `paired_component_contrastive(left, right, temperature=0.2)`: symmetric InfoNCE for same-component representations in different contexts. Consumers **must** provide positive pairs with one unique component identity per contrastive row; all off-diagonal rows are negatives, so duplicate identities within one pair batch are forbidden. This objective is not an implicit semantic vocabulary or synonym oracle.

Tests: independent slice-mean oracle, ragged padding and singleton cases, numerical gradients, rejection of malformed masks/boundaries, symmetric contrastive reference formula, finite gradients and negative controls. Root package import must remain standard-library-only.

## Data

Two **fictional** independent generation tracks with identical sizes, labels and splits:

- **`cued`**: every abstract category has an authored stable character/byte cue visible in unseen constituent strings; a learnable spelling-pattern explanation exists.
- **`opaque`**: constituent strings are independently generated without a group-specific marker; for unseen constituent identities category assignment is arbitrary and should be non-identifiable from prior text alone.

Labels are the Cartesian product of four modifier groups and three head groups: **12 fictional classes**, not SNI, CPV or observed semantics. Complete forms have **two, three or four components**, where zero, one or two middle components are neutral for the label.

For modifier/head indices 0–4, `(i+j)%5==0` assigns recombination test and `==1` recombination validation; remaining combinations are training. Index 5 is reserved for unseen validation, index 6 for unseen test. Mixed validation/test constituents are excluded. Compare clean recombination and separately unseen modifier/head/both. The **both-unseen** test has 12 classes × 3 component counts = **36 distinct words**, fixed across seeds. Other cohort counts must be computed and asserted by fixture controls before fitting.

Neither the identities nor classes of held-out test constituents are used for fitting, pair construction, augmentation or architecture choices. Construct training pairs **only** by matching the exact training constituent IDs within a minibatch; choose one positive pair per distinct constituent identity with at least two contexts, so no false negatives from same IDs. The contrastive branch never receives test labels or constituent IDs.

The cued and opaque tracks intentionally differ in whether unseen component meaning is identifiable from spelling. Do not treat either as real-world linguistic evidence.

## Frozen models and fitting

- Character/byte TF-IDF (2–5 grams) plus logistic regression, **one deterministic reference fit per track**; no boundary supervision. Different parameter count and data exposure.
- Five neural arms, equal allocated trainable parameter counts, same seeded initial weights per seed:
  1. `global`: mean and max global byte features, zero-pad to four width slots.
  2. `ends`: first and last observed-component means, zero-pad to four slots.
  3. `all`: mean for all observed components, up to four slots.
  4. `all_positive`: as all + correct training-only cross-context component pairs.
  5. `all_shuffled`: as all + intentionally wrong shuffled positive pairs, negative control.
- Embedding for byte IDs 1–256 plus PAD 0, width 32, two residual kernel-3 convolutions, class head `Linear(128,64), GELU, Linear(64,12)`. All neural arms have the same head and parameter count.
- AdamW learning rate 0.003, batch size 64, **20 epochs**, no early stopping or model selection, contrastive temperature 0.2, auxiliary loss weight 0.1, the **same training example order** for every arm/seed.
- Three optimization seeds **11, 23, 37** on each track. Limit to **2 CPU cores and 2 Torch/numerical threads**. No GitHub Actions for heavy training. Use only locally synthetic generator outputs; no original company descriptions, source codebooks or checkpoint/model weights in Git.

The source/protocol commit must be immutable and published on the PR **before** fitting. A fit that fails or times out is recorded and never counted as completed.

## Measurements and interpretation

Retain a JSON receipt per run with exact git-source SHA-256, fixture SHA-256, seeds, steps, training loss, paired-training-anchor support, CPU threads, task accuracy, proper multiclass log loss and exact denominator per cohort and component count. Preserve all negative outcomes, including the shuffled-positive control and losses worse than uniform `ln(12)`.

Primary comparison: `all` versus `ends` on clean **both-unseen** forms on the **cued** track, and the same comparison on **opaque** forms as a negative control. Secondary comparison: `all_positive` versus `all` (pair-supervision value), relative to LR and global pooling; report each holdout, class-level failure and results by true component count. These are exploratory means across shared fixed synthetic forms; no confidence interval, production promotion or causal LM claim.

**Oracle-boundary qualification:** All neural arms using components are evaluated with their **authored construction boundaries**. These are not available to an ordinary production tokenizer and are deliberately an upper-bound diagnostic on representations. Boundary inference, independent real Swedish validation, external compound teacher and causal next-byte evaluation belong to later experiments.

## Related research (not claims that this exact technique is novel)

- Jenkins, Miletic & Schulte im Walde (EMNLP 2023), _To Split or Not to Split: Composing Compounds in Contextual Vector Spaces_, https://aclanthology.org/2023.emnlp-main.1002/ .
- Ismayilzada et al. (NAACL 2025), _Evaluating Morphological Compositional Generalization in Large Language Models_, https://aclanthology.org/2025.naacl-long.59/ .
- Di Marco & Fraser (EMNLP 2024), _Subword Segmentation in LLMs: Looking at Inflection and Consistency_, https://aclanthology.org/2024.emnlp-main.672/ .
