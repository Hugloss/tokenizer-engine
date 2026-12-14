# SEM001 — Measuring compounds, metaphors and synonyms as meaning choices

**Primary objective: semantic correctness, not speed or token count.**

The tokenizer project previously improved byte/reversible segment handling and
context reuse, but those achievements do not establish whether an analyzer
understands *what a compound or figurative sentence means*.

SEM001 adds an **authored, versioned 36-case Swedish multiple-meaning challenge**
with separate accuracies for compound interpretation, literal vs figurative
meaning, and sense-appropriate paraphrase. Each task contains exactly **12**
cases: five correct candidate A, five candidate B, and two deliberate
underspecification cases where **abstention** is the gold decision. The cases
were frozen *before scorer implementation* in
[protocol](../benchmarks/semantic_choices/PROTOCOL_SEM001.md) and
[original JSONL](../benchmarks/semantic_choices/cases.jsonl).

This is **first-party editorial diagnostic data**. It is not independently
validated annotation or a claim about real Swedish model generalization.

## Use it

~~~bash
python -m pip install .
python benchmarks/semantic_choices/benchmark.py validate
python benchmarks/semantic_choices/benchmark.py baselines
# External model creates predictions separately, from only text and options,
# never from the gold_choice or rationale. Every ID must appear exactly once.
python benchmarks/semantic_choices/benchmark.py score \
  --predictions /tmp/our_semantic_choices.jsonl
~~~

One example prediction JSONL row:

~~~json
{"id":"cmp-01","predicted_choice":"a"}
~~~

Use JSON null to abstain:

~~~json
{"id":"met-11","predicted_choice":null}
~~~

Do not submit missing cases to improve selected accuracy. The scorer
rejects missing, extra or duplicated IDs. The source fingerprint and full
original denominator are retained.

## What is actually measured

A case contains an original Swedish sentence and exactly one original
whole-word focus occurrence (by ordinal), two **meaning options** and
an answer A/B/abstain. The choices are about **semantic interpretation**,
not the number of tokens or bytes emitted. For example:

| Phenomenon | Example contrast | What can go wrong |
| --- | --- | --- |
| Compound | A rödhake is a bird, not a red hook | Correct segmentation but incorrect lexicalized meaning |
| Compound | Hårddisk refers to data storage | Literal component semantics do not generalize |
| Compound | Glasskål can be construed via material or purpose | Overconfident choice without enough context |
| Metaphor | Kasta in handduken: give up vs physically throw a towel | Force figurative or literal meaning across all contexts |
| Metaphor | Kalla fötter: hesitate vs feet chilled by water | Ignore nearby causal evidence |
| Synonym/sense | Doktor: physician vs academically qualified person | Use one synonym for every occurrence |
| Synonym/sense | Mus: computer peripheral vs animal | Equate related words instead of selecting the right sense |

This does **not** test whether the written paraphrase would preserve Swedish
grammar if substituted mechanically. Surface-inflection and whole-phrase
rewrite safety are separate tasks (WSD001, WSD003, WSD009).

A fixed scorecard provides:
- Micro exact and macro-by-phenomenon accuracy (abstention included).
- Accuracy on clear cases, answerable coverage and accuracy among selected.
- Abstention-control accuracy, number of **unsafe selected ambiguous** cases,
  wrong confident clear selections and total confident errors.
- Balanced A/B accuracy and complete contrast-group correctness.
- Raw per-phenomenon counts so small denominators cannot be hidden.

Three **label-free** references must accompany evaluations:

| Static control | Correct / 36 | Accuracy | Why it is inadequate |
| --- | ---: | ---: | --- |
| Always A | 15 | 41.67% | Gets all candidate-B cases wrong and guesses on ambiguous cases |
| Always B | 15 | 41.67% | Symmetric failure |
| Abstain all | 6 | 16.67% | Avoids unsafe guesses only by refusing every answer |

A "gold oracle" used in unit tests to confirm scorer arithmetic gets 36/36,
but **it is not a model**, must never be reported as a learned accuracy.

## Evaluation integrity and limitations

SEM001 is a public authored fixture, so viewing its labels or adapting a
prompt/model to these specific 36 sentences turns subsequent numbers into
**in-sample diagnostics**. Even an untouched model scoring 100% on SEM001
would not prove general Swedish meaning comprehension. The small number of
examples requires independent review and larger rights-cleared validation.

A genuine promotion gate should freeze a **different source/lemma-disjoint**
train/dev/test cohort, include real natural utterances with multiple
annotations and adjudicated ambiguous gold, guard against overlap with this
public file, and report selective risk and paired confidence intervals.
Comparisons with historical SweWiC WSD006 538/999 and 542/999 cannot be
interpreted as improvements on the same task: WiC is binary *same sense
between contexts*, while SEM001 is *choice between proposed senses*.

Recommended future input families after independent license review:
SALDO / Swesaurus for word-sense and synonym candidate generation; SweFN
for semantic frames and figurative context; rights-cleared Swedish compound
annotations for segmentation and compositional interpretation. Never
publish a private learning-knowledge-base original, label or derived row
in this public repository or a CI receipt.

No pretrained model, dictionary, real corpus or private source is bundled
with this benchmark. It is safe to run on CPU-only Python.
