# EXP052 — Swedish initial-sound candidate channel

Preregistered 2026-12-15 before code or measurement. Base main d2000836963b6296f5faa317db5856544f1451ef; keep EXP051's source and receipt unchanged.

## Research question

Can a separate initial-sound hypothesis channel retrieve spelling variants not supported by EXP051, without overwriting distinct literal forms? Skolverket's spelling teaching reference (https://larportalen.skolverket.se/api/resource/P03WCPLAR148724, sections J-ljudet, Tj-ljudet, Sj-ljudet; consulted 2026-12-15) motivates the initial sound groups below. It explicitly discusses homophones with different meanings. No publisher corpus, pronunciation dictionary, or complete IPA model is used.

Add a new opt-in key builder composing the *unmodified* EXP051 spelling keys with a single lower-priority initial-sound key. Restrict its inputs to Swedish alphabetic forms of at least three characters. Ordered prefix groups: SJ = stj/skj/sch/sj or sk before e/i/y/ä/ö; TJ = tj/kj or k before those vowels; J = dj/gj/hj/lj/j or g before those vowels. Keep the remaining characters verbatim, separate group marker from suffix, retain the rewrite source in trace, use heuristic priority 30. Initial digraphs outrank single-letter rules. Do not equate SJ and TJ; leave loans such as ch, noninitial sound correspondences, vowel quantities, stress, dialects, and unsupported identifiers outside this newly added key. The key is a **coarse hypothesis**, not phoneme transcription or proof of acoustic equivalence. No automatic heuristic acceptance or default change.

## Evaluation freeze

Use a fresh hand-authored fixture of previously unevaluated initial-sound query forms, exact Swedish homophone and near-homophone collisions, unknown ambiguous forms, identifier/negative controls and unsupported forms. The comparison arms are prior EXP051 unchanged vs EXP052 composed profile on the identical caller vocabulary with no aliases, and unsafe first-match acceptance as a collision control for the latter. Freeze fixture before execution. Measure retrieval hit@1/@3 for labeled variant queries, exact identity preservation, new candidate-bearing negative/ambiguous queries and false trusted acceptance. Report all misses and collision counts. Because rules and challenges were authored together, this is a rule-coverage diagnostic and not independent language generalization. Prior EXP051 misses are not included or retuned. No timing claims, no neural or downstream classifier claims.

## Replay

Run focused local standard-library tests and full row receipt under two CPU affinities (0/1) and PYTHONHASHSEED=0/123, two numerical threads. Preserve byte-identical receipts if observed, source SHA-256/Git blobs, actual failures, and explicit limits.
