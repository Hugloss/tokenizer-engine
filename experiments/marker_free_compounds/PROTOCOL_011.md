# EXP011 — Marker-free compositional subword tokenization

**Preregistered prior to any EXP011 model fit or held-out evaluation.** This is a true BPE/Unigram token-fertility experiment on an **authored synthetic** Swedish-style compound fixture, not a causal next-byte bits-per-byte (BPB) or language-model quality evaluation.

## Question
EXP010 added explicit `<|cmp|>` boundary markers and increased BPE/Unigram token usage in every comparison. Can **marker-free** composition improve held-out token efficiency by learning word pieces from independently segmented constituent surfaces, then concatenating their predicted token IDs for an unseen compound?

## Frozen sources
- EXP008 unchanged fixture: 122 train, 98 validation, 93 test forms. Deterministic 37-lexeme, synthetic weighted vocabulary. All word surfaces are disjoint between splits, but individual stems appear in multiple splits (recombination task, not lemma-disjoint generalization).
- Both arms start with the same **ordered** original training corpus: eight copies of each full training word, plus each of the 37 synthetic lexeme strings once. Original sentence sequence, training word counts, bytes, original lexicon and test forms match.
- `raw`: train on the complete unmodified word strings, one per line.
- `components`: presegment each training word via the frozen EXP008 lexical analyzer; write its **literal surface pieces** as independent training lines, in order; one line per predicted piece (without separators), retaining all original word characters and bytes in the file aside from additional newlines. Unsplit words remain single lines. This *uses lexicon-derived structure* and changes effective SentencePiece training-example count; document this extra signal. No gold test boundary labels or oracle construction boundaries anywhere.
- At test: raw model encodes the whole word; component-trained model predicts the same EXP008 lexical surface decomposition using *word form alone*, independently encodes each piece, concatenates **only token IDs**, and decodes that single ID stream. Test `model.decode(concatenated_ids)` must equal the original word and UTF-8 bytes with **no stored boundary positions, no user-defined boundary symbols, no side channels, no special decoder fixes**.
- Refuse inputs containing newlines or the EXP010 reserved marker in this controlled experiment; keep original case, accents, and byte fallback.

## Frozen models and budgets
- Two families `bpe` and `unigram`; two **requested** cap values 384, 512; two training/inference modes `raw` and `components` = exactly 8 SentencePiece fits. Actual allocated piece counts may be < requested cap and must be reported; no claim of equal model capacity unless verified.
- Trainer flags identical to EXP010: SentencePiece 0.2.1, normalization identity, add_dummy_prefix=False, remove_extra_whitespaces=False, split_by_whitespace=False, character_coverage=1.0, byte_fallback=True, hard_vocab_limit=False, num_threads=2, input_sentence_size=0, shuffle_input_sentence=False, bos_id/eos_id/pad_id=-1, unk_id=0; **no** user-defined symbols or compound marker. No hyperparameter search, checkpoint selection or test-informed retuning.
- Exactly two CPU affinity cores and 2 numeric threads. Fit each arm once and archive all 8 fit receipts. No hosted Actions.

## Evaluation
- Per-word **whole-stream** decode and UTF-8 equality (strict), token count, any UNK tokens, predicted number of components, number of original bytes. Record exact denominator and all raw/aware per-word token counts on 98 validation and 93 test examples per fit.
- Compare paired total test tokens, mean token fertility, per construction category, positive/negative/tie word-level counts, token distribution, bytes per token, actual trained vocab size and training-line count. Marker-free means **zero explicit separator token cost**, but segmented training lines are additional model-side structure and must be reported.
- Run a separately reported diagnostic `same_model_raw`: after training a component model, also encode each entire word *without* segmentation using that **same model**, measuring what independent component inference itself changes relative to ordinary encoding. This requires no extra fits, and prevents attributing a training effect to inference segmentation. Require equal model/vocab for that within-model comparison.
- A separate optional safe fallback may select fewer tokens between a whole-word and independently encoded piece route from the *same* component-trained model; if implemented, record both encode attempts, whether fallback was used, and distinguish efficiency from semantics. Do not silently cherry-pick test results or claim the fallback is a learned tokenizer.
- Preserve all regressions; no causal BPB, real Swedish gold, word-meaning preservation or language-model quality claims.

## Evidence/replay
- Freeze protocol, source and test controls on GitHub before model fitting; record exact source SHA-256, source commit, Python/SentencePiece runtime, 2 core affinity, parameters and per-run training text SHA, model SHA, realized vocab, train file bytes and extra newline/line structure.
- Retain all original per-row JSON observations (successes and errors); independent auditor checks all reconciling counts, group metrics, source identity and strict reconstruction; archive portable evidence but no model weights or publisher corpora.
- If the ID-stream decoder fails for any case, record failure and do not claim a positive result; do not revise the frozen protocol mid-study.
- Next gate is real, rights-cleared Swedish corpus, controlled lemma/source-disjoint splits, matched-vocab BPE/Unigram and a **causal bits per original UTF-8 byte** downstream model test. Token count alone is not quality.
