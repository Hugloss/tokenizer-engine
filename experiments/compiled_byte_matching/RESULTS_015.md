# EXP015 — Exact byte-lattice reuse across repeated text inputs

**Status: completed, locally verified component optimization; no tokenizer model trained or promoted.** Preregistered on the EXP015 PR before implementation and timing at commit \`852d33c559c3fca4f2f9059275756a8b07816d7c\`. The source and test/benchmark implementations were frozen at commit \`6495385936b70a10346fc47ce9b56674011981fd\` before the nine paired timing runs. This study does **not** rewrite the frozen EXP013 implementation or any EXP005–014 results.

## Reusable method

\`tokenizer_engine.byte_matching.compile_byte_matcher(vocabulary)\` compiles an immutable byte prefix trie **once**. The resulting \`CompiledByteMatcher\` publicly exposes the sorted token IDs, exact byte pieces, node transitions, terminal token indices, total piece bytes and transition count. Its \`match_at(data, pos)\` exposes individual matches; \`match_lattice(text)\` returns all outgoing byte edges, exact full-string tokenization-path count, edge count and transition-check count. There is no global hidden cache, no model-fitting, no normalization, no language semantics and no third-party dependency.

The frozen EXP013 baseline \`experiments/finite_state_byte_dp/forward.compile_byte_lattice\` tests each vocabulary item at each byte position. EXP015 does **not** replace it; the new method is opt-in. The benchmark checks that the two produce identical targets, sorted IDs, pieces, **all edges**, edge counts and exact path counts before any timing. A separate 15-length finite-state test checks exactly equal likelihoods and state-edge counts through the existing scorer.

## Controlled paired timing (exactly two CPU cores)

**Python 3.13.5, CPU affinity \`[0,1]\`, \`PYTHONHASHSEED=0\`, one process, fixed fictional generator seed 15015.** Each arm has 64 previously generated 24–72 UTF-8 byte inputs. Nine alternating, interleaved timing pairs per arm; medians exclude trie construction for the reused matcher but include all former per-word ID sorting/validation in the original API. Compiler build cost is reported separately. Neither GPU nor hosted Actions was used.

| Vocab IDs | Baseline scan, 64 words | Trie reuse, 64 words | Reuse speedup | Compile once | Reuse + compile for first 64 words | Estimated break-even |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **8** | 2.341 ms | 2.359 ms | **0.992× (regression)** | 0.060 ms | 2.418 ms | **No break-even observed** |
| **256** | 52.635 ms | 3.864 ms | **13.620×** | 1.101 ms | 4.965 ms | 2 words |
| **2,048** | 456.529 ms | 5.583 ms | **81.768×** | 9.885 ms | 15.468 ms | 2 words |
| **8,192** | 1,857.635 ms | 8.554 ms | **217.156×** | 52.113 ms | 60.667 ms | 2 words |

These are **component-lattice construction** speedups under one synthetic vocabulary distribution, not total generative-tokenizer or finite-state inference speedups. Trie build time and memory overhead matter for one-off inputs and large vocabularies; full peak memory was not measured. The break-even estimate is from medians and is not a separately timed one/two-word experiment. Within-model exact probabilities are unchanged; no BPB improvement is claimed.

### Negative and limiting results preserved

- **Eight tokens:** scanning is about 0.8% faster than the trie method before the 0.06-ms compiler cost. **Do not force trie use** for tiny vocabularies based on these results.
- An early new receipt-corruption test modified a nonmedian timing value; the first auditor only recomputed medians, so the change went undetected. Corrected the auditor to pin independent SHA-256 digests of **all 36 original pairs** and added a negative-control test. The next local replay passed. The original measurements themselves were not changed.
- An attempted simultaneous discovery of two experiment directories initially imported a same-named \`test_audit\` module from the wrong directory. The corrected verification uses **separate processes and explicit import-path order**, not a claim that one combined discovery run passed.
- The 8,192-piece work is a fictional byte vocabulary, not real BPE/Unigram with learned token probabilities. Caching avoids repeated validation and sorting as well as \`startswith\` scans; the total improvement cannot be attributed solely to trie transitions.

## Reproducibility and qualification

- Original full raw JSON receipt: **7,936 bytes**, SHA-256 \`136cb87e01b14df527e6fe146ebb68adcd8c39e328823f50052ee11b48b59b17\`.
- Lossless committed XZ archive: [receipt_015.json.xz](receipt_015.json.xz), **1,980 bytes**, SHA-256 \`fcec6a1bb4615d6797316d44a58808be4cf45d7b157b2866e9f3fbe8ad00e8d6\`.
- 4 vocabulary arms × 64 words = **256 complete lattice comparisons**; 4 × 9 = **36 raw paired timings**. Includes work-count and exact path-count sums, all source SHA-256s, Python version, CPU affinity and frozen commit.
- [Independent no-fitting auditor](audit.py) checks compressed/raw digests, frozen source bytes, rederived fixture/graph identities, exact edges/path counts and **every raw timing pair's digest**, median/speedup arithmetic and negative-result status. [Seven corruption controls](test_audit.py) reject modified times, wrong indices, wrong sources and invalid conclusions.
- **21/21 new EXP015 local tests and 23/23 existing EXP013 tests passed under each of \`PYTHONHASHSEED=0\` and \`123\`, exactly two CPU cores, zero failures or skips**. Combined total **44 passing methods per seed**, 88 method-run successes; this is not full repository qualification. Confirm exact source Git blobs before comparing results. No GitHub Actions run.

Local reproduction from repository root:

\`\`\`bash
# Optional compiled module requires only standard-library dependencies.
# Important: discover each experiment separately to avoid generic module-name collisions.
PYTHONHASHSEED=0 PYTHONPATH=src:experiments/compiled_byte_matching:experiments/finite_state_byte_dp:experiments/causal_byte_accounting \
  taskset -c 0,1 python -m unittest discover -s experiments/compiled_byte_matching -p 'test_*.py' -v
PYTHONHASHSEED=0 PYTHONPATH=src:experiments/finite_state_byte_dp:experiments/causal_byte_accounting \
  taskset -c 0,1 python -m unittest discover -s experiments/finite_state_byte_dp -p 'test_*.py' -v
PYTHONHASHSEED=0 PYTHONPATH=src:experiments/compiled_byte_matching:experiments/finite_state_byte_dp \
  taskset -c 0,1 python experiments/compiled_byte_matching/audit.py

# For a NEW timing receipt, choose a new output path and preserve original evidence:
PYTHONHASHSEED=0 PYTHONPATH=src:experiments/compiled_byte_matching:experiments/finite_state_byte_dp \
  taskset -c 0,1 python experiments/compiled_byte_matching/benchmark.py \
    --source-commit 6495385936b70a10346fc47ce9b56674011981fd \
    --output /tmp/exp015-new.json
\`\`\`

**Interpretation:** on this CPU and these synthetic workloads, explicit reuse removes an expensive per-word scan as vocabulary size grows while retaining exact semantics. This is a practical measured optimization **with a documented small-vocabulary regression**, not a statement that Swedish compounds are better tokenized. No experiment’s original source/receipts were overwritten.
