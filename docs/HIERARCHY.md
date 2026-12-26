# Hierarchical views (F6)

`src/tokenizer_engine/hierarchy.py`: document → paragraph → sentence
tree over F3/F5 spans. Every node is an exact source span; children
cover all parent content except whitespace separators. `context_of` recovers a node's parent so a
consumer using a sentence never loses its paragraph/document context.
Annotations form an overlapping layer, not a partition.

Which level to consume, and whether chunking helps a downstream task
at all, is the consumer's G-series ablation decision. No chunking
benefit is claimed. Authored fixtures: `tests/test_hierarchy.py`.
