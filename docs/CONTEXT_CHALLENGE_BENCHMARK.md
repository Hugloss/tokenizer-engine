# Context challenge benchmark: public gold and private integrity

`benchmarks/context_challenges/cases.jsonl` is **first-party, newly authored public material**, not copied, paraphrased or exported from any private knowledge bank. It includes 56 difficult Swedish/English focus-word cases, with contrast groups for polysemy, idioms, compounds, negation, pronoun ambiguity and deliberately underspecified context.

Each public line is strict JSON with `id`, `group`, `phenomenon`, `language`, `text`, `focus`, zero-based `occurrence`, `gold_sense` (string, or `null` meaning **abstain is correct**), and a short editorial `rationale`. Repeated words may have different senses **in the same sentence**. UTF-8 bytes and codepoint offsets are kept exact; neither NFC normalization nor an invented segmentation gold label is introduced. Author judgments are **provisional editorial annotations**, not crowdsourced, linguistically certified reference labels. Re-review before using the scores for claims about Swedish understanding.

## Run public probes

```sh
python -m pip install -e .
python benchmarks/context_challenges/benchmark.py validate
python -m unittest tests.test_context_challenge_benchmark -v
# Producer writes one prediction per case; never use gold_sense as a model input.
python benchmarks/context_challenges/benchmark.py score --predictions /tmp/our_predictions.jsonl
```

Prediction JSONL schema (one per public case): `{"id":"sv-bila-01","predicted_sense":"drive"}` or `{"id":"sv-bila-01","predicted_sense":null}` for abstention. Predictions must cover the **complete fixed denominator**, with exactly one ID each; missing, additional and duplicate predictions fail closed. Output reports exact accuracy including abstention controls, accuracy and coverage on answerable cases, accuracy among selected cases, and contrast-group consistency. The `null` controls do **not** make an abstain-everywhere model successful: report clear-case coverage too. This is a fixed **challenge set**; do not fit, calibrate or tune prompts against the evaluated cases and then describe the same score as held-out accuracy. No trained predictor is included, so successful validation is **not** evidence that the tokenizer understands the examples.

## Use a private knowledge bank without publication

A private sibling repository can stream *question text only* directly into this tool, from a local checkout, for a byte/word-span integrity stress check. It never writes corpus JSON to a public repo or artifact:

```sh
# In your local PRIVATE question-bank checkout:
TOKENIZER_ENGINE_DIR=../tokenizer-engine node scripts/tokenizer-private-benchmark.mjs
TOKENIZER_ENGINE_DIR=../tokenizer-engine node scripts/tokenizer-private-benchmark.mjs --all
```

The private helper validates approved module membership, draft status and counts before streaming (no answer keys); it invokes the publicly versioned toolkit **locally**, passing a private JSONL stream through stdin:

```sh
python benchmarks/context_challenges/benchmark.py integrity --private --cases -
```

Private mode emits only `{"status":"pass","checked":N}` or a generic failure. It never logs rows, question IDs, answers, content hashes, paths or model-generated text. No private GitHub Actions, public CI job, PR description or downloadable artifact should receive the corpus or score details. Do not pipe private source through a hosted public benchmark dashboard. `.gitignore` is only accidental-commit protection, not an access-control mechanism.

**Important distinction:** the private bank's multiple-choice answer key is **not** a word-sense disambiguation annotation, and a passing byte-integrity check is **not** evidence of successful comprehension. An eventual *private* meaning-accuracy experiment needs separately reviewed span/sense/abstention annotations and a frozen train/development/test protocol. Keep these gold labels and every example in the private repository; only externally reviewed, suitably aggregated nonidentifying metrics should ever leave it. Maintain the bank's draft/publish-approval gates and separate human editorial review.
