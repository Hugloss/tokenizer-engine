# WSD003-L — Lookup reuse microbenchmark (preregistered before timing)

**State at freeze:** benchmark design only, no timing result or speedup claim. This is separate from semantic accuracy/WSD and uses only deterministic fictional strings.

## Frozen comparison
- Build an immutable `SenseLexicon` containing exactly **1,500** fictional senses and one surface per sense, with **no** synonyms, third-party corpus text or expansion templates. Lexemes `w0000` … `w1499` and IDs `toy.0000` … `toy.1499`; provenance `WSD003:synthetic-benchmark`.
- Generate **10,000** queries using `random.Random(12033)`: three hits then one miss in each four-query block. Hits select uniformly from the 1,500 words. Misses use absent `z*` forms.
- Compare (A) public `lexicon.lookup(surface)` using the single precomputed form index, against (B) a transparent `for form in forms` scan with a **separately precomputed** `by_id` mapping for equality. The scan receives the lookup map for free; building this map is not timed, making the comparison conservative in its favor.
- Confirm exact equality of per-query sense identities on **all 10,000 queries before timing**.
- Time the lexicon build once (including validation, index construction, manifest hashing); time **five paired repetitions** of all 10k lookups for each arm, alternating arm order to reduce order effects. Exactly two CPU cores (0,1), standard-library-only, one process, fixed query sequence and Python runtime. Report all ten timings plus medians, total matching count/checksum, approximate amortized break-even query count. Do not mix in disk access, network or model inference.
- No second corpus size or threshold selected after observing results; any failed or negative result must remain recorded. Do not infer cross-language/tokenizer/production improvements.
- Add a separate component benchmark entry even though only one reusable lookup primitive is optimized. Preserve untouched WSD001/2 and compound PRs.

## Expected output
`benchmark_lookup.py --output /some/new/file.json` refuses to overwrite an existing receipt and writes deterministic identities plus measured times; `test_benchmark.py` checks generator/input parity and basic schema without asserting a minimum speedup. `LOOKUP_RESULTS_WSD003.md` records observed outcomes including build cost and limitations. No official fitting or performance claim until independently run.
