# EXP012 — Hybrid whole-word and constituent BPE/Unigram with byte-exact adaptive routing

**Protocol preregistered before any EXP012 fits or evaluation.** Authored Swedish-inspired synthetic wordforms, not verified Swedish morphology or a causal next-byte model.

## Prior evidence and question
EXP010 showed explicit compound markers were expensive. EXP011 showed marker-free component-only training worsened fertility against whole-word BPE/Unigram, though independent-component encoding with **the same component-trained BPE model** saved 5–6 test tokens on three words. Can *mixing* whole words with component training retain beneficial cross-boundary merges while a fully reversible **same-model** inference router selects a shorter valid token-ID stream?

## Frozen corpus and train budgets
- Unchanged EXP008 fixture: 122 training, 98 validation, 93 test forms. Full word surfaces split-disjoint; 37 synthetic shared lexemes. The word meaning/labels and real Swedish gold are not involved.
- Original reference corpus from EXP011: eight copies of each whole-word training row (fixed source order) plus 37 lexeme lines once = 1,013 logical word entries containing 11,366 original UTF-8 bytes.
- `raw`: leave all eight copies whole; 1,013 training lines.
- `hybrid`: for copy indices 0,2,4,6 preserve the complete training word; for 1,3,5,7 use the fixed EXP008 lexical analyzer and write literal surface components as separate independent training lines. Append the same original 37 lexeme strings once. This preserves **identical original UTF-8 word bytes (11,366)** and the exact 8-copy word identities/weights, but supplies structured segmentation in half the training copies with additional newline/example boundaries. Count this as extra structural supervision, not a pure controlled tokenizer architecture ablation.
- No explicit boundary marker or user-defined symbol in the training text or output token IDs; case, accents, and exact UTF-8 bytes must be preserved.

## Models and frozen choices
- SentencePiece 0.2.1, BPE and Unigram families; requested caps 384 and512; raw vs hybrid = exactly **eight fits**. Same frozen flags as EXP011: identity normalization, no dummy prefix, no whitespace stripping/split, character coverage1, byte_fallback enabled, hard_vocab_limit=False, num_threads=2, no shuffle, no BOS/EOS/PAD. Save actual allocated vocab counts. No test-informed hyperparameter tuning or early model selection.
- Two CPU affinity cores with numerical threads at most two, local fits only.
- For **each fitted model**, evaluate *three deterministic inference routes* on each word: `whole` = ordinary SentencePiece encode(original word); `components` = predict segments using frozen EXP008 lexical analyzer, encode each component independently and concatenate IDs; `adaptive` = choose the stream with **fewer IDs** (ties always choose whole). A single standard SentencePiece decoder must reconstruct the original full word from the chosen ID sequence **alone**: no saved cuts, marker tokens, side channel or model parameter changes. Validate original bytes on *each* candidate stream, not just adaptive.
- For raw-trained models, the adaptive route measures whether segmentation inference helps *without any changed training*. For hybrid-trained models, it measures the combined training+inference effect. Both arms have identical input character exposure but hybrid examples include extra segmentation-derived line separators.
- Adaptive route is a *deterministic minimum-of-two runtime policy*: it is mathematically guaranteed not to exceed the same model's whole-word token count. That tautology is **not** to be claimed as a learned speedup or tokenizer innovation. Measure what genuinely improves vs the separately raw-trained whole-word baseline (primary), as well as added inference cost (two encodings plus segmentation), and record any regressions.

## Frozen measurements and controls
- Eight fits × 191 validation/test forms × three inference routes = **4,584** original per-word observations. Report exact UTF-8 decode and any UNK failures, requested/actual piece counts, bytes/token, mean fertility, token sums and separate category breakdowns (2/3 part, linker, elision, simplex).
- Compare (a) raw-trained whole vs raw-trained adaptive; (b) raw-trained whole vs hybrid-trained adaptive **primary**; (c) hybrid-trained whole vs hybrid adaptive. Pair each word by frozen ID and report gains/losses/ties and tokens. No test-time gold constituent labels and no test-selected hyperparameters.
- Include training line-count, original bytes and source fingerprint, full fit success/failed attempt accounting, exact source/code SHA-256, model binary SHA-256 run fingerprints (binary determinism not assumed), two CPU affinity cores and SentencePiece version.
- Preserve all negative outcomes, including multi-component regression. No trained checkpoints/source publisher text in git; archive exact complete per-word receipt and independent recalculation/auditor.
- Do not compare inference latency without controlled repeated two-core timing; adaptive chooses minimum token counts at cost of two encodings and a lexical analysis and could be slower.

## Stopping
This is synthetic compression/fertility research, **not real Swedish** and **not a causal next-byte bits-per-byte / perplexity / model-quality experiment**. No production promotion even if improvements are established. Next stage: rights-verified real compounds and source-/lemma-disjoint testing, external gold boundaries and mixed text; then matched downstream causal next-byte loss and vocabulary/compute budget.
