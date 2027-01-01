# AGENTS.md — tokenizer-engine

## Mission and boundaries

This repository is the **public, standalone source owner** for reusable tokenization, reversible encoding, segmentation/pooling mathematics and optional task-neutral neural encoders. It is not a classification taxonomy library, private corpus, pretrained language model, data-index catalog or heavy model checkpoint warehouse.

The sibling private `Hugloss/classification-engine` consumes this package through a pinned optional dependency. Never import `classification_engine` into `src/tokenizer_engine`. SNI/NACE/CPV/HS code masking, label validation, classification objectives, rights-gated source inspection and business-data privacy policy remain downstream-domain concerns.

## Source ownership for code, experiments and research notes

Before adding a source or a data helper, check the owning repository and its
open changes. Update the owner once. Keep references here and preserve frozen
research notes and receipts as historical evidence.

- `data-index` owns the editable catalog, source identities, editions, URLs,
  rights evidence and artifact selection. Check existing domain collections
  first. For tokenization, `collections/tokenization/README.md` is the register
  and `INTAKE_PLAN.json` is a discovery queue. Do not maintain a parallel
  source list or license register here.
- `data-acquisition` owns read-only checks of pinned index metadata, authorized
  retrieval, original-byte verification, external storage and acquisition
  receipts. Route unsupported sources there. Never add a downloader or issue
  acquisition receipts here. Preserve the hash-pinned SweWiC inspector for
  historical replay only.
- `tokenizer-engine` owns reversible algorithms, linguistic interpretation and
  tokenizer experiments. An offline adapter may recheck supplied bytes against
  a receipt, parse linguistic evidence and audit splits. Keep classification
  taxonomies, XBRL mappings and label decisions with the domain consumer.
- `ml-data-engine` designs shared dataset lineage, quality, review and comparison
  contracts. Keep tokenizer metrics and results in `tokenizer-engine`. Propose
  shared contracts only when two independent consumers need the same semantics.
  There is no runtime API to import.

For real data, require a reviewed index commit, canonical path and digest,
a matching verified original and receipt, and independent approval for the
intended use. Discovery, preflight and matching hashes confer no permission.
If evidence is missing, keep the real-data step blocked and use authored
fixtures. Keep private pins, identifiers, paths and source text outside this
public repository. The package must work without the other repositories.

Before adding corpus inputs, check which files the change would track.
Route source selection to `data-index` and reusable file handling to
`data-acquisition`. In a separately reviewed private workflow, use its
public selection, verified-original and bounded archive readers. Keep
originals, corpus caches and private receipts outside Git. Test tokenizer
behavior here with authored examples and retain permitted aggregate evidence.

## Implementation contracts

- The default root `import tokenizer_engine` must stay standard-library-only. Neural methods use an explicit PyTorch opt-in module/extra; no model downloads or training on import.
- `utf8.encode_utf8` must retain exact text bytes, including NUL and non-Latin scripts. Its 0–255 byte IDs are not neural padding; consumers reserve 0 for padding and shift bytes by +1. Codepoint/byte offsets must not be conflated with grapheme clusters.
- `neural.segment_pool` operates on a contiguous prefix mask and 1–4 allowed segment counts using exact additive-gap subset probabilities, a count-corrected prior and first/last expected-span pooling. Do not silently call it a fully general semi-Markov model, a discrete learned-vocabulary tokenizer or a causal decoder.
- `legacy_pooling` preserves historically tested hard/soft two-split mathematics. It assumes zeroed padded features; leave source-faithful historical methods intact and add distinct versioned APIs for improved behavior.
- `encoder.ResidualSequenceEncoder` is noncausal (symmetric Conv1d) and untrained. Do not claim next-byte or autoregressive suitability without an explicit future-mask test and causal architecture.
- Keep package APIs/task dimensions independent of classification labels, fixture dictionaries and publisher data. Any changed numerical semantics requires new controls and versioned experimental receipts.

## Research and evidence

- Use two CPU cores and two Torch/numerical threads for comparable local benchmarks; never claim speedup when hardware affinity or timing controls differ.
- Define experiments, exact source identities, data splits, seed budgets and loss functions **before** fitting. Preserve *all* completed negative results and failed/interrupted attempts separately. Do not tune on test cohorts.
- Do not commit any private publisher originals, proprietary company descriptions, source IDs, secrets, trained weights or bulky raw corpora. Public dataset references and legal-use reviews belong in the established data-index/source workflow.
- Synthetic segmentation/classification checks are not evidence of real Swedish generalization, BPE/Unigram superiority or generative language model quality. Report segmentation, downstream task accuracy, log loss, compression and model cost separately when appropriate.
- No hosted GitHub Actions required for local experiment loops. Use local focused tests and retain exact invocations/results; never claim a test passed if it was only committed.

## Local verification

Use `uv run --locked --extra research python -B tools/verify_experiments.py --profile development --study component_semantics --run`
for offline EXP005 iteration. Run it without requesting sign-in or original
receipts. Report that result separately from historical qualification.
The [verification instructions](README.md#historical-exp005-qualification)
describe how to check the original archive when available. Preserve the
default full runner's nonzero exit on partial or failed verification.

```bash
uv sync --locked --extra research
uv run --locked --extra research python -m unittest discover -s tests -v
uv build
```

Record whether an exact clean commit was tested, which optional dependencies were installed, and whether test suites had failures, skips or interruptions. The initial code extraction from classification-engine is recorded in [docs/EXTRACTION.md](docs/EXTRACTION.md). 

### Private lexical replay

Only in a separately provisioned approved job, use
`experiments.private_replay.lexical_bytes(directory, pin, receipts=receipt_dir,
filename=receipt_name, receipt_sha256=digest, authorized=True,
permission_evidence=reference, use_scope=scope)` for each buffered SweFN input.
Pass the returned triples keyed by original filename to the existing preflight.
For SALDO use `with lexical_stream(... ) as triple` and call
`verify_morph_original(*triple)` inside the block. Commit aggregates only
after successful exit. Require independent input and receipt pins and the
owner's open_receipted_original interface. Keep public installs independent.
