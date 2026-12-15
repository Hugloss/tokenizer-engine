# SEM002 — Audited position counterbalancing for semantic choices

The new benchmark is an **offline, source-pinned, public-only diagnostic**.
It does not provide a trained Swedish semantic model or evaluate an actual
LLM in the original measurement.

## Original immutable source

- [Frozen SEM002 preimplementation protocol](PROTOCOL_SEM002.md) committed at
  `d939a644d5eee12fe4c793fcadf504f449010f06`.
- Starting main: `123134c75c480c09aba71f80f98b155987e71251`.
- The original SEM001 first-party 36-row public source is **unchanged**,
  SHA256 `51ef2b9ef5f9eb12e095cc2e037889168948bf1aac292c5f3727c024f6b9d689`.
- Exact original measured checkout `6f8b32ff09d0e4164b28ce8d9be62078e681ed6d` and
  [successful run #49471198173](https://github.com/Hugloss/tokenizer-engine/actions/runs/49471198173).
  CPython 3.11.18, both hash seeds **0** and **123**.
- Original complete source-bound seed-0 receipt SHA256
  `0bd8de5eeafa6decffdb6ad91baa3e520ea3057d788a2ef6f2953c92e1a7bf9a`.
- Original complete seed-123 receipt SHA256
  `96601e7baaf085dcf3abf7cd87310a5fc2162bb5e5a91fd3b6211d739af4b180`.
  Both original JSON receipts are archived individually, with their
  original distinct seed identities and no posthoc summary edits.

The new scoring code exports exactly the same original Swedish sentence,
focus, occurrence index, Unicode/byte source and case ID in both arms,
reversing **only** the two meaning-option strings. Gold choices,
rationales, phenomena and editorial groups are not present in model-facing
input JSONL. It refuses alternate or private source files and only
accepts complete externally submitted 36-ID prediction files.

## Original complete non-model arithmetic controls

| Fixed public control | Original correct / 36 | Swapped correct / 36 | Both use same *meaning* / 36 | Both correct / 36 |
|---|---:|---:|---:|---:|
| Always A in either presentation | 15 | 15 | **0** | **0** |
| Always B in either presentation | 15 | 15 | **0** | **0** |
| Abstain all | 6 | 6 | 36 | **6** |
| Always select the meaning that was originally A | 15 | 15 | 36 | **15** |
| Copy public gold, flip on swapped (scorer integrity only) | 36 | 36 | 36 | **36** |

The test exposes a meaningful blind spot in the existing balanced
SEM001 score: both always-A runs earn the same raw **15/36** accuracy
but select *opposite meanings* in every paired question. Conversely,
abstain-all appears **36/36 consistent** but answers **zero of 30
answerable cases**, and its paired accuracy is only **6/36**. These
are **static control policies**, not model performance or any new
model-accuracy improvement.

The full scorer reports primary paired both-correct accuracy,
per-phenomenon 12-case rates, exact 6 abstention controls,
answerable two-arm selection coverage, one-arm abstention, conflicting
two-selected meaning, raw position agreement, per-presentation
original SEM001 accuracy, and fully correct contrast groups.
All wrong, unsafe and abstained cases remain in full denominators.

## Source and correctness verification

The original complete GitHub checkout verified **18/18** new SEM002
tests at **each** hash seed 0/123; prior SEM001 tests **11/11**,
prior public meaning-choice tests **10/10**, previous local public-only
vLLM-adapter privacy tests **9/9**, and contextual public benchmark
tests **9/9**. The project research-ledger suite passed **54/54**
and standard-library package suite **464/464** with no failures,
errors or skips. The three explicitly optional PyTorch-dependent test
modules were **not run**, never represented as a clean neural suite.

[Independent original-byte auditor](audit.py) and
[negative corruption tests](test_audit.py) separately enforce original
SHA256 receipts, exact code Git blobs, immutable SEM001 case source,
the two different prompt manifests, the full original control metrics,
and the absence of private data or actual model predictions.

## Scientific status and next action

**Result: benchmark integrity improved, no actual learned accuracy measured.**
All cases and gold labels are publicly visible, editorial and nonblind.
The original 36 statements are a small sample, not publisher-adjudicated
Swedish compound morphology or unseen synonym/metaphor interpretation.
No new model, original CoDeRooMor, private learning bank, vLLM request,
GPU training or real held-out Swedish accuracy occurred.

To measure a real predictor, freeze its model revision, prompt, output
budget and decoding before scoring; generate full original and swapped
prediction files **without any gold fields**, then run the
[public-only paired scorer](../../docs/SEMANTIC_OPTION_SWAP.md).
Report both-correct accuracy, semantic consistency, both-arm coverage
and all unsafe abstentions. Further evaluation requires
independently reviewed, rights-cleared and source-disjoint Swedish data.

## Final exact-checkout archive audit and failure chronology

The initial [archival workflow #49471490690](https://github.com/Hugloss/tokenizer-engine/actions/runs/49471490690)
**FAILED** before executing its independent corruption tests because
`test_audit.py` imported a misnamed `ORIGINAL_SHA256` identifier instead
of the correctly defined `FIXED_GOLD_SHA256`. That was an **audit-test
import error**, not evidence of semantic data drift or model inference.
The test import was corrected at
`536602923e51db27e1677809333ffbdfda942e3a`,
without changing the original SEM002 scorer, SEM001 source, protocol,
fixture or **either frozen original receipt**.

The subsequent [exact-checkout audit #49471577395](https://github.com/Hugloss/tokenizer-engine/actions/runs/49471577395)
**SUCCEEDED**: independent original source/receipt/corruption checks
**14/14**; SEM002 both hash-seed focused suites **18/18 each**;
historical SEM001 **11/11**, prior public meaning-choice **10/10**,
and local vLLM public-input privacy tests **9/9**; research ledger
**54/54**, **64 reviewed research directories**, and the package
standard-library suite **464/464** with **zero failures, errors or
skips**. Three named optional PyTorch-dependent modules were
**not executed**, not mislabeled as passing.

The auditor independently reconstructs original and swapped public
model inputs from unchanged SEM001 source, recalculates each required
arithmetic baseline without using the measured SEM002 baseline runner,
checks every original source Git blob and frozen JSON receipt hash, and
rejects altered source identities, false perfect position invariance,
overclaimed all-abstain accuracy and falsely reported model inference.

The temporary branch-only GitHub Actions workflow was **removed
after** successful qualification. No recurring hosted CI added;
the SEM001 dataset remains byte-identical.

## Final latest-main qualification and workflow cleanup

Independent upstream sources advanced to `fcd74f4a1faaf1e3f170ae0a7effa4821da518eb`
with merged EXP053 and EXP054 spelling-variant/contextual retrieval
research. Neither source family modified this standalone SEM002 public
meaning-choice evaluation.

The complete [combined-main run #49471834271](https://github.com/Hugloss/tokenizer-engine/actions/runs/49471834271)
**SUCCEEDED** on the exact Git checkout
`69d8a3e42d702ddbca98f8ee7b3f314fff7979ad`.
Its independent original 2-seed receipts and corruption controls
passed **14/14**, both SEM002 deterministic source-only suites passed
**18/18 per hash seed**, original SEM001 **11/11**, public meaning-choice
**10/10**, and local model-input privacy **9/9**. The research ledger
passed **54/54** over **66 fully reviewed study directories**. The
full package standard-library suite passed **483/483** with **zero
failures, errors or skips** across 56 included modules. Three named
optional PyTorch-dependent modules were **not run**, not represented
as qualified neural compatibility.

No additional option-swap model inference, public input regeneration
with changed labels, new performance benchmark, training or private
source access was performed. The source-pinned original seed0/seed123
receipts and all negative baseline arithmetic remain unchanged.
The short branch-only verification workflow was removed after
successful qualification; no recurring hosted CI added.
