# EXP063 schema-mapping amendment — CoDeRooMor v.01 lemgram view

**Frozen 2026-12-27, before any arm was scored on gold rows.** Written
after inspecting the CSV headers and a bounded sample (≤100 rows per
file) of the admitted originals (`ADMISSION_063.md`). This is the
schema amendment `PROTOCOL_063.md` requires; it does not edit the
frozen protocol. No publisher rows are reproduced here.

## Input

- Lemgram view, UTF-8 with BOM
  (read as `utf-8-sig`), CRLF records, 16,230 data rows. Only the
  columns `Lemgram`, `Analysis`, `Segmentation`, `WordForm` are used.
  Sense, POS, RealRoot, CEFR and corpus-frequency columns are not
  inputs to conversion or scoring.
- The morpheme view is not needed for boundary conversion; its
  per-morpheme frequencies are not used in the primary arms
  (protocol lexicon weights come from training rows only).

## Surface

The surface is the `Lemgram` value up to the final `..` suffix. Underscores in a `Lemgram` mark
word boundaries in multiword expressions; hyphens are literal surface
characters. All 16,230 surfaces are NFC; a non-NFC surface is
excluded from conversion rather than rewritten.

## Segment mapping (from `Analysis`, `kind:form` list)

| Analysis kind | Converter kind | Notes |
| --- | --- | --- |
| `r` | `root` | Annotated root form. |
| `p` | `prefix` | Derivational prefix. |
| `s` | `suffix` | Derivational suffix. |
| `i` | `suffix` | Inflectional ending. |
| `f` | `binding` | Binding morpheme; attaches to the left piece, matching the lattice linker convention. Observed forms: `s` (827), `e` (100), `o` (78), `a` (27), `u` (19), `i` (16), `j` (9), `n` (5), `t` (3), `es`/`er`/`en` (few). |
| `rs` | `suffix` | Trailing real-root variant (3 rows); not a compound boundary. |
| `?` | excluded | Unknown analysis (97 rows). |

`Segmentation` must list exactly the same forms in the same order;
otherwise the row is excluded (`segmentation_mismatch`). A row is
converted with `case_insensitive_alignment=True` throughout: gold
segment forms are lowercase stems while some surfaces carry an
initial capital (424 rows). Positions are
unaffected by case and the surface is scored as-is.

## Cohorts (from `WordForm`, supplied explicitly)

- `compound` → compound cohort, requiring at least two `r` segments
  (15 such rows are excluded; the rest of the `compound` rows with
  fewer roots fall under `empty_analysis`).
- `root_lexeme` → simplex cohort.
- `derivation` → derivation cohort.
- `lexicalized_form`, `unknown`, `abbreviation` and empty `WordForm`
  are excluded and inventoried (most `lexicalized_form` rows are
  already excluded as multiword; see the inventory below).

The explicit cohort is passed to `exp063_runner.normalize()`, so the
structural fallback never fires on gold rows.

## Gold lexeme sequence

The lexeme of a root is **the annotated root form itself**
(`lexeme == form`). The lemgram view records surface stems, not citation forms, and no per-root citation
mapping exists in the admitted file (`RealRoot` is a single optional
per-row field and is not used). Exact-lexeme scoring therefore
compares predicted piece lexemes against these stem forms; the
protocol lexicon contains training annotated root forms for exactly
this reason. This is the judgement call the protocol anticipated.

## Mechanism labels — observable limits

Because gold lexemes equal gold forms, the form/lexeme contrast in
`normalize()` cannot identify vowel drops, final-`a` replacement or
degemination from gold rows. The only annotation-observable
mechanisms are the binding labels derived from `f` segments
(`s_link`, `e_link`, `a_link`, `binding_<form>`). Consequences,
decided here before scoring:

- A1 (`allow_a`) has an observable target stratum (`f:a` rows).
- A2, A3 and A4 have **no annotation-observable target stratum**;
  they are evaluated on the overall paired A5/A0 comparison and the
  simplex guard, and are reported diagnostic-only for target-stratum
  purposes (support unobservable, not merely <30). Their per-family
  gates in `PROTOCOL_063.md` cannot be applied as written; a family
  passing only on overall evidence is a candidate for a separate
  decision, not a protocol promotion.

## Exclusions and inventory

Rows are never silently repaired or dropped from the report. The
converter inventories every exclusion with a reason. Verified
inventory on the admitted file (2026-12-27, converter run into
private storage): 13,815 converted of 16,230 input rows;
`empty_analysis` 723, `multiword` (underscore surfaces) 1,454,
`hyphenated` (literal hyphens in the surface that `Analysis` forms
do not represent) 41, `unknown_kind` 84, `segmentation_mismatch` 3,
`compound_lt_2_roots` 15, `wordform_lexicalized_form` 55,
`wordform_unknown` 3, `wordform_empty` 37.
Duplicate surfaces (1,598) are handled by `exp063_runner.prepare()`:
identical held-out annotations deduplicate; conflicting annotations
are counted ambiguous and excluded from primary scoring. Alignment
is additionally enforced by `normalize()` (`Unalignable`); the
converter does not pre-filter on join equality beyond the
`Segmentation` cross-check above, so alignment failures surface in
the runner inventory as well.

## Lexicon constraint

`CompoundTokenizer` requires `min_lexeme_length >= 2`, so
single-character training forms are excluded
from the protocol lexicon; the leakage assertion applies the same
filter. This is a package-contract constraint, not a data judgement:
such constituents are scored as unknown, as they would be for any
consumer of the package.

## Freeze order

This amendment → gold converter (tested on authored fixtures only)
→ validation runs → one test run. The converter reads only the
admitted originals in private storage; its tests use fictional rows
and commit no publisher text.
