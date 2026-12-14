# EXP019 — Word-and-codec scoped route evidence reuse

**Completed 2026-12-14; controlled synthetic component experiment.** Preimplementation protocol: [PROTOCOL_019.md](PROTOCOL_019.md). The existing `route_decision()` remains the default; new `tokenizer_engine.route_session.RouteReuseSession` is an explicit opt-in for **multiple same-word, same-codec consumers**. No pretrained tokenizers, model training, natural Swedish corpus or causal language-model inference are involved.

## Exactly matched experimental design

The source [benchmark](benchmark.py) constructs 313 **independently authored toy words** from 37 synthetic-root entries and derives one `CompoundSnapshot` per word. Both arms use the **same frozen decisions** at k=1,3,8,16 and the same deterministic reversible codec design. Direct routing constructs a fresh per-route encode/decode cache; the session arm shares the successfully encoded surfaces and exact decoded ID streams across depths for the **same word and codec only**. All 1,252 full `CompoundTokenRoute` objects match between arms, including candidate evidence, bytes, original decisions and logical per-call callback accounting. The cold scenario compares k=3 only (313 decisions).

**Actual exact-source GitHub Actions run:** [temporary, successful focused job #49296066300](https://github.com/Hugloss/tokenizer-engine/actions/runs/49296066300). GitHub checked out commit `21351474e6f93fd480543eee57604e491aa9535d`; the workflow was subsequently **removed** from the PR branch to avoid ongoing hosted costs. Python 3.14.4, Linux, CPU affinity **[0,1]**, nine interleaved AB/BA timing pairs per scenario, no errors or skips. The benchmark invoked its own raw-results [auditor](audit.py), which passed before the raw [receipt](receipt_019.json) was extracted from job logs and committed. Source identities are frozen inside the receipt, along with raw paired sample hashes.

## Measured component results

| Scenario | Direct median | Reuse median | Direct / reuse | Interpretation |
| --- | ---: | ---: | ---: | --- |
| Cheap reversible codec, k=1/3/8/16 | 33.278037 ms | 39.003507 ms | **0.8532×** | **Regression; do not enable by default** |
| Deliberately CPU-expensive deterministic codec, k=1/3/8/16 | 161.288127 ms | 71.097146 ms | **2.2686×** | Positive component-only reuse |
| Cold single consumer, k=3 | 10.524827 ms | 18.251711 ms | **0.5766×** | **Regression; direct route preferred** |

For repeated four-depth routing, true underlying encoder callback calls fell **3,724 → 931**, decoder callback calls **2,504 → 626** (both **−75%**). Session counters exposed **2,793 encoder cache hits** and **1,878 decoder cache hits**. Cold k=3 had **zero** cache hits and identical physical callback counts in both arms. No failure was hidden or promoted into a speedup.

All three scenarios preserve *all nine original timing pairs* and an `observations_sha256` for detecting tampering with even a nonmedian sample. Per-scenario exact-routing signature digests match between arms. The independently implemented auditor checks raw-pair sequencing, arithmetic, parity, source SHA-256, two-core scope, codec operation counts, original negative controls, and source identity. The separately committed `verification_019.json` records run, environment and check scope.

### Focused correctness qualification

The actual GitHub checkout passed **9/9** new public route-session API tests under each of hash seeds 0 and 123, and **9/9** independent receipt-auditor controls under each seed: **36/36 test executions** in four subprocesses. No skip, failure or error was observed. Tests include entire-route equality, exact Unicode/NUL round trips, lexical abstention and known-word protection, invalid decoder output, bad token streams, strict word/codec scope, immutable session bindings, limited memory admission and rejected receipt mutation.

## Post-review exact-source verification

A second temporary GitHub checkout run, [final qualification #49296943561](https://github.com/Hugloss/tokenizer-engine/actions/runs/49296943561), executed the **merged research-ledger tests** and both EXP019 verification suites on the updated PR source. On each of `PYTHONHASHSEED=0` and `123`, **40/40** tools tests, **9/9** experiment-local receipt-auditor tests and **9/9** public API tests passed: **116 test executions**, zero skips/failures. The final ledger asserted **20/20 reviewed study directories**, **22 evidence families**, four preserved historic EXP collisions and zero missing EXP019 protocol, results, receipt, verification or focused tests. The original `receipt_019.json` independently passed the full raw-timing and exact source SHA-256 auditor again. Both temporary CI workflow files were removed after successful targeted runs; no recurring hosted workflows remain on this PR. See [structured verification](verification_019.json).

## Concurrent EXP018 integration and third clean-checkout run

EXP018 [PR #23](https://github.com/Hugloss/tokenizer-engine/pull/23) merged while EXP019 was being reviewed. The PR branch incorporated that merged main as a **true two-parent merge commit**, keeping the two code modules and experiment folders distinct. EXP018's exact-dyadic ranking and its measured 0.688× / 0.968× regressions are now independently curated in the research atlas; EXP019 does not rewrite, train on, or benchmark against its input data.

A final [synchronized checkout run #49297511507](https://github.com/Hugloss/tokenizer-engine/actions/runs/49297511507) passed **40/40 ledger tests, 27/27 EXP018 tests, 9/9 EXP019 experimental auditor controls, and 9/9 EXP019 public API tests under each of hash seeds 0 and 123**, for **170/170** combined test executions with zero skips/errors. Both original independent receipt auditors passed, including original EXP018 XZ evidence and EXP019 pinned full raw-pair timing data. The source-derived inventory now asserts **21 reviewed directories, 23 evidence families**, four preserved historic EXP collisions and zero missing EXP018/EXP019 primary evidence. The short temporary checkout workflow was removed after passing. [Structured verification](verification_019.json) records the run metadata and limitations.

## Engineering decision and scientific limits

- **Keep `route_decision()` as the default.** Even four repeated top-k consumers became slower with a cheap codec; the single-use scenario regressed much more.
- Enable the opt-in session **only after profiling** multiple consumers of the *same* word using the *same* frozen codec and deterministic encode/decode callbacks. Any vocabulary/model revision, different text or different codec requires a new session. The session has bounded cache storage and public immutable views/stats. It does not share state across words, threads or models, and no thread-safety is claimed.
- The 2.2686× figure deliberately includes artificial repeated SHA-256 work in the codec; it **does not measure** a production tokenizer, generative model, vLLM throughput or natural-language segmentation quality. The frozen 313-word construction is independently authored rather than publisher-labelled Swedish gold.
- Running this benchmark used hosted CI only for a **temporary** targeted study (no model fits/heavy jobs). The workflow was deleted on the experimental branch after success. No historic experimental source, receipt or concurrent EXP018 source was modified.
- Individual end-to-end experiments still require same-CPU, same-source, rights-cleared original corpora and strong held-out correctness criteria. Prior EXP014, EXP016 and WSD002 limitations/negative findings are unchanged.

**Promotion:** reusable experimental component API only. No tokenizer model promotion, no production default change, no claim of causal LM improvements.
