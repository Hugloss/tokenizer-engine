# WSD005 — Source readiness: SweWiC 2.0

**Pre-download status:** publisher metadata checked **2026-12-14**;
publisher ZIP contents, archive member paths, source byte SHA256 and real
per-example JSONL layout **NOT YET OBSERVED** in this environment.
A direct retrieval attempt of the publisher ZIP failed in this workspace;
a 403/DNS/network error from one environment must not be interpreted
as a permanent publisher outage. Original data is not shipped with this
repository.

## Publisher and use terms

Gerlof Bouma, *SweWiC 2.0* (2023), Språkbanken Text,
https://doi.org/10.23695/cxtk-xe95;
https://sprakbanken.se/en/resources/swewic .
Published original ZIP: https://svn.spraakbanken.gu.se/sb-arkiv/pub/swewic/2.0/swewic.zip
The resource page describes a ~587.65 KB JSONL ZIP with a documentation
sheet, 4,486 train, 500 dev and 1,000 test pairs. Train/dev/test labels are
balanced (2,243/250/500 same-sense pairs), but differ in their source lexica:
Wiktionary for training, SALDO-linked for dev/test.

The formal license summary distinguishes **CC BY 4.0** for dev/test and
**CC BY-SA 4.0** for the *full train+dev+test package*. Even though the
download table abbreviates the ZIP row as CC BY, preserve the stricter
dataset-wide notice and verify actual archive documentation before downstream
distribution. The original source may contain rights notices and citations
that must be retained. No raw publisher sentence, model weight or proprietary
lexicon is to be committed as a result of these tools.

## Not interchangeable with morphological segmentation

EXP008 checks real Swedish word-formation boundaries (CoDeRooMor). SweWiC
checks **pairwise same-sense in two *different contexts***, where two
occurrences may have different inflected surfaces. Its annotations cannot be
promoted to ground-truth per-mention sense IDs, derivational rules or reviewed
synonym substitutions. WSD004's case-level synthetic risk numbers cannot be
directly compared with SweWiC binary accuracy.

Publisher offsets are zero-based, half-open **NFKC Unicode codepoint**
positions. They are *not* byte offsets. The source loader verifies raw UTF-8
bytes, exact characters at annotated spans and exposes both codepoint and
derived byte spans without rewriting text or silently normalizing.
An occurrence that does not match tokenizer-engine's Unicode-word regex is
retained and marked not router-compatible; do not silently drop it.

Publisher metadata attributes can reveal the target sense; the adapter
**drops all metadata** from model-facing objects. Exact test/validation text
must not be put into unsupervised vocab training or used to select a policy.

## Status transitions

- Level 0: publisher metadata only, supported schema + metric unit tests on
  authored fictional inputs. **No real Swedish model evaluation.**
- Level 1: original ZIP acquired, ZIP/member checksums, license, JSONL member
  names, source SHA256, all rows/labels/offsets audited. Expose surface overlap
  and exact cross-split duplicate diagnostics.
- Level 2: model fitted only on allowed training data, threshold selected only
  on dev, predictions frozen before test, strict model/sense inventory
  identities, original source receipt, paired metrics and negative controls.
- Level 3: independent external rerun, confidence intervals, source/domain
  failure analysis and reproducibility on 2 CPU cores.

The protocol and tests here only qualify Level 0 until real publisher bytes
are independently verified. An exact unit-test count is not a performance
metric and should never appear as a Swedish WiC accuracy.

## 2026-12-14 verified publisher-byte update

The historical pre-download status above is superseded by the completed
[Level 1 source audit](RESULTS_SOURCE_WSD005.md) and its
[SHA-pinned source receipt](receipt_WSD005.json).
All three original JSONL members were downloaded on an ephemeral GitHub
runner, audited for original binary hashes, exact nested `word.location`
offsets, literal `same_sense`/`different_sense` labels and full splits.

**Important restrictions remain:** exactly one dev/test duplicate pair,
clean test 999, router-compatible clean 997, 47 unsupported annotated
focus occurrences total; original bytes have not been added to the repo.
Original source acquisition did **not** make a language model more accurate.
The next semantic-model evaluation is a separate, preregistered effort.
