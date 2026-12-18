# HISTORTH001 — Historical orthography and Scandinavian correspondence

Research protocol; no measured results yet. All examples below are authored development fixtures, not authenticated historical quotations. Dates are approximate metadata, not hard linguistic boundaries.

## Goal
Recognize meaning across historical and modern texts without destroying the original UTF-8 surface. Distinguish spelling, inflection, cognates, pronunciation and contextual sense. Swedish 1906 reform is one source of changes, not the origin of every listed variant.

## Development fixtures
| Source | Target | Scope |
|---|---|---|
| hwar | var | Swedish interrogative |
| hwad | vad | Swedish |
| hvem | vem | Swedish |
| hvilken | vilken | Swedish |
| af | av | Swedish |
| lif | liv | Swedish |
| bref | brev | Swedish |
| äfven | även | Swedish |
| öfver | över | Swedish |
| rödt | rött | Swedish |
| godt | gott | Swedish |
| qvinna | kvinna | Swedish |
| jern | järn | Swedish |
| hjerta | hjärta | Swedish |
| gingo | gick | inflection |
| äro | är | inflection |
| hafva | ha | spelling and inflection |
| aar | år | historical Danish/Norwegian |
| baat | båt | historical Norwegian |
| gaard | gård | historical Danish/Norwegian |
| haar | hår | historical Danish/Norwegian |
| blaa | blå | historical Danish/Norwegian |
| maal | mål | historical Danish/Norwegian |
| aal | ål | historical Danish/Norwegian |

## Authored sentence pairs
- Hwar är mitt bref? / Var är mitt brev?
- Han skref ett bref till sin vän. / Han skrev ett brev till sin vän.
- De gingo öfver bron. / De gick över bron.
- Hwad hafva de gjort? / Vad har de gjort?
- En qvinna stod vid dörren. / En kvinna stod vid dörren.
- Baaten ligger ved bryggen. / Båten ligger vid bryggan. (Norwegian to Swedish; translation, not pure spelling.)

## Negative and ambiguity controls
- Aaron, Aachen, Aalto: no unconditional aa replacement.
- Han var hemma / Var är han?: same surface, distinct grammatical senses.
- Norwegian rar versus Swedish rar: cognate-like spelling is not semantic equivalence.
- Danish by versus Swedish by: related but potentially different settlement meanings.
- Preserve unknown names, mixed-language input, punctuation, casing and decomposed Unicode.
- Historical-looking OCR errors must not be silently treated as genuine orthography.

## Experiment plan
1. Compare exact match, character n-grams, edit distance, explicit language/era-conditioned lexicon and learned character transduction.
2. Emit candidate forms, relation type, language, era, provenance and confidence; retain unchanged surface and abstain on ambiguity. Do not equate phonetic similarity with semantic identity.
3. Add contextual ranking using minimal pairs; compare with and without compound analysis.
4. Obtain independently reviewed historical/modern aligned passages from public-domain material. Investigate Litteraturbanken, Språkbanken Text, SAOB, Norwegian National Library and Danish historical dictionaries; verify individual licenses and provenance before redistribution.
5. Split by author/work, lexeme family and transformation family. Keep authored development cases separate from genuine held-out historical text.
6. Measure candidate recall@k, top-1 accuracy, false normalization, abstention coverage, context sense accuracy and exact UTF-8 round trip separately. Report per language, era and relation. Use two CPU cores for timed comparisons; retain all negative results.
7. Only claim semantic improvement after independent contextual evaluation. Do not change default tokenizer behavior until qualified.

## Integration
Keep historical recognition opt-in and separate from byte encoding, compound analysis, spelling recognition and contextual sense routing. Reuse candidate evidence rather than rescanning text. Downstream classification and EvalShot may consume the evidence without introducing classification dependencies into tokenizer-engine.
