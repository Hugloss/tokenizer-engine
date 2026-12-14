# EXP008 pre-data feasibility certificate — strict root-family hash holdout

**Date: 2026-12-14.** This is an analytical result about the *frozen sampling algorithm*, **not a measurement on CoDeRooMor**. EXP008 still has **zero downloaded original CSV rows and zero model fits**. It follows `PROTOCOL_008.md` and `AMENDMENT_008_01.md`.

## Exact probability of retaining k distinct, independently hashed root families

The preregistered root-family assignment uses SHA256 prefix mapping with train probability 0.65, validation 0.15 and test 0.20. A word with **k independently assigned distinct root families** is retained in a given split only when all k hashes agree; otherwise it is excluded from the strict-root cohort.

| k distinct families | P(train eligible) | P(validation eligible) | P(test eligible) | P(excluded, mixed families) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 65.0000% | 15.0000% | 20.0000% | 0.0000% |
| 2 | 42.2500% | 2.2500% | 4.0000% | 51.5000% |
| 3 | 27.4625% | 0.3375% | 0.8000% | 71.4000% |
| 4 | 17.8506% | 0.0506% | 0.1600% | 81.9388% |
| 5 | 11.6029% | 0.0076% | 0.0320% | 88.3575% |

**Derivation:** `P(train)=0.65^k`, `P(validation)=0.15^k`, `P(test)=0.20^k`, `P(excluded)=1-(0.65^k+0.15^k+0.20^k)`. These are exact under independently distributed roots. **Repeated occurrences of one canonical root family have k=1, not k equal to the number of segments.** The data's reuse/correlation of roots creates dataset-wide clustering and may create large variance in realized support.

The 16,230 CoDeRooMor entries is the **publisher's all-word count**, not the denominator of compounds or distinct roots in each cohort. Multiplying 16,230 by 4% to assert a test-compound count would be **wrong**; the actual fraction of compounds, number of unique canonical families per word, duplicate analyses, ambiguous annotations and high-morpheme words are all unknown.

## Consequences before fitting

1. **High attrition is baked into the hash scheme.** At least 51.5% of independently hashed 2-root words are expected to be excluded; 3-root and 4-root words fare worse. This is a feasibility risk, *not an optimization speedup or a model loss*.
2. **The validation cohort is the critical bottleneck**: 2-root words have 2.25% same-validation-family probability; 3-root words just 0.3375%. If there are insufficient validation compounds, model selection cannot be qualified.
3. **Conditioning on eligibility changes the evaluated population.** A score on retained same-bucket compounds cannot claim broad Swedish compound generalization without reporting the full excluded population and mechanism/length distributions.
4. **Do not tune root hash salt or fractions after seeing scores.** If the frozen split cannot support required test and validation denominators, mark H1 **not qualified** and design a separately preregistered follow-on experiment. Moving roots by hand is test leakage, not a fix.
5. The split auditor should certify input identities, allomorph families, exact source counts and zero cross-bucket overlap, and fail closed on ambiguous surface analyses. It must not infer the original publisher CSV schema or compute fabricated publisher hashes.
6. Maintain a distinct *surface-disjoint known-root recombination* control. It answers a different, easier generalization question and must never be renamed strict root-disjoint.

## Verification level

The table was independently calculated from the exact formulas using standard-library arithmetic. It is an **analytical probability result conditional on independent uniform hash assignments**, not a fitted model, a corpus-derived support count, a new tokenizer algorithm, a measured speedup or evidence of better segmentation. No leaderboard entry is warranted for a performance improvement that was not measured.

**Next execution gate:** inspect and hash actual publisher CSVs in the source-acquisition owner, certify lexical-family mappings and exact cohort eligibility; only then run matched CPU experiments.
