# SEM001 — Swedish semantic inference evaluation reference

Status: preregistered; no original-data fit or production change.

Base: 29e67a8e5a05f0bbc8752497099277d8148f1832.

## Source boundaries

Apply the [offline input requirements](ARCHITECTURE_BOUNDARIES.md) before
using any real archive. These SEM identifiers refer to sentence inference.

SweNLI publisher TRAIN fits models, DEV selects parameters, TEST remains sealed until qualification. SweDiagnostics is test-only. Verify archive digest, license, schema, split sizes and exact/reversed pair overlap before fitting. Do not publish private SNI or parts records.

## First implementation

Dependency-free nominal agreement and paired prediction reference, with explicit undefined alpha when expected disagreement is zero. Reject empty, mismatched and unknown labels. Verify against independent exact rational coincidence counts and all three-class length-three populations. Preserve failures and corrections.

## Later prediction study

Compare majority, premise-only, hypothesis-only, word and character TF-IDF, directional features and factorized semantic features. Use two CPU cores and three seeds where applicable; no heavy hosted CI. Record accuracy, macro F1, alpha, paired corrections/regressions and coverage. Tune on DEV only. No claim of domain transfer without authorized source-disjoint SNI and parts comparisons.
