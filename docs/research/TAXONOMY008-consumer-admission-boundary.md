# TAXONOMY008 — Consumer admission boundary
2026-12-18. Cross-PR review; no runtime changes or tests.
The reviewed index proposal added discovery references without selecting
artifacts. The acquisition owner reported limited metadata preflight
coverage. This review did not independently test that implementation.

Follow the [ownership handoff](TAXONOMY006-ownership-handoff.md). Keep
the exact private review pins with the source owners. Do not expand
preflight coverage in the tokenizer. A consumer must independently
check admission, preserve derived lineage and keep credentials out of core.

## Negative acceptance cases (proposed)
Reject discovery-only ID as acquisition selection; reject unmerged index pin; reject mismatched original digest; reject receipt without task-specific rights; reject software/standard as lexical corpus; reject copied assertions as independent evidence; reject evaluation-only examples as training evidence. Default codec must work with no evidence. Preserve unknown, ambiguous and unsupported inputs explicitly. No source-specific acquisition logic in consumer.

Next: inspect actual tokenizer public APIs at exact revision; select one rights-reviewed artifact through canonical owner before acquisition. No merge, data retrieval, code execution or accuracy claim in this review.
