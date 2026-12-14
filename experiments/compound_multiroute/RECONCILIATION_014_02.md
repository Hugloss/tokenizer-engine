# EXP014 post-hoc correction 02 — Resolve EXP012 raw-routing discrepancy

**2026-12-14; this is a later audit of immutable earlier experimental receipts**, not a revision of preregistered EXP014 training, tests or timing. EXP017 [pre-implementation protocol](../compound_workflow/PROTOCOL_017.md) froze this corrective scope before the integration tests and edits.

The original EXP014 prose stated that EXP012 raw BPE512 adaptive produced 196 tokens while EXP014 measured 194. The cited EXP012 **archived source-bound receipt**, however, records **194** for that same condition. This was an erroneous hand-transcribed EXP012 decomposition table and explanatory sentence, **not an observed algorithmic or training difference**.

Receipt evidence verified:
- Original `experiments/hybrid_compounds/receipt_012.packed.json.xz` packed XZ SHA-256 `0c60508f6c1f06aa5e11fd70f0e9feece4d70edd5b1039a65b4367c420d1c572`, Git blob `5a5eb213ccf9d5c1d65fb6514ee16b00dd20c063`.
- Lossless reconstructed EXP012 4,584-row JSON: original SHA-256 `9bce600c2e23f77785f7ddeba0708fc9acb906117ee41be32587ff243c1d54ad`, **1,380,384 UTF-8 bytes** (earlier narrative byte count was also wrong; original bytes unchanged).
- Original raw training text SHA-256: `d2551cc21d1345bf7fdab57f73ef38fc382ede334be322b094f7c3a46e076f30`, equal for EXP012 and the separately replayed EXP014 raw corpus.
- Comparisons: 191 validation/test forms × four BPE/Unigram family-cap arms = **764 paired model-form observations**; per-word raw-whole and raw-adaptive counts agree in all 764, not just aggregate sums.
- Frozen held-out test totals (raw-whole/raw-adaptive/hybrid-whole/hybrid-adaptive): BPE384 **215/211/222/218**, BPE512 **198/194/194/191**, Unigram384 and512 **338/338/336/336** (Unigram realized vocabulary differs by training arm).
- **BPE512 primary result 198→191 (−3.54%) remains unchanged**; EXP014 top-8 cannot be credited with the earlier alleged two-token discrepancy. EXP014 top-8 adds zero tokens saved over top-1 in all four fits, so the negative multi-analysis result remains.

The EXP012 source-bound audit and public `route_decomposition()` have already been merged as [PR #13](https://github.com/Hugloss/tokenizer-engine/pull/13), commit `bf46348b9677227404b20001365a82e73ef44a80`. This amendment merely corrects the later EXP014 prose; it does not overwrite or refit experiment models or historical output. EXP014's own **clean-branch model replay** and real Swedish external gold remain unverified, independently of this successful archived-receipt reconciliation.
