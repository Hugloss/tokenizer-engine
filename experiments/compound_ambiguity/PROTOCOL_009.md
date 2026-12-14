# EXP009 — Adversarial lexical ambiguity, abstention and known-word safety

**Protocol frozen before any EXP009 evaluations.** Source owner: tokenizer-engine; no external word bodies, publisher corpora or classification-domain labels. This intentionally tests ambiguity and deterministic policies, **not real Swedish morphology, semantic tokenization or generative BPB**.

## Problem
EXP008 achieved 93/93 on an authored holdout but contained **only two simplex words in test**. For a known whole lexical form `AB`, both the unsplit form `AB` and the candidate `A+B` can be valid in a dictionary. Wordform and arbitrary frequency weights alone cannot establish semantic intent. Unconditional splitting is therefore risky.

## New task-neutral API (opt-in, backward compatible)
- Add `CompoundDecision` and `CompoundTokenizer.decide(word, top_k=3)` alongside unmodified `analyze(...)`. For every word, retain the highest-scoring candidate(s), but **when the same exact word is in the caller's lexicon and has at least one recognized >1-component analysis**, mark the decision as `ambiguous` and provide an explicit **unsplit safe surface**. The caller must opt in to a split through the existing `analyze` API if context disambiguates it.
- A known-whole-vs-compound conflict is a *structural ambiguity*, not a probabilistic uncertainty estimate; neither a high lexeme-frequency ratio nor test-label information may suppress the abstention.
- For words without such a conflict, the safe surface follows the prior top-1 analysis. Preserve exact Unicode and UTF-8 bytes and never modify the original component ranking. A missing lexical analysis remains an `unknown`, not a semantic assertion.
- Implement evidence of the conflicting whole-word analysis even when it is below the top-k ranking; never silently drop it due to a truncated candidate list. Keep the existing root import standard-library-only. Reject invalid top_k as before.

## Preregistered authored stress fixture
- Build a deterministic and disjoint two-group fixture from 12 independently authored **fictional** left pseudostems and 12 right pseudostems, split by stable hash. Include complete lexical forms for **all** concatenations, with low whole-form weight and much higher constituent weights to provoke splitting under the unchanged scoring. Exactly 144 forms, one exact observable string per (left,right) pair.
- Assign a *contextual intent annotation* to each form by a fixed, label-blind split rule (e.g. even pair parity = simplex intent, odd = compound intent). This intent is **not visible in the word surface**; the exact same wordform construction may legitimately receive either status. Neither model receives intent labels at inference.
- Include 144 additional productive linking-word forms **absent** from the full-word lexicon; stable synthetic `-s-` linking with exact left+right surfaces, to check that conservative abstention need not block novel compounds.
- Add 12 known whole-only controls and 12 unmatched unknowns. Keep real human Swedish words out of this fixture and do not call fictional intents "gold morphology."
- Exact counts and source IDs frozen before evaluation; protect against overlap across groups and duplicate words. Author group sizes based on labels, assert before evaluation.

## Frozen comparison
- Baseline = existing EXP008 `analyze(word)[0]` best score.
- Conservative = new `decide(word)` safe output, and separate abstention flag. Same fixed lexical weights and existing DP scoring, no refitting or test-informed hyperparameter search.
- Report by intent group: split false positives on synthetic intended-simplex forms, correct splits on intended-compound forms, exact boundary match, abstentions, all UTF8 round trips, and any split recall regression. Report *selective* accuracy on nonabstained forms separately from overall coverage, not as 100% accuracy for all words. Report alternative candidate inclusion and reasons for abstention.
- Preserve all negative results; on surfaces deliberately absent of semantics, the conservative policy should lose recall on *known* intended-compound words. This is an expected tradeoff, not a bug. No claim that purely lexical evidence can recover arbitrary hidden intent.
- Exactly two CPU cores/affinity, no hosted training or speedup claims; frozen source commit prior to evaluation, original per-word JSON receipt and an independent audit.

## Stopping
This is an engineering safety/control study. Even success does not warrant production or Swedish/generative promotion. Next qualified real-data study must acquire rights-verified Swedish annotated compounds and compare segmentation and byte-fertility against matched BPE/Unigram and a causal next-byte model.
