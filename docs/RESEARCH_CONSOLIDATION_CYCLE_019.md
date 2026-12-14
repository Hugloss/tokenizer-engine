# Research evidence compatibility — cycle 019 (preimplementation freeze)

Base: `44a57032fb61707772b46bfe57bb2af64328d8b9` (WSD003 merged).

## Observed regression

The existing research inventory requires `PROTOCOL_(NNN|WSDNNN).md` and `RESULTS_(NNN|WSDNNN).md`. The newly merged WSD003 study instead freezes its primary evidence at `experiments/sense_lexicon/WSD003_PROTOCOL.md` and `WSD003_RESULTS.md`; the lookup component study separately uses `LOOKUP_PROTOCOL_WSD003.md`. This was a real compatibility issue introduced when two independently reviewed branches merged. It must not be "repaired" by renaming immutable experiment evidence.

## Frozen changes and controls

1. Recognize **both** primary conventions (`PROTOCOL_WSD003.md` and `WSD003_PROTOCOL.md`; matching result counterparts). Do not misidentify the separate `LOOKUP_PROTOCOL_WSD003.md` as a new primary study.
2. Keep stable canonical study identity as directory, preserve four historical EXP collisions, reject duplicate primary protocols and result-identity mismatches.
3. Curate WSD003 as an authored engineering component, **not** verified Swedish synonym precision, model release, or correction of WSD002 held-out/shifted errors. Link the existing component benchmark, frozen results and prior negative evidence. Mark study number 19 only from actual source-tree traversal.
4. Bind each curated evidence reference to the study's **actual frozen primary result**, or its protocol for a preflight-only study, rather than letting an unrelated Markdown file impersonate it.
5. Check the experiment root and study path before runner traversal. Expose a reusable record-based planning path to avoid rescanning discovery for each selected experiment.
6. Add negative controls for mixed WSD protocol filenames, misnamed result files, symlink/path escape, unrelated evidence, and record reuse; run two hash seeds on two CPU cores where runnable. Preserve unsuccessful checks verbatim.

No external data, training, model refits or GitHub Actions. Any existing WSD003 source/receipt/test files remain unchanged. This is provenance and verification engineering, not a measured model/tokenizer speedup.

## Post-implementation review finding (not part of initial freeze)

The full GitHub tree revealed a second incompatible layout: `contextual_senses` contains frozen `PROTOCOL_012.md` and `WSD001_PROTOCOL.md` plus both corresponding result files. A naive union of both filename conventions would declare two conflicting primary protocols. The fix gives the original classic filename precedence when both study families coexist, while rejecting a *duplicate identity* expressed in both conventions. Secondary WSD evidence remains in its original files; it is not renamed, promoted or erased. A new synthetic regression control and current-tree structural replay cover this case.
