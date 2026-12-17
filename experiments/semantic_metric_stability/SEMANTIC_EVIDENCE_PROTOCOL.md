# EXP062 follow-up — independent semantic evidence

Preregistration extension; no new measurements. Existing 32-row diagnostic is viewed and retained unchanged.

## Comparison
Use identical family-disjoint TRAIN/DEV/TEST rows for character-only, independently sourced semantic-only, character+semantic, and coverage-aware character+semantic. Freeze resource revision, license, checksum, preprocessing and split before fitting. Candidate resources: Swedish fastText vectors and SALDO lexical relations; availability, licensing and suitability not yet verified. Do not construct TEST resource entries from gold labels. Report external resource exposure separately from supervised training overlap.

## Evidence contract
Distinguish exact lookup, inferred subword vector, missing vector and invalid vector. Missing is not negative evidence. Compare support/support, exclude/exclude and both cross-role directions symmetrically. Report homophones and related non-equivalent activities separately. No automatic synonym expansion based solely on cosine.

## Evaluation
Use fresh independently annotated families, including semantically related words with low character overlap, compounds with shared heads but different activities, and contextual polarity contrasts. Keep unsupported cases separate from answerable OOV. Include full, partial, missing and deliberately corrupted resource coverage as separate controlled conditions. Freeze corruption rules before evaluation; never treat corrupted resource results as natural language accuracy.

Report macro family accuracy, answerable accuracy counting abstention as incorrect, coverage, selective risk, unsupported false acceptance, Brier and log loss. Use DEV only for hyperparameters and thresholds. Report paired family-level uncertainty and all negative results. Two CPU cores; no hosted training CI. No production promotion on synthetic evidence.

## Audit gates
Verify source and resource digests, independently reconstruct row-level metrics, check pair reversal and missing-evidence fallback, and repeat deterministic execution. Existing EXP059 reconstruction and full EXP062 suite remain outstanding. This extension does not supersede PROTOCOL_062.md.
