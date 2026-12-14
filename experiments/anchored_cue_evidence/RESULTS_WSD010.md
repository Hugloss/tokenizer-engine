# WSD010 — Context-anchored reviewed cues for conservative sense routing

**Administrative identifier note:** The originally frozen experiment and raw receipt objects identify themselves as EXP050. This study is now indexed as WSD010 to avoid concurrent unrelated EXP050 experiments. See [the immutable-history correction](AMENDMENT_WSD010_01.md); source bytes, controls and observed outcomes are unchanged.

**Original experimental outcome:** The opt-in source-anchored evidence
provider passes its prespecified authored multi-occurrence + abstention
criterion. This is a **controlled synthetic semantic capability**,
not a trained Swedish semantic model or a generalization estimate.

## Frozen protocol and original source provenance

The [protocol](PROTOCOL_WSD010.md), [29 reviewed but provisional fictional cue
declarations](rules_050.json) and [44 independently worded, first-party
authored sentence/occurrence labels](cases_050.jsonl) were committed in
that order **before** the new implementation or first measurement.
The public BENCH046 gold set and any private question bank were **not**
used for rule development, fitting, tuning or scoring in this experiment.

- Source baseline `main`:
  `3d813620c10a06d92f3c8e87422bb653d5f7a949`.
- Exact measured GitHub workflow checkout:
  `6b851bb1efd128f96e57078e67e0241f829adef1`.
- [Completed original two-seed qualification #49398352925](https://github.com/Hugloss/tokenizer-engine/actions/runs/49398352925):
  **SUCCESS**, Python 3.11.18; two separate processes with
  `PYTHONHASHSEED=0` and `123`, identical complete predictions.
  No CPU speed comparison is claimed.
- Rule source SHA256:
  `e228e7d6cba224b42b19eac40b580f6c3a6ba3d2603dd8bb7aa3c6fbef9c0778`.
- Case source SHA256:
  `140e4a1658d8ccc92822ff3dd5699b39495b493aa423610e681033109fb92774`.
- Original complete prediction-outcome SHA256:
  `9d909a3260445b9b0527e4bb20e2a64dc2220b51d6ee7bdb8b4d36eab8257d7d`.

The frozen benchmark receipt field `checkout` records the original
**baseline main**, not the workflow head; the measured Git HEAD is
correctly pinned separately above and in the auditor. This distinction
avoids falsely re-labeling historical source evidence.

The [seed-0](receipt_WSD010_seed0.json) and
[seed-123](receipt_WSD010_seed123.json) **complete original receipts**
retain **all 44 case-level labels and predictions**, abstentions,
WSD001 selection reasons, source SHA256s, exact mention/cue Unicode and
UTF-8 byte positions, matched family evidence and all negative cases.
The independent [auditor](audit.py) validates original Git source
bytes and all full-denominator metrics and rejects modified prediction
observations. Data are wholly first-party authored; no third-party
lexical publisher data or model binaries were downloaded.

## Three equal-inventory, fixed-threshold experimental arms

All comparisons use the **same 29 cue rules** and the **original
WSD001** `route_evidence` with unchanged thresholds:
minimum score 2, margin 1, two declared source families, per-family
cap 3. The global control intentionally matches those cues anywhere in
the document without source-mention locality; it is an intentionally
weak *leakage demonstration*, **not a state-of-the-art or trained
baseline**. The anchored arm preserves original same-surface mention
barriers, comma/period/other punctuation boundaries, ordered
multiword cues and explicitly approved compound-suffix clues.

| Prespecified fixed 44-case authored cohort | Abstain all | Global cues | Anchored cues |
| --- | ---: | ---: | ---: |
| Exact correct (including abstain) | 8/44 | 28/44 | **42/44** |
| Correct among 36 answerable | 0/36 | 20/36 | **34/36** |
| Answerable selected coverage | 0.0% | 58.3% | **94.4%** |
| Selected answerable accuracy | Undefined | 95.2% (20/21) | 100% (34/34) |
| Correct among 16 repeated-occurrence cases | 0/16 | 1/16 | **15/16** |
| Correct ambiguous-context abstentions | 8/8 | 8/8 | **8/8** |

Both independent seeded processes returned the **same entire 44-row
outcome digest** and passed the original guard:
anchored > global on repeated-occurrence cases and zero forced answers
in the eight ambiguous controls. The source-neutral library exposes
the original derived evidence through its public API; no original
router, approved synonym template, tokenizer, or language model was
modified.

### Negative and incomplete evidence

**Two original file-sense cases were not solved**, both correctly
left undecided (not counted as correct answerable predictions):

- `a050-001-fil`: `laddade hon upp` inserts an intervening
  pronoun inside the reviewed contiguous `laddade upp` phrase.
- `a050-011-fil`: a second such discontinuous digital-file phrase
  appears in a sentence containing an additional conflicting dairy
  interpretation, so the conservative selection abstains.

Do **not** retune the frozen EXP050 cue sources or metric threshold
to make those errors disappear. A separate preregistered study would
be required to test flexible-order/discontinuous patterns, negation
and their false-positive controls. The `100%` selected accuracy is
only 34 deliberately authored selected examples and **is not a
statistical estimate of natural language precision**. The separately
worded examples and rules were authored within one controlled project,
not obtained as a blinded, author-independent corpus; this is **not a
source-disjoint semantic holdout**.

## Engineering decision and strict limits

Expose `compile_cue_rules`, `collect_cue_evidence` and
`route_cue_evidence` as **opt-in reviewed evidence adapters**.
Meaning remains chosen by WSD001's conservative independent-family
threshold/margin logic, including abstentions. Caller-declared
cue sources, family independence and suffix boundaries are
*not independently certified*. The method does not choose or invent
synonyms, create training labels, normalize the original surface,
replace text automatically, or turn a compound segment into an
attested sense. Actual expansion still requires original
`render_approved` and separate reviewed exact-form templates.

No real Swedish publisher labels, model generalization, calibrated
semantic uncertainty, real compound-boundary accuracy, causal
language-model improvement, production vLLM throughput or peak
process memory improvement is established. The original source SHA,
frozen baseline score, failed examples and all per-case negative
outcomes remain available for post-review.
