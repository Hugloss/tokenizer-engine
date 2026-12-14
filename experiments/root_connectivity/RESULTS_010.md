# EXP010 — Root connectivity, leakage-free holdout feasibility and cluster-aware uncertainty

**Completed 2026-12-14.** The **original preregistered source** was frozen at commit `d3b2c58fd99f10836048084ccea15b538f06bbf4` before running the four scripted graph scenarios and two bootstrap conditions. All words, root families, segmentation labels and outcome differences were **fictional / authored**. **No CoDeRooMor original CSV was available**, no tokenizer/teacher was fitted, and no real Swedish word prediction, segmentation gain, or performance speedup is claimed.

## 1. Zero-exclusion component partition vs the frozen per-root hash

A strict root-disjoint split that retains every word must assign the full connected root cooccurrence component of each word to one partition. Conversely, whole-component assignments preserve strict root separation and retain every word. This is a graph-theoretic constraint, not a trained model.

The `EXP008` per-root hash primary protocol and this **separate exploratory EXP010** graph assignment create *different train/test distributions*. Do **not** substitute EXP010's potentially easier or differently covered cohorts for EXP008's frozen primary test.

| Frozen fictional scenario | Raw words | EXP008 per-root hash retains | EXP008 rejects | EXP010 whole-component assignment retains | Root components | Three nonempty sets possible without exclusions? |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 30 disconnected clusters (3 distinct roots and 12 compounds + 2 controls each) | 420 | 216 | 204 | **420** | 30 | Yes, structurally |
| Chain of 240 roots / 239 compounds / 10 controls | 249 | 125 | 124 | **249** | **1** | **No** |
| Hub + 100 leaf roots / 100 compounds / 10 controls | 110 | 73 | 37 | **110** | **1** | **No** |
| 100 singleton simplex words / no compounds | 100 | 100 | 0 | **100** | 100 | Yes, but no compound prediction cohort |

**Critical negative result:** **0/4** scenarios met the complete EXP010 exploratory support rule. For separated clusters, the component-hashed test has **72 compounds, only 12 root-lexeme controls and 6 independent clusters**; the preregistered minima are 50 compounds, 50 controls and 10 clusters. A higher retention count (420 vs 216) is not evidence that the benchmark becomes qualified.

For a **single connected root component**, there are no three nonempty root-disjoint partitions retaining every word: assigning any two of its roots to different partitions would exclude at least one compound/word connecting them. Chains and stars therefore produce full zero-exclusion retention but entirely in **one** partition and cannot support an ordinary train/validation/test evaluation.

### Post-run protocol qualification note

**Documented deviation:** The preregistered numeric assignment seed 1010 was **not applied**. The pre-run code instead used the fixed SHA-256 salt `EXP010-connected-root-v1|` with no numeric seed. The hashed cohort counts in the table are therefore **descriptive exploratory outcomes**, not the exact preregistered numeric-seed partition. The original source, raw receipt and all negative results remain frozen; see [AMENDMENT_010_01.md](AMENDMENT_010_01.md). The structural connectivity theorem and bootstrap seed 1011 are unaffected. No fully preregistered hashed cohort advantage is claimed.

## 2. Why word-level bootstrap uncertainty can be misleading

24 independent fictional root clusters × 10 compounds each = 240 words, all with the same held-out split rules but *synthetically constructed* paired A-minus-B boundary-F1 results.

| Fictional condition | Observed paired macro-F1 delta | IID word-bootstrap 95% interval | Root-component bootstrap 95% interval | Interval-width ratio |
| --- | ---: | ---: | ---: | ---: |
| Within each root cluster, all 10 words share the same A/B effect (alternating clusters) | 0.0000 | [-0.1250, +0.1250] | **[-0.4167, +0.4167]** | **3.33× wider** |
| Within each root cluster, five words favor A and five favor B | 0.0000 | [-0.1333, +0.1333] | **[0.0000, 0.0000]** | **0×** (narrower control) |

Both use seed **1011**, 2,000 paired bootstrap resamples and the same 240 fictional words. The cluster procedure draws complete disconnected root components with replacement and reports the **word-weighted** difference in per-compound word boundary F1, avoiding the false assumption that repeated root families are independent words.

**The direction is not universal:** the deliberately within-cluster-balanced negative control yields a *narrower* cluster interval. The result is not a claim that the cluster method always widens intervals or has correct real-corpus coverage; root-disconnected components need not be statistically independent due to shared publishers, genres, annotations or sources. A single connected root component or fewer than **10 compound-bearing clusters** returns the observed difference but **no CI**, with explicit reason `too_few_independent_clusters`.

## 3. Reusable experimental API and safeguards

- `connected_row_groups(root_sets)`: exact public reusable root cooccurrence connected components, checked against a separate brute-force BFS oracle on **343** enumerated three-row graphs.
- `audit_connectivity(words, aliases)`: consumes only reviewed EXP008-style records, uses reviewed root/allomorph identities, fails on ambiguous homographs, Unicode/identity failures and malformed word formations. Returns canonical root families, full original-source IDs, unique surface counts, component sizes, compound/control support, deterministic exploratory assignments and immutable input manifest SHA-256.
- `component_bucket(roots)`: fixed, versioned SHA256 component hash; does **not** score-fit or retune a split to observed labels.
- `cluster_bootstrap_delta(rows, a, b)`: admits exactly the same per-word predictions as the earlier EXP008 scorer, including explicit abstentions, and reports paired cluster resampling or an unqualified CI reason. No model predictions are generated by this module.

These are deliberately in `experiments/root_connectivity/` (standard-library only), not promoted to the public `tokenizer_engine` root API. No `classification-engine` imports, training side effects or downloaded corpora.

## 4. Replay and integrity

The exact complete **8,353-byte** source-anchored JSON receipt is preserved losslessly as [`receipt_010.json.xz`](receipt_010.json.xz), **1,468 bytes**, compressed SHA-256 `72e002055f237a8682829b4da9d036644ec49423c30a38639537634636a6cd1f`; original SHA-256 `51e2994f915de52c423b351e8698110fa2ce53460fd22c4635600b62ce18884b`.

[Independent receipt auditor](audit.py) bounds decompression, authenticates the evaluated Python source/receipt SHA-256s, recomputes count invariants and replays all graph and CI outcomes; six corruption, tampering and missing-source checks preserve the negative controls. Original source was frozen at `d3b2c58`; see [machine verification](VERIFICATION_010.json) for exact identities and commands.

**25/25 focused tests passed twice** under `PYTHONHASHSEED=0` and `123`, exactly CPU affinity `[0,1]`, Python 3.13.5; 0 failures, errors or skips. This includes 19 graph/stats tests, 6 receipt/auditor tests. No hosted Actions, no heavy GPU/CPU fitting. **Full repository qualification remains outstanding**.

```bash
PYTHONPATH=src:experiments/real_swedish:experiments/root_connectivity \
 taskset -c 0,1 python -m unittest discover \
 -s experiments/root_connectivity -p 'test_*.py' -v

PYTHONPATH=src:experiments/real_swedish:experiments/root_connectivity \
 taskset -c 0,1 python experiments/root_connectivity/audit.py
```

## Interpretation and follow-up

**Positive engineering outcome:** exact, reusable root-connectivity audit and a cluster-aware inferential diagnostic exist and pass verified controls. This avoids conflating many repeated root forms with many independent test examples. No speedup was measured and no tokenizer was demonstrated better.

**Negative/inconclusive results preserved:** giant component makes zero-exclusion three-way holdout impossible; separate components retain more words but may fail minimum split support; cluster CI is not always wider; real Swedish component distributions and source-use permission remain unknown.

The original real-Swedish EXP008 protocol is still frozen. The source-acquisition blockers remain [data-index #446](https://github.com/Hugloss/data-index/issues/446) and [data-acquisition #562](https://github.com/Hugloss/data-acquisition/issues/562). Any future application to CoDeRooMor must separately certify the source CSV SHA-256, canonical root families, lexical sense ambiguity, publisher rights, strict split supports and independence assumptions **before fitting**. No real-data benchmark is being substituted here.
