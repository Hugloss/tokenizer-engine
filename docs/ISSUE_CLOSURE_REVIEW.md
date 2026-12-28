# Issue closure review for #171

This record covers pytest collection and research-suite isolation only.
It supersedes the testing figures in the earlier branch review for this
issue. The measurements below are for clean code commit
`94848f9c8a82ea0570418d9a5289b6b92d597da7` on 2026-12-28.
See the [verification commands](../README.md#pytest-scope-and-isolated-research-checks).
No experiment protocol, frozen hash, historical result or default model
policy changed.

## Collection and separate execution

The starting main checkout produced 120 collection errors. Collecting all
four trees on the reviewed commit found **2,259 unique tests in 289 files**
with zero collection errors. No testpaths restriction is used. A dev-only
install without research dependencies produced a setup error with the
required command. The dev group supplies pytest and the research extra
supplies neural and research libraries.

| Scope | Result |
| --- | --- |
| Package | 828 passed under both pytest and unittest |
| Tools | 97 passed under both pytest and unittest |
| Benchmarks and top-level experiment tests | 35 passed |
| Independent pytest dependency checks | 21 compiled byte matching, 23 finite state byte DP and 25 root connectivity passed |
| Five independent pytest studies | 50 compound allomorphs, 69 real Swedish fixture tests, 6 downstream, 8 correction and 7 expansion passed |
| EXP005 development | 7 passed. No historical qualification |
| Distribution | uv built the source distribution and wheel |

The three dependency checks and the five studies overlap the research
inventory. Do not add them to the collection total. The complete isolated
runner and pytest agreed on all 186 study-local modules and their 1,299
test counts, including ten embedded modules. Standalone benchmark tests
and the 21 top-level experiment tests are outside that study-local count.

## Isolated research verification

Both profiles requested 92 studies, executed all 122 planned suites
and reported no missing plans or empty modules. This includes separate
package checks and pinned historical replays. The 27 package plans account
for 244 focused test executions also covered by the package suite.

| Profile | Tests run | Passed plans | Partial plans | Failed plans | Exit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development | 1,538 | 112 | 0 | 10 | 1 |
| Full | 1,538 | 111 | 1 | 10 | 1 |

Development explicitly excluded the EXP005 historical module and recorded
zero skips. Full attempted the historical class. One unittest class-level
skip covered all five methods because the 32 external receipts were absent.
The seven other tests in that plan ran. No archive was downloaded.

Both profiles surfaced the same ten failed source or checkpoint checks.

- **Compound source mismatch** in adaptive_pair_fusion, exact_prefix_keys,
  siamese_lexical_embeddings and six_view_neural_fusion.
- **Spelling-variant source mismatch** in contextual_variant_retrieval,
  swedish_ascii_variants, swedish_initial_sound and variant_source_agreement.
- **Prior checkpoint mismatch** in automatic_context_roles and
  factorized_context_roles. The current NumPy differs from the historical
  requirement. This run does not establish that the dependency difference
  is the only cause.

The full runner used a single two-core worker. The development run used
two workers with disjoint CPU pairs and two numerical threads per process.
No timing comparison was made. Both used CPython 3.12.16, pytest 9.2.0,
Torch 2.16.0+cpu, NumPy 2.5.5, scikit-learn 1.10.0, SentencePiece 0.2.1,
Morfessor 2.0.6, protobuf 3.20.3 and threadpoolctl 3.8.0. No teacher extra,
publisher acquisition or real-data EXP063 run was needed.

## Reading the all-directory pytest output

The unfiltered working-tree run returned 1. Of 2,259 tests, 2,221 passed,
33 failed and five skipped. Pytest also counted 192 failed subtests, so
the terminal headline was 225 failures. There were no collection errors.
The affected directories were exactly the ten above plus the twelve studies
that the isolated verifier replays at explicitly pinned revisions. All
twelve of those historical replay plans passed in isolation. Running
pytest on current files cannot substitute for that replay. Do not refresh
receipt pins to make the working-tree checks pass.

## Integration of the additional evaluation tools

The counts above describe the #171 revision. The following additions
from the older branch have separate scope. Keep the shared import
isolation and complete collection checks instead of restricting pytest
to package tests. Keep the integrated [Sparv guard](../experiments/real_swedish/SPARV_ENVIRONMENT.md)
and its independent runtime identity checks.

- **#157** adds an independent receipt consistency checker. See its
  [historical summary and limits](../experiments/compound_allomorphs/AUDIT_INDEPENDENT_063.md).
  The real-data study remains on hold.
- **#158 and #159** add [caller-lexicon morphology](MORPHOLOGY_RELATIONS.md).
  Both still need separately authorized held-out measurements.
- **#162** adds an [occurrence-level sense-ID scorer](SENSE_ID_EVALUATION_PROTOCOL.md).
  An untouched sense cohort and independent receipt audit are outstanding.
  The segmentation split does not establish sense cohort eligibility.
- **#112** adds a producer and preserves the [reported public diagnostic](EVALSHOT_PRODUCER_RUN_2026-12-28.md).
  The model revision remains unattested. EvalShot owns scoring.
- **#163** adds an upstream serialization smoke test only. Downstream
  dependency and payload verification belong in the consumer repository.
- **#166** records the [later scope summary and caveats](PERMISSIONS_DISPOSITION.md).
  No training, retention or deletion status is inferred here.
