# EXP018 amendment 03 — Explore density-triggered lexical tie-key caching

This is **post-hoc exploratory** and **not preregistered before the first EXP018 timings**. It follows amendment-02's negative typical-corpus and positive adversarial behavior. Preserve all earlier receipts, including locally retained `tokenizer_exp018_receipt_3.json`, SHA-256 `6d72148a4cfc5e3b4478d9113657256e932541bfefefa339262fd089d43029e0`, and the A-vs-B nine-pair receipt `exp018_compare_A_B.json`, SHA-256 `08378c7f757420a7abf863ef7b5f4a617d26fe0d9f7e3231547abf9ddce07ac5`.

The direct same-session A (recompute tie-key while sorting) vs B (carry immutable tie-key alongside each path) comparison observed:
- On 313 ordinary authored forms with 1–5 lexical edges per word, A median **6.992431 ms** vs B **7.468695 ms**; B **6.8% slower**.
- On 150 repeated rankings of a 44-character synthetic ambiguous word with **79 lexical edges**, A **614.611409 ms** vs B **192.274171 ms**; B **3.1965× faster**.

Hypothesis: select method **once per compiled lattice**, using a fixed, openly post-hoc heuristic **`edge_count >= 16`** for cached tie-key mode, and direct-on-sort recomputation below this. No model learning, no tuning threshold on held-out Swedish. This could preserve low-density performance and accelerate highly ambiguous inputs, but generalization from two density regimes is unproven.

Implementation may expose the selected strategy on a new result/metadata field or public method so it is not hidden; caller must be able to override mode for experiments. Exact quantized integer score and deterministic lexical tie ordering must remain identical in both strategies. No additional dictionary/trie source scans after lattice compilation. Test mixed ambiguous word families not used to select the threshold; record 2-core paired timing, both regressions and gains, and leave old float EXP008 behavior untouched.

If the heuristic is too complex, regresses materially, or cannot be verified against independent exhaustive enumeration, preserve the negative result and retain the simpler fixed approach. No claims of actual Swedish, causal bits-per-byte or whole-tokenizer speedup.
