# Context/template source reuse — frozen microbenchmark protocol

**Protocol version 1; synthetic operation benchmark, not Swedish accuracy.**
Commit this specification before running the timing workflow. Existing
WSD001/WSD002/WSD003 experiment receipts and model behavior are untouched.

## Reproducible environment

- Standard-library-only Python >=3.11, `PYTHONPATH=src:.`.
- Restrict process CPU affinity to exactly **two available CPU cores** using
  `os.sched_setaffinity`. If unavailable/fewer than two, terminate without
  claiming comparable performance.
- Fixed random seed `14030`, repeatable source/queries, no private text.
- Seven alternating paired runs per case, `time.perf_counter_ns()`, median of
  raw pairs; independent full-scan and legacy rendering controls checked for
  identical results *before* timing.
- Preserve all raw timings, including regressions, separately from medians.

## Workloads

1. **Mention reuse:** 2,048 fictional word occurrences and 1,200 repeated
   surface queries. Compare original per-query full scan against the new
   once-built `ContextDocument.surface_index` lookup.
2. **Document construction:** identical synthetic text, compare a frozen
   local reconstruction of the pre-index builder (word spans, exact UTF-8
   offsets, SHA256 and original start index) with `from_text()`. Report
   construction overhead independent of repeated reads.
3. **Template reuse:** 1,500 irrelevant fictional reviewed templates plus
   two exact-match controlled templates; 32 original mentions and 4 repeated
   document renders per timing sample. Compare the legacy iterable path to
   the explicitly compiled `CompiledExpansionTemplates` path. Prebuild
   `RoutedDecision` once for both arms; renderer safety checks still run.
4. **Cold first use:** compare legacy render once versus one compilation plus
   one compiled render. A possible regression is required to remain visible.

No learned model or real Swedish corpus is involved. These are isolated
algorithmic component timings; they do not prove reduced training costs or
improved semantic disambiguation. Do not select timing workloads after
observing results.
