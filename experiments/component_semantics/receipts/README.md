# EXP005 raw evidence handoff

The completed EXP005 grid has 32 runs: 5 neural arms × 3 seeds × 2 synthetic tracks (30 fits), plus one deterministic TF-IDF/LR reference for each track. Source was frozen before fitting at `4a3d0e2a52b99569554e0f87deb7e36f60f24fbb`.

**Raw receipt JSONs are currently distributed separately from this public Git PR.** They are not imported from the private classification repository and contain no external company texts or checkpoints. The 32 original JSON files were packaged in a reproducible 23,148-byte `exp005.tar.xz` archive. Archive SHA-256:

`40a4b1bd4af51848a944b8db940e11b64ad2a37e9e668fce18410320e21a4fbf`

The [public result index](../summary_005.json) pins each original raw receipt's own SHA-256, arm, track, seed and both-unseen counts. The index contains rounded/selected statistics and is not a replacement for the complete original per-cohort receipts.

To verify from the raw archive once it has been obtained from the separate handoff:

```bash
mkdir -p experiments/component_semantics/receipts
tar -xJf exp005.tar.xz -C experiments/component_semantics/receipts
python experiments/component_semantics/summarize.py
PYTHONPATH=src:experiments/component_semantics python -m unittest discover -s experiments/component_semantics -p 'test_*.py' -v
```

The auditor checks 32 unique completed fits, cohort supports, exact source hashes, model parameters, training steps, per-count loss/count reconciliation, and refusal of changed or missing evidence. If the archive has not been unpacked, five auditor tests explicitly **SKIP**, not PASS. The five non-auditor fixture/consumer controls remain executable independently. This is not complete repository qualification, independent dataset source-rights evidence or a production accuracy benchmark.
