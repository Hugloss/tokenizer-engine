# Explicitly reused byte-matching indices

\`tokenizer_engine.byte_matching\` is a standard-library-only **optional** helper for applications that need to find *all* reversible vocabulary byte paths through many UTF-8 strings. It is not a new tokenizer model, a language-aware compound analyzer, a BPE trainer, or a proof that a model understands the resulting pieces.

\`\`\`python
from tokenizer_engine.byte_matching import compile_byte_matcher

vocab = {7: b"a", 8: b"ab", 9: b"b", 10: b"ab"}
matcher = compile_byte_matcher(vocab)             # one explicit up-front cost
print(matcher.token_ids)                         # (7, 8, 9, 10)
print(matcher.match_at(b"ab", 0))                  # ((0, 1), (1, 2), (3, 2))
for word in ("ab", "aba", "ab"):
    graph = matcher.match_lattice(word)           # reuses the same trie
    print(graph.exact_path_count, graph.edges)
\`\`\`

The index retains distinct token IDs even when their byte pieces are identical, preserves numeric token-ID ordering, and exposes immutable \`nodes\`, \`children\` and \`terminals\` instead of maintaining an inaccessible process-global cache. \`match_lattice\` returns the complete outgoing edge list, path count and lookup count; it refuses requests exceeding caller-supplied byte/edge budgets. Callers must store/reuse the \`CompiledByteMatcher\` themselves—there is no unbounded global cache or hidden stale state.

**Offset semantics:** matching edges are byte positions, **not Unicode codepoint indices or grapheme clusters**. Individual token pieces may contain incomplete UTF-8 bytes. The entire input text is encoded without normalization using the existing reversible UTF-8 codec. When mapping a matched gap back to a character boundary, first check against \`encode_utf8(text).codepoint_byte_offsets\`; never treat an arbitrary byte offset as a safe word split.

**Integration with EXP013:** for the finite-state experimental forward algorithm, use the graph fields to construct the existing \`experiments/finite_state_byte_dp/forward.ByteMatchLattice\` (same six fields and deterministic semantics). The original EXP013 method remains frozen for replay and as the independent reference. The trie is not wired into a transformer, SentencePiece, or a decoder by default.

**When to use it:** large, relatively stable caller-supplied vocabularies that are consulted repeatedly for many inputs. EXP015 measures a reuse benefit at 256–8,192 *fictional* token IDs, but a slight negative at eight IDs. It explicitly measures one-time compilation cost and does not establish a general break-even on other CPUs or real learned vocabularies. See [EXP015 full results](../experiments/compiled_byte_matching/RESULTS_015.md) and its archived raw paired timings for details.
