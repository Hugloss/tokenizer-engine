# EXP008 training-only teacher implementation

27 December 2026. This prospective addition implements the strict-root H1
training path from the [protocol](PROTOCOL_008.md). Historical results stay
unchanged. No real-data fit or comparison is reported. The previous supervised
studies cannot supply an untouched evaluation cohort. Before fitting, require
separate EXP008 permission and source verification, a reviewed frozen inventory
and exclusions for prior exposure. Never lower the 50-compound and 50-control
test minimum to run this arm.

## Offline input contract

Use the TOK-D014 selection from data-index. Obtain the reviewed release
and three models through data-acquisition outside Git. Keep the software
and model notices with the originals. Use a separate CPU environment for
Sparv 5.3.1. Supply a trusted digest of the external acquisition manifest.
Never derive that expected digest from a bundle of unknown provenance.
Only load trusted model files. A class filter alone cannot make arbitrary
Python serialization safe.

The adapter checks the manifest, original digests, receipt binding and
installed compound module against the wheel. It calls Sparv's own compound
and ranking functions on each training surface separately. The source
lexicon is empty. The isolated-word protocol supplies no contextual POS
or gold lemgram, so the optional MSD argument is absent. This is the
word-only variant, without a POS pipeline or corpus adaptation.

Keep all ranked alternatives, their scores, lemgrams, full lookup status,
selected cuts and byte offsets. A full lookup hit is an entry in this
particular model, possibly a compound form. It does not certify OOV status
or agreement with the gold reading. Abstain on empty output, equal best
scores with competing cuts, nonliteral reconstruction, combining-mark cuts
and more than four parts. No lower-ranked fallback. No teacher evaluation
calls or validation/test queries in this path. Coverage stratification for
a future evaluation requires its own separate, privileged audit.

## Matched training

Use reviewed preflight records and aliases. Supply the precommitted input
manifest digest and the independently established permission reference
to `fit_matched`. The caller must enforce use restrictions and two-physical-core
affinity. Keep returned observations and weights private. The manifest binds
the reviewed records, not the original publisher files.

Re-certify the split before analysis. Require in-capacity training and
validation compounds and at least 50 in-capacity test compounds. Train once
per deduplicated surface per epoch, omitting gold partitions beyond four
segments equally in all arms. Use the EXP008 neural GapModel, same seeds
11, 23 and 37, vocabulary, initialization, Adam settings, batch order and
30 epochs across arms. Retain the gold segmentation NLL everywhere.
For the teacher arm add the mean negative log marginal probability at
the selected positive gaps per word, then average over the entire batch
with zero for abstentions. Use a fixed weight of one with no confidence
calibration or search. Unmarked gaps have no auxiliary negative label.
This avoids treating a compound analysis as complete derivational supervision.

The wrong-boundary control replaces the first cut with the first legal gap
absent from the predicted set, independently of gold. Keep the remaining
cuts and the number of exposures fixed. This perturbs the teacher and may
accidentally match gold. Omit the auxiliary term from both arms if no such
gap exists. Refuse a comparison with zero matched exposures.

## Checks

From this directory use the project source path and the chosen interpreter.

```sh
PYTHONPATH=../../src python -B -m unittest test_sparv_teacher test_preflight -v
PYTHONPATH=../../src python -B check_sparv.py "$PRIVATE_BUNDLE" --manifest-sha256 "$REVIEWED_DIGEST"
```

The optional smoke check uses authored strings only. Its output and the
one-update fixture exercise plumbing and cannot show a teacher benefit.
No additional dependency is needed for importing the tokenizer package.
