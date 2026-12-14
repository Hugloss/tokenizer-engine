# EXP010 — Matched-cap SentencePiece BPE/Unigram for unseen compounds

**Preregistered before any model fits.** Source owner: `tokenizer-engine`, experimental optional SentencePiece dependency only (not the package root). This studies **token fertility and reversibility**, not semantics, perplexity or causal LM improvements.

## Rationale
EXP008's reversible lexical compound analyzer handles linking forms; EXP009 exposes ambiguous whole-vs-compound decisions. Neither has tested actual subword-token sequence length against BPE or Unigram at matched vocabulary budgets. EXP010 builds a reproducible bridge, with explicit boundary-marker cost rather than silently using oracle boundaries at test.

## Fixed inputs
- Use unchanged EXP008 authored fixture (`experiments/compound_lattice/fixture.py`) with **122 train / 98 validation / 93 test** unique forms and a 37-item fixed synthetic weighted lexicon. No held-out wordform may occur in train. No Swedish publisher text, model checkpoints or private corpus imported.
- Compound-aware presegmentation is computed by **existing `CompoundTokenizer.analyze(word)[0]`** using the fixed external lexicon and scoring. It may inspect the entire test input **wordform only**, never its authored gold boundaries or labels. The raw subword baseline receives the same original wordforms and the same additional 37 lexeme strings as training-only lines. Both use identical raw lexical information; only aware mode inserts **an explicit marker**.
- At training: provide all training words in stable order (8 copies each to make word counts visible) plus each synthetic lexicon stem once. Raw mode sees unmodified wordforms; aware mode inserts the literal marker `<|cmp|>` between the exact surface pieces. Training and evaluation text **must not contain that marker originally**; reject if it does. No boundary marker for unsplit or unknown words.
- At inference: unsegmented baseline encodes original word; compound-aware model encodes the word with predicted marker insertions; **never test-time gold segment boundaries**. Marker is a user-defined SentencePiece symbol, consumes one output token per inserted marker and thus counts toward fertility. Decode IDs, remove marker, and check exact original Unicode/UTF-8 round trip. Record unknown-byte fallback coverage.

## Frozen models and budgets
- Two SentencePiece subword families: `bpe` and `unigram`.
- Two **requested vocabulary caps**: `384` and `512`. Report *actual allocated piece count* because hard-vocab-limit is disabled; do not call comparisons parameter matched if actual budgets differ.
- Both policies × both families × both budgets = **8 fits**. Frozen settings: SentencePiece 0.2.1, `normalization_rule_name='identity'`, `add_dummy_prefix=False`, `remove_extra_whitespaces=False`, `split_by_whitespace=False`, `character_coverage=1.0`, `byte_fallback=True`, `hard_vocab_limit=False`, `num_threads=2`, `input_sentence_size=0`, `shuffle_input_sentence=False`, `bos_id=-1`, `eos_id=-1`, `pad_id=-1`, `unk_id=0`; user-defined marker only for aware models. No extra hyperparameter search, checkpoint selection or test-informed retuning.
- Train each model on exactly two CPU affinity cores with numerical threads limited to 2. Do not use hosted GitHub Actions for 8 local fits. Training artefacts remain *local and uncommitted*. Record each model's SHA-256, full trainer config, Python and SentencePiece version, timing (descriptive, not speedup).

## Frozen evaluation
- Evaluate every validation/test word with deterministic encode/decode. Record exact round trips, token counts (including boundary marker), marker counts, per-word UTF-8 bytes, vocabulary size and missing/out-of-vocabulary errors. Use the same forms across model variants.
- Primary: paired mean tokens-per-word/fertility difference on test raw versus aware, broken out by two/three-part, linker, elision, simplex and boundary-status groups. Report both signed gains and losses and denominators, and raw-token count distribution; do not select a winner from test.
- Secondary: observed bytes per token, actual lexicon piece budget, and quantiles. Training row count and total *raw* user-string bytes must match; aware-training input will have additional marker characters, which must be recorded as side-information/cost, not treated as free.
- An optional `safe` presegmentation inference using EXP009 `decide().safe` may be reported using the **same frozen compound-aware model** without extra fitting, but never silently interchange raw and safe claims.
- The result is **NOT** a next-byte causal log-loss/BPB experiment, model-pretraining improvement, or evidence that representations preserve word semantics. If compound awareness increases token count once marker overhead is included, preserve the negative result.

## Evidence and stop
- Commit protocol, exact source and tests **before running**. Retain all 8 fit receipts (successes and errors), source/fixture digests, model SHA-256s, original complete per-row outcomes and independent post-hoc auditor; archive without weights.
- Controls for marker collision refusal, UTF-8 accented words, incomplete/mis-matched vocabulary caps, and deterministic replay. No production promotion based on authored Swedish-inspired pseudowords.
- Next: independently licensed Swedish corpus, true dictionary/lemma/source-disjoint splits, matched BPE/Unigram with a genuinely **causal next-byte model** measured in bits per original UTF-8 byte; byte/token count alone is not model quality.
