# EXP008 — Reversible compound lattice, linking elements, and compositional generalization

**Protocol frozen before any EXP008 fit/evaluation.** This is an engineering experiment on **authored, Swedish-inspired compounds**, not verified corpus-gold Swedish morphology or a generative-language-model comparison.

## Question
The EXP005–EXP007 discriminative experiments use oracle or synthetic learned boundaries and show that errors matter. Can a reusable, **parameter-free** dictionary-driven segmentation lattice find previously unseen compound combinations with linking morphology (-s- and final-e elision + -s-), preserve the exact original bytes, expose multiple alternatives, and avoid unnecessary splitting of known simplex words?

## Library changes
- A **standard-library-only**, task-neutral `tokenizer_engine.compounds` module, no PyTorch imports, downloads, lexicon contents, classification labels or Swedish corpora bundled. Caller provides a dictionary of positive finite **frequency weights**; does not embed publisher originals. Guard lexicon validation, empty inputs, huge input/beam limits.
- A prefix-trie lattice of all lexicon wordforms and optionally nonfinal morphological transitions `stem+s`, `stem+e`, `stem[:-1]+s` for eligible e-ending stems. Score alternative segmentations additively using log1p(freq), fixed split/link/edit penalties; compare entire-word no-split or safe whole-word fallback; preserve *every Unicode codepoint* and original UTF-8 bytes.
- Separate reconstructed **surface pieces** (including any linker on the left) from lexeme identities and transformation metadata; report codepoint and UTF-8 byte offsets, n-best ambiguity and conservative abstention. Do not equate morphological decompounding with a complete generative tokenizer.
- Controls for exact additive dynamic programming n-best versus exhaustive enumeration on tiny vocabulary, Unicode accents, NUL, malformed frequencies, inconsistent tokens, input limits and deterministic ties. No normalization or case folding that can corrupt source-byte offsets.
- No changes to the previously merged EXP005–EXP007 experiments or source.

## Frozen comparison
- Author independent fixture source prior to running evaluations: lexicon consisting only of atomic stems plus separate known whole-word controls; synthetic compound words built by held-out *recombinations* absent as complete words in the lexicon. Example categories: concatenation, nonfinal `-s-`, final-`e` deletion followed by `-s-`, and three-part compounds. Include unsegmented controls and ambiguity traps; every fixture row carries exact surface spans, underlying lexemes, and source ID.
- Compare (a) no-split, (b) longest-prefix **exact lexical greedy**, (c) full DP with exact lexemes only, (d) DP + `s` linker, (e) DP + `s` and e-deletion+s. Same weighted lexicon, maximum 4 components and identical scoring; only transitions differ. Optional `e` linker is a separate ablation, **not** silently admitted.
- Measure exact surface boundary accuracy, precise underlying lexeme identity accuracy, macro boundary precision/recall/F1, exact UTF-8 round trips, out-of-vocabulary complete-word coverage, false-positive split rates on known single words, abstentions, per category, paired gain/loss counts, and deterministic timing/operation counts as *instrumentation*, not speedup claims.
- Claim improvement only on this frozen fixture, and retain every failure and negative result. At least one hand-authored lexical ambiguity and longer word must be included. The greedy baseline must not see the gold split count; DP arms must not use test-specific transforms.
- Run locally with **exactly two CPU-affinity cores**, all numerical threads limited to two, no expensive hosted actions. Use deterministic synthetic corpus and archive full per-row receipts, code/fixture SHA-256, Python/platform, parameters and negative controls. Publish source commit before evaluation and preserve all results.

## Real-language and generative evaluation gates
- Inspect prospective external resources first: [Språkbanken stats field explanation](https://sprakbanken.se/en/faq/what-do-the-corpus-statistic-files-contain) (CC BY 4.0, automatic compound analyses, not reviewed gold); [Sparv SALDO compound analysis](https://spraakbanken.gu.se/sparv/user-manual/available-analyses/) (weak teacher); [L3viathan Swedish corpus annotation manual](https://github.com/L3viathan/compound-splitter/blob/master/annotation_manual.md) (manual candidate annotations with `+`, `|`, parentheses, but no clear root licensing provenance). Do not reproduce the corpus or claim data rights without confirming.
- Later separate evaluation: third-party Swedish gold segmentation with source/lemma-disjoint testing, then matched vocabulary-budget BPE/Unigram with compound-aware pretokenization and separately causal next-byte bits-per-byte (BPB), byte/token fertility and reversibility. Neither BPE nor true causal LM quality is tested in EXP008.

## Stop
Freeze all scoring defaults **before** touching test outputs. Distinguish algorithmic mathematical correctness, authored-fixture gains, and any unverified real-world performance. A valid negative result is an outcome.
