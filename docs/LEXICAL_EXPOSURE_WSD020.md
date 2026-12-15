# WSD020 — Reuse exact-source focal spelling exposure without private-word exports

The new task-neutral-in-principle **experimental** source index
`experiments.swewic_lexical_exposure.exposure.ExactSurfaceIndex`
accepts an existing immutable parsed `ReadSplit`. It compiles
NFC+casefolded focus-surface membership **once** for original TRAIN and
optionally DEV, then exposes only individual Boolean membership
and an immutable `PairExposure` description for an original parsed
`WiCPair`.

```python
from experiments.swewic_lexical_exposure.exposure import ExactSurfaceIndex

# These caller-provided immutable source records must be acquired under
# their own original publisher rights and source fingerprint checks.
train_index = ExactSurfaceIndex(train_split, required_split="train")
dev_index = ExactSurfaceIndex(dev_split, required_split="dev")

# Original source/read hash remains held by caller; no new source file I/O.
evidence = train_index.describe(original_pair, dev_index=dev_index)
print(evidence.train_exposure)           # both_seen | one_seen | neither_seen
print(evidence.within_pair_same_surface) # exact NFC/casefolded equality
print(evidence.router_both_compatible)
print(evidence.dev_any_seen)             # DEV surface presence only
```

This index stores the original TRAIN vocabulary only **within the local
Python runtime**. Its ordinary Python `_forms` member is not a secure
secret container; do **not** pickle/log/publish the index or train
vocabulary. Public numeric receipts include only original source IDs,
Boolean exposure flags and aggregate model diagnostics, **never
focal strings, per-lexeme hashes or private text**.

The original experiment was preregistered/measured with provisional
label WSD019 and **renumbered WSD020 after** independently merged
[source-gap PR #104](https://github.com/Hugloss/tokenizer-engine/pull/104).
Read [Amendment 01](../experiments/swewic_lexical_exposure/AMENDMENT_WSD020_01.md)
for full source Git and immutable original receipt provenance.

**Interpretation:** Exact normalized original spelling seen in TRAIN
does not establish unseen lexeme, lemma, inflection class, context,
meaning or robust Swedish semantic generalization. The original
WSD014 char-context model excludes the target word from its character
gram features, so the observed +24/27 gain on pairs with different
focus spellings is *correlation*, not a learned focal-spelling model.
No tuned classifier, model accuracy improvement or automatic synonym
substitution is implemented here.

## Final source-bound verification and consumer scope

[Combined no-publisher audit #49482200430](https://github.com/Hugloss/tokenizer-engine/actions/runs/49482200430)
passed **21/21** exact original WSD019/WSD020 alias tests, lexical
exposure source tests **14/14** under both seeded interpreters,
**60/60** strict research-family tests and **585/585**
standard-library package tests, with **80 reviewed studies**.
The original publisher was not reacquired in this verification.

The original full receipt remains fixed at
`f994f5d8be7f5772305ed4ea8288ada9dfb6c90b341cc29fa28a7521ee1d40e7`.
The corresponding source and result should not be relabeled as
a new heldout model gain. A reviewer's source-verified membership
determination can be rederived only by obtaining the original
publisher bytes lawfully. The no-download auditor reconstructs
the arithmetic from preserved source-ID Boolean flags and already
frozen WSD014 decisions, not the membership truth from private words.
