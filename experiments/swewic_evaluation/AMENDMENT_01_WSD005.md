# WSD005 Amendment 01 — source-observed schema reconciliation

**Recorded after original public publisher bytes were first acquired and
before adapting the parser or running any model benchmark.** This is a
correctness amendment to the source reader, **not** a change to the original
hypothesis, train/dev/test split, model/prediction policy, or success criteria.

## Pin and provenance

Publisher ZIP SHA256 `5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`,
verified on an ephemeral GitHub Python 3.11 runner, original URL
`https://svn.spraakbanken.gu.se/sb-arkiv/pub/swewic/2.0/swewic.zip`.

Observed original JSONL member hashes:

| Split | Members (publisher archive) | SHA256 |
| --- | --- | --- |
| train | `swewic/swewic_train.jsonl` | `d1fc3bcf3444d57132a11d12c065d23eb890c4cae1f3bdc241f533dbc3063ea7` |
| dev | `swewic/swewic_dev.jsonl` | `42c7bf8deee24c2aa806fc40d5054a8d47d6fc9b5a73a8331d8f1ac7e356b9e7` |
| test | `swewic/swewic_test.jsonl` | `48bad7e8309b62b78597514e31fa18c58b43834d0a709585fcf5d726299fd6e1` |

The first full-source attempt failed closed on record `train:1` because
its gold label was **not a JSON boolean**. Subsequent read-only inspection
of the *full* original member files confirmed labels are **strings**
`"same_sense"` and `"different_sense"` (balanced respectively
2243/2243 train, 250/250 dev and 500/500 test). The actual top-level
record keys are `first, second, idx, label, meta`. Focus-word objects
contain `text` and **`location` nested object**, not the flat
`word.start`/`word.stop` originally inferred from prose metadata.
Original focus contexts were NFKC-normalized at source-inspection time.

**Adaptation required:** inspect nested `location` keys without printing
sentences, implement strict parsing of the observed layout and labels,
continue rejecting unknown labels and invalid offsets, and preserve
`idx` for source provenance without exporting `meta` as a model feature.
Re-run the unchanged full source counts, SHA/offset/label audit and
independent corruption controls. A unit-test fixture with boolean gold
cannot be treated as representative of this publisher's real JSONL schema.

No real-model predictions, semantic scores or license changes have been made.
This failed acquisition *schema* test is retained as negative implementation
evidence. The source bytes are not committed to this repository.

The subsequent source-inspection run confirmed the nested focus bounds
are precisely `word.location.start:int` and `word.location.stop:int`
in **all 5,986 observed records on both sides**. Each record has top-level
`idx` and `meta`, retained out of the model-facing source representation.
The corrected reader requires the nested location object and literal
`same_sense`/`different_sense` labels; it rejects the initial flat/boolean
fixture layout rather than accepting two incompatible gold schemas silently.
