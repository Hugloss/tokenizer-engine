# EXP011 identity — two independent studies with the same historical number

**Recorded 2026-12-14, after both studies were independently preregistered. No source/results rewritten.**

Concurrent repository work independently assigned the number **EXP011** to two *different* frozen experiments:

| Stable identity | Directory | PR | Protocol frozen at | Question |
|---|---|---|---|---|
| `exp011-causal-byte-accounting` | `experiments/causal_byte_accounting/` | [#10](https://github.com/Hugloss/tokenizer-engine/pull/10) | `e2f8dc3e12d37f672b6e93a633bf0dc3e0ed2c55` | Are causal token-path BPB and exact decoded byte-string BPB equivalent? |
| `exp011-marker-free-compounds` | `experiments/marker_free_compounds/` | [#11](https://github.com/Hugloss/tokenizer-engine/pull/11) | `8fa8879d2fb7ebb4ac61f86fb5f481741d134813` | Does component-only SentencePiece training reduce token fertility without boundary markers? |

The marker-free study [#11](https://github.com/Hugloss/tokenizer-engine/pull/11) is merged at `3b1185a3686962f2d9fb51f8c69550516e8d710e`, while the independent causal-byte-accounting PR #10 was already open. Both can coexist without touching the other's implementation or frozen receipts. Different study owners, evidence levels and numerical metrics must never be merged into one EXP011 aggregate.

**Naming decision:** Preserve both immutable original protocol IDs, receipts, hashes and paths, but disambiguate by *experiment slug + directory + exact frozen commit/PR* in subsequent references. New studies should allocate unique globally reserved IDs/slug identifiers before preregistration. The earlier EXP008 and EXP010 numbering collisions deserve the same index correction, not retroactive experiment renaming.

**Scientific boundary:** The marker-free result is a *negative synthetic token-count result after actual SentencePiece fitting*; the causal-byte-accounting result is a *positive mathematical measurement identity on fixed toy distributions* with **zero trained models**. Neither alone demonstrates better generative AI tokenization.
