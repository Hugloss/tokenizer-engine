# External normalization comparators

See [input requirements and the failed lookup](EXTERNAL_EVIDENCE.md).

- Pettersson, Megyesi and Nivre (2013), Normalisation of Historical Text Using Context-Sensitive Weighted Levenshtein Distance and Compound Splitting.
- Bollmann (2019), A Large-Scale Comparison of Historical Text Normalization Systems: https://aclanthology.org/N19-1389/.
- HistCorp collection paper https://ceur-ws.org/Vol-2084/short5.pdf describes separate aligned training, tuning and evaluation files, SALDO modern lexicon and SUC frequency data.

Qualification plan: compare identity, memorizer, weighted edit distance, context-sensitive edits, compound splitting and joint recognition on the same frozen splits. Report seen/unseen source and pair metrics, unchanged-token false changes, coverage and candidate precision separately. Fit edit weights and lexicons on training only; tune on development only. Record source version, hashes and license before running. Do not equate normalization with semantic understanding. No new accuracy result or downloaded corpus in this cycle.
