# tokenizer-engine

**Experimental, independently installable tokenization and neural segmentation primitives.** Python 3.11+. The core reversible UTF-8 byte codec has no third-party dependencies; PyTorch is optional for learned pooling.

Use the core codec to preserve exact byte offsets. Add the neural extra only
when working with tensors. Classification labels, proprietary datasets and
trained weights stay with downstream consumers.

## Install and use

From the repository root, choose the environment you need. Each sync
uses the committed `uv.lock` and updates the local `.venv`.

```bash
uv sync --locked                    # Core codec only
uv sync --locked --extra neural     # Core and PyTorch
uv sync --locked --extra research   # Neural and experiment dependencies
```

The uv project uses CPU PyTorch wheels on Linux x86-64. Keep the same
extra on `uv run` commands so uv retains the selected dependencies.
Run `uv build` to produce the wheel and source distribution in `dist/`.
After changing dependencies, run `uv lock` and commit `uv.lock` together
with `pyproject.toml`.

```python
from tokenizer_engine import encode_utf8, decode_utf8

item = encode_utf8("räksmörgås 🐎")
assert decode_utf8(item.ids) == "räksmörgås 🐎"
assert item.codepoint_byte_offsets[-1] == len(item.ids)
```

Byte IDs are 0–255 (including NUL=0). Consumers using a padded neural embedding must shift byte IDs by one and reserve embedding ID 0 for padding. Offset units are UTF-8 bytes versus Unicode code points; grapheme clusters are not currently exposed. No normalization is performed; strict UTF-8 is lossless for valid Unicode scalar strings.

```python
import torch
from tokenizer_engine.neural import segment_pool, segmentation_nll

features = torch.zeros(1, 3, 2)
prefix_mask = torch.tensor([[True, True, True]])
gap_logits = torch.zeros(1, 3)
construction_boundary_mask = torch.tensor([[False, True, False]])

result = segment_pool(features, prefix_mask, gap_logits,
                      allowed_counts=(1, 2, 3, 4), decode=True)
pooled = result.pooled
count_probs = result.count_probs
boundary_probs = result.boundary_probs
teacher_loss = segmentation_nll(result, construction_boundary_mask)
```

The routing model uses an additive gap score with a combinatorially corrected prior over allowed segment counts. It computes exact count and boundary marginals, and expected first/last segment means without enumerating all partitions. The learned **pooled vectors are not a discrete learned-vocabulary tokenizer** and cannot be decoded into text. The UTF-8 codec *is* reversible. No generative, causal, real-Swedish or production-performance claim is made from the synthetic experiments.

## Additional reusable experimental methods

`tokenizer_engine.legacy_pooling` now owns the extracted `segment_weights`, `candidate_means`, and `pool` functions from the older two-part research baselines. Their behavior, including straight-through hard routing and fixed global fusion, remains available for explicitly requested compatibility comparisons. **Legacy pooling assumes contextual features are already zero at padding positions**; unlike the new variable-count engine, it does not independently mask padded feature values. For new segmentation studies, prefer the variable-count `segment_pool` API.

`tokenizer_engine.encoder.ResidualSequenceEncoder` exposes the research character/byte embedding + residual convolution backbone without importing classification labels or a task-specific head. Existing frozen experiment model classes are retained only for source-faithful historical replay; new models should compose reusable encoders from this repository.

Both modules require the optional PyTorch dependency; they are not loaded by importing `tokenizer_engine` itself. `ResidualSequenceEncoder` is noncausal; `CausalResidualSequenceEncoder` uses left-padded convolutions and is future-mask invariant (property-tested). Neither is a pretrained tokenizer.

For externally supplied contiguous boundaries, use `pool_components` in
`tokenizer_engine.components`. It returns each observed component mean.
Only use `paired_component_contrastive` on reviewed training pairs. The
[component study](experiments/component_semantics/RESULTS_005.md) uses
synthetic data. See [offline development](#offline-development) to run its checks.

## Reversible compound analyzer (EXP008 research)

The opt-in, standard-library-only `tokenizer_engine.compounds` module supplies a caller-lexicon-driven, **reversible** compound lattice for direct concatenation, productive **-s-** linking, and optional final-`e` deletion plus `-s-`. It exposes exact Unicode/UTF-8 surface offsets, lexeme hypotheses, top-k analyses, and a conservative unknown fallback. The input dictionary and frequency weights must be supplied by the consumer and are **not embedded in the package**.

```python
from tokenizer_engine.compounds import CompoundTokenizer

splitter = CompoundTokenizer({"skog": 20, "väg": 20, "arbete": 20, "plats": 20})
analysis = splitter.analyze("skogsväg")[0]
assert [p.surface for p in analysis.pieces] == ["skogs", "väg"]
assert [p.lexeme for p in analysis.pieces] == ["skog", "väg"]
assert analysis.byte_boundaries == (5,)
assert analysis.verify_round_trip()
```

A known whole word can compete with a split. Use `splitter.decide(word)`
when the application needs to abstain. See the [ambiguity controls](experiments/compound_ambiguity/RESULTS_009.md)
before interpreting a score as evidence of meaning.
`splitter.decide_contract(word)` returns the same decision in the shared
[representation contract](docs/REPRESENTATION_CONTRACT.md) types
(`SourceText`, `Decision` with safe/suggested/alternatives, labelled
scores, reason codes and provenance) that downstream consumers read.

With `structural_abstention=True`, `decide()` also checks for fully known
splits below the score threshold when a whole word is known. Such a split
can appear in `competing_compound` without appearing in `alternatives`.
Partial analyses alone do not trigger abstention.

Swedish stem-allomorph families are separate opt-in flags, all default off:
`allow_a` (linking *-a-*, *barnaskara*), `allow_drop_final_vowel`
(*skola* → *skol-* in *skolbok*), `allow_replace_final_a` (*kyrka* →
*kyrko-* in *kyrkogård*, *gata* → *gatu-* in *gatukök*),
`allow_degemination` (*ägg* + *gula* → *äggula*) and
`allow_head_inflection` (inflected final head, *arbetsplatserna*). Stem
allomorphs are nonfinal-only and inflected heads final-only. These are
mechanism controls for a future gold ablation, not tuned or promoted
defaults; the head-inflection suffix inventory overgenerates by design and
knows no declension class or stem-vowel change.

`allow_unknown_span` (also opt-in, default off) admits one unknown span in
`analyze()`/`decide()` so a compound with one out-of-lexicon constituent
returns a `partial` analysis with the known pieces identified and the
unknown piece's lexeme `None`, instead of collapsing to whole-word unknown.
A partial analysis always contains at least one known piece and at most one
unknown span. Eligible fully recognized paths rank ahead of partials,
even when a partial has a higher numeric score. Optimized analyzers use
the reference ranking algorithm when this flag is enabled. The lexical-source and policy-rerank edge compilers represent
known lexemes only and do not inherit unknown spans. Penalty calibration is
deferred to measurement (EXP065 synthetic shapes, then gold).

| Task | Guide |
| --- | --- |
| Route an analysis through a reversible codec | [Workflow](docs/COMPOUND_WORKFLOW.md) and [routing](docs/COMPOUND_ROUTING.md) |
| Keep top-k prefixes stable across exact score ties | [Stable compound ranking](docs/STABLE_COMPOUND_RANKING.md) |
| Evaluate different scoring policies over the same lexical edges | [Source preparation](docs/SOURCE_ONLY_LEXICAL.md) and [policy reranking](docs/POLICY_LATTICE_RERANKING.md) |
| Reuse a ranking or route in a batch | [Snapshots](docs/COMPOUND_SNAPSHOTS.md) and [batch reuse](docs/BATCH_CODEC_ROUTE_REUSE.md) |
| Compare variants without changing the original bytes | [Spelling evidence](docs/SPELLING_VARIANT_EVIDENCE.md) |

Measure preparation cost on the intended workload. In the [repeat-frequency
study](docs/COMPONENT_BENCHMARK_EXP035.md), preparation helped repeated inputs
but slowed the sparse all-unique workload. There is no universal reuse threshold.

## Reusable prepared character evidence (CHAREVID001)

The standard-library-only `tokenizer_engine.char_evidence` module
exposes TRAIN-only, source-owned within-word character 3/4/5-gram
TF-IDF cosine **evidence** without taxonomy/class labels or learned
weights shipped by the package. This is a general reusable method,
separate from the classifier-specific `CHARREF002` abstention gate.

```python
from tokenizer_engine.char_evidence import compile_char_evidence
profile = compile_char_evidence(["lager", "axel"], fold_case=False)
prepared = profile.prepare("axialkullager")
scores = profile.cosines(prepared)  # score per TRAIN document, no class labels
```

A prepared query is bound to the exact fitted profile; identical original
word spans/UTF-8 are never rewritten. Feature sets and exact shared grams
are accessible on explicit request and may contain private supplier or
company terminology, so callers must not log or publish them. Fitted
objects and prepared queries reject pickle export and hide private terms
from ordinary repr. No source authorization, SNI feature scrubbing,
supplier identity verification, class ranking or calibrated confidence
is performed by this module.

See the [character evidence verification](docs/CHAREVID001_VERIFICATION.md)
and original reference protocols for [character features](experiments/char_ngram_reference/PROTOCOL_CHARREF001.md)
and [specificity](experiments/char_ngram_specificity/PROTOCOL_CHARREF002.md).

## Context and semantic evidence

Bind cues to the intended occurrence of a word. When one sentence contains
multiple mentions, a cue for the first mention must not decide the meaning
of another. See the [frame API](docs/CONTEXTUAL_FRAMES.md), [anchored cues](docs/ANCHORED_CONTEXT_CUES.md)
and [occurrence-level controls](experiments/mention_local_frames/RESULTS_WSD021.md).

- Check [source overlap](docs/SOURCE_CUE_SAFETY.md) before interpreting
  [paired results](docs/PAIRED_BINARY_EVALUATION.md). Keep development tuning
  separate from held-out evaluation.
- Review [recall tradeoffs](docs/RECALL_GUARD.md), [equivalence abstention](docs/POSITIVE_EQUIVALENCE_GATE.md)
  and [reliability limits](docs/RELIABILITY_GUARD.md) before choosing a rule.
  Retrospective scores cannot establish generalization to unseen Swedish text.
- The [automatic](experiments/automatic_context_roles/RESULTS_060.md) and
  [factorized](experiments/factorized_context_roles/RESULTS_061.md) role studies
  use authored examples. Unseen meanings and lost coverage remain limitations.

For meaning-choice evaluation, use the [semantic accuracy benchmark](docs/SEMANTIC_ACCURACY_BENCHMARK.md)
and [frozen study results](experiments/semantic_inference/RESULTS_SEM001.md).
Keep answer keys and rationales out of prediction inputs.

## Find a study

Start with the [research atlas](docs/RESEARCH_ATLAS.md) and
[review register](docs/RESEARCH_REVIEW.json). Identify studies by directory
and revision because some experiment numbers repeat. Each study keeps its own
protocol, results, limitations and receipts in [experiments](experiments/).
The [component benchmarks](docs/COMPONENT_BENCHMARKS.md) measure individual
operations. They cannot establish better segmentation or downstream accuracy.

## Verify

```bash
uv run --locked --extra research python -m unittest discover -s tests -v
uv run --locked --extra research python -m unittest discover -s experiments/compound_allomorphs
uv run --locked --extra research python -m unittest discover -s experiments/real_swedish
uv run --locked --extra research python -m pytest -q experiments/correction_guard experiments/lexicon_expansion experiments/downstream_thin_slice experiments/compound_allomorphs/test_root_isolation.py
```

The optional neural tests require PyTorch. The tests include independent exhaustive enumeration, gradient checks, padding invariance, and strict Unicode round trips. Model research and evaluation datasets are not included in this library package.

### Pytest scope and isolated research checks

For full discovery use the development group (pytest) **and** the research
extra (CPU Torch on Linux x86-64, NumPy, scikit-learn, Morfessor, SentencePiece,
protobuf and threadpoolctl). The teacher extra belongs in its own environment.
A dev-only installation does not supply neural dependencies. Running uv
without the research extra can remove them even after an earlier sync.

From the repository root, use a fresh output directory for each run.

```bash
uv sync --locked --extra research
uv run --locked --extra research python -B -m pytest --collect-only -q
uv run --locked --extra research python -B -m pytest -q tests
uv run --locked --extra research python -B -m pytest -q tools
uv run --locked --extra research python -B -m pytest -q benchmarks experiments/test_*.py
uv run --locked --extra research python -B -m pytest -q experiments/compiled_byte_matching
uv run --locked --extra research python -B -m pytest -q tests tools experiments benchmarks
```

Default pytest discovery includes all four trees. It also collects the
embedded unittest modules named in the research ledger. The collection
regression checks unique node IDs and compares the files with the source
inventory. Tests sharing a directory retain their own bare helper imports.
Study-specific dependencies come from [one path map](tools/study_paths.py).
Scoping limits import collisions in a shared interpreter. For source-pinned
unittest modules, pytest runs each selected method in a child process on
the checked historical tree. It preserves the method's node ID and fails
if the child skips the method, runs a different count or reports an error.
Use the independent runner for qualification and receipt accounting.

The runner below starts fresh processes for the directory-keyed studies,
including package fallback suites and historical/current splits. It does
not include standalone benchmark, top-level experiment or tooling tests.
A study can generate multiple plans. Run this from a clean Git checkout.

```bash
report_dir=$(mktemp -d)
uv run --locked --extra research python -B tools/verify_experiments.py --run \
  --summary "$report_dir/summary.json" --output "$report_dir/receipts.json"
```

The summary lists requested studies, planned and executed suites, failures,
missing inventories or receipts, skips and explicit profile exclusions.
Per-plan receipts retain counts, module inventory for study-local suites,
skip reasons and log tails. Executed means at least one test ran, including
failed tests. Counts may include repeated focused package checks.
Missing studies, empty test modules, failures, timeouts and skipped tests
prevent a complete pass. Skip events can refer to an entire unittest class.
See [issue 171 verification](docs/ISSUE_CLOSURE_REVIEW.md) for measured
scopes, known historical failures and differences between the two runners.

### Offline development

After local dependency setup, use this focused loop for EXP005. It runs the
fixture, model, input-integrity and archive-handling tests on the working tree.
It needs no account, download, fitted model or original receipt.

```bash
uv run --locked --extra research python -B tools/verify_experiments.py --profile development --study component_semantics --run
```

Omit `--study component_semantics` to run the development profile across all
studies. The only omitted module is the EXP005 historical receipt audit.
The runner labels this plan `component_semantics@development` and reports that
historical qualification did not run. Failures, skips, timeouts and empty
runs still return nonzero. Other studies retain the replay requirements below.

To check several independent studies concurrently, add `--jobs 2` to a
development run on a machine with at least four available CPUs. Each study
still runs in a fresh process on two CPUs. The default is serial. Use serial
runs with controlled affinity for performance comparisons.

### Historical EXP005 qualification

If the [original handoff](experiments/component_semantics/receipts/README.md)
is available, point the history-only command at a single local archive.

```bash
EXP005_ARCHIVE=/path/to/exp005.tar.xz uv run --locked --extra research python -B tools/verify_experiments.py --profile exp005-history --run
```

The audit checks the archive SHA-256, stages only the 32 indexed JSON files
in a temporary directory, verifies each SHA-256 and runs the existing grid
and corruption tests. If the original files are already unpacked under
`experiments/component_semantics/receipts/`, leave `EXP005_ARCHIVE` unset.
Supplying both sources is an error. Missing or invalid evidence blocks
qualification. Never regenerate receipts to fill historical gaps.

### Full research verification (default)

Use a full Git checkout with the original history. Run from the repository root.
The research extra provides the current development environment. Frozen
replays may require different dependency versions and the original Git
objects. Check each study’s recorded environment before qualification.

```bash
uv run --locked --extra research python -B tools/research_ledger.py
uv run --locked --extra research python -B tools/verify_experiments.py
uv run --locked --extra research python -B -m unittest discover -s tools -v
uv run --locked --extra research python -B tools/verify_experiments.py --run --timeout 600 --output /tmp/tokenizer-replay.json
```

The planner lists the source revision for each replay. It runs historical
audits in temporary directories using [fixed local Git commits](tools/frozen_replay.py).
Keep tracked sources, docs, tests and experiments clean. Missing history,
changed evidence and failed checks block qualification. Use `--study NAME` to
select one directory. Its `@current` and `@public` plans exercise today's code
separately. For example, EXP022 predates the atomic-work counter. Its historical
grid checks complete equality, while the current package tests check the
different work counts for fresh and reused scores.

EXP060 and EXP061 require exact EXP059 checkpoint reconstruction. Use Python
3.12.16 and NumPy 2.3.5. If native CPU dispatch produces different floats,
an explicit [Intel SDE](https://www.intel.com/content/www/us/en/download/684897/intel-software-development-emulator.html)
path selects Skylake-X emulation for those two studies only. The runner never
downloads the emulator or retries a failure with different settings.

Use `--checkpoint-python` to select an isolated interpreter for these two
studies without replacing NumPy for other studies. Supply an existing
Intel SDE installation through `SDE64` when native dispatch differs.
Keep the environment outside the checkout. For example, with Python
3.12.16 installed locally, run the following from a clean Git checkout.

```bash
checkpoint_env=$(mktemp -d)
uv venv --python 3.12.16 "$checkpoint_env/venv"
checkpoint_python="$checkpoint_env/venv/bin/python"
uv pip install --python "$checkpoint_python" numpy==2.3.5
uv run --locked --extra research python -B tools/verify_experiments.py \
  --profile development --run --timeout 600 \
  --checkpoint-python "$checkpoint_python" --skx-emulator "$SDE64"
uv run --locked --extra research python -B -m pytest -q \
  --checkpoint-python="$checkpoint_python" --skx-emulator="$SDE64" \
  tests tools experiments benchmarks
```

The development run still excludes the EXP005 archive audit. The pytest
command collects it and reports skips if the archive is absent. Use the
full runner without `--profile development` for historical qualification.
Run with affinity restricted to two permitted cores for studies that
require it and set numerical thread counts to two.

Use a new output file for every receipt. The full command exits nonzero for
any partial suite, including when the [external EXP005 receipts](experiments/component_semantics/receipts/README.md)
are absent. A replay does not grant data rights or establish a speedup.

## Local EvalShot LING001 inference

Use only the original model-input export at the EvalShot revision pinned
in [the producer](src/tokenizer_engine/evalshot_producer.py). With an
explicitly selected loopback model, set the model ID and exact requested
revision and choose a request budget covering both orders of all 24 cases.

```bash
uv run --locked python -m tokenizer_engine.evalshot_producer \
  --suite ling001 --inputs ling001_inputs.jsonl \
  --endpoint http://127.0.0.1:8000/v1/chat/completions \
  --model "$MODEL_ID" --model-revision "$MODEL_REVISION" \
  --max-requests 48 --max-tokens 16 \
  --output predictions.jsonl --receipt private-receipt.json
```

The revision records operator intent. It does not configure or attest
the server. Keep the receipt private. Only the complete predictions go
to EvalShot's `python -m benchmarks.linguistic_meaning score` with the
subject repository and commit. Hosted diagnostics remain separate.
The built-in transport requires an explicit `stop` finish reason.

## Project ownership and provenance

The [extraction manifest](docs/EXTRACTION.md) records the original import.
The [package source](src/tokenizer_engine/) is distributed as
`hugloss-tokenizer-engine` and imported as `tokenizer_engine`. The public
package runs independently of the private downstream classifier.

Licensed under [Apache-2.0](LICENSE).
