# EXP016 amendment 01 — Share byte offsets during snapshot verification

Frozen **after** the original 9-round timing receipt, **before** changing snapshot verification implementation. The original source and timing are preserved unchanged as the *pre-optimization* arm; this is a new post-hoc performance improvement.

The initial snapshot implementation calls `CompoundAnalysis.verify_round_trip()` for each of up to 16 lexical hypotheses. That method re-encodes input prefixes repeatedly to check UTF-8 spans. This work is avoidable because the source word is unchanged and all analyses share the same codepoint→UTF-8 byte-offset map.

Change only `prepare_compound` validation to derive the byte-offset map once, then validate each hypothesis's exact codepoint contiguity, source surface, byte start/end boundaries and coverage with that map. Preserve strict surrogate rejection, safe fallback checks and all existing `CompoundDecision` semantics. Do not modify the source `CompoundTokenizer` itself or frozen synthetic word fixtures.

Rerun all previously committed tests and 9 paired local timing rounds using a new receipt filename. Compare pre/post medians, input hashes, source identity limitations, equal analyses/safe decisions, CPU-affinity and negatives. The prior 1.6067× result is not to be overwritten. No model quality or real Swedish claim.
