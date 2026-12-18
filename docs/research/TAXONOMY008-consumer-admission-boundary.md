# TAXONOMY008 — Consumer admission boundary
2026-12-18. Cross-PR review; no runtime changes or tests.
Reviewed data-index #450 at 1c51040071ad4bf65b824c9fe6230ad3f82bb2d2, data-acquisition #565 at 54a2998bc29041b82c7accaf7e358d70466d2d82 and tokenizer-engine #121 at 79d6f093bf5d27f5ba3a66defc4307c4d1ce9090. All open and mergeable at review. Index diff adds 14 discovery references TOK-D040–053; PR description corrected from seven to fourteen. No catalog changes in this review.

## Boundary finding
Acquisition owner's source-code post-review documents tokenization_preflight limited to TOK-D001 and TOK-D028; new discovery references have no selected artifacts. This is owner-reported code evidence, not independently executed or inspected source code in this cycle. Do not broaden allowlists or implement an alternative downloader in tokenizer-engine. A discovery ID is not a selected artifact, a preflight result is not authorization, and a receipt is not training admission.

## Three distinct handoffs
1. Collect: data-index owns canonical identity, rights metadata and selection; data-acquisition owns authorized original-byte retrieval and receipt.
2. Handle: domain consumer validates local original against receipt, independently checks task admission, parses source-specific semantics, records derived lineage and quality. Shared contracts only after demonstrated reuse; ml-data-engine is not a runtime dependency.
3. Use: tokenizer consumes admitted lexical evidence through existing caller-owned lexicon and semantic interfaces; no source URLs, network, acquisition credentials or classification rules in core. Classification-engine owns XBRL classification interpretation. EvalShot independently freezes and scores held-out tasks.

## Negative acceptance cases (proposed)
Reject discovery-only ID as acquisition selection; reject unmerged index pin; reject mismatched original digest; reject receipt without task-specific rights; reject software/standard as lexical corpus; reject copied assertions as independent evidence; reject evaluation-only examples as training evidence. Default codec must work with no evidence. Preserve unknown, ambiguous and unsupported inputs explicitly. No source-specific acquisition logic in consumer.

Next: inspect actual tokenizer public APIs at exact revision; select one rights-reviewed artifact through canonical owner before acquisition. No merge, data retrieval, code execution or accuracy claim in this review.
