# External resource inventory (EXP062)
Documentation inspected; artifacts not downloaded or checksummed.
- Swedish fastText Common Crawl + Wikipedia: https://huggingface.co/facebook/fasttext-sv-vectors ; 300 dimensions, CBOW, character 5-grams, CC BY-SA 3.0; binary listing 7.24 GB. Text-format distribution documented at https://github.com/facebookresearch/fastText/blob/main/docs/crawl-vectors.md .
- Swedish Wikipedia fastText: https://dl.fbaipublicfiles.com/fasttext/vectors-wiki/wiki.sv.vec ; 300 dimensions, skip-gram, CC BY-SA 3.0 per https://fasttext.cc/docs/en/pretrained-vectors.html .
- SALDO: https://sprakbanken.se/en/resources/saldo ; semantic network, morphology and compound analysis; attribution/share-alike licensing, verify exact release terms before redistribution. Semantic links are not necessarily synonym equivalence.
- Swedish embedding inventory: https://www.sprakbanken.se/en/resources/embeddings .
First experiment: stream exact-lookup text vectors for frozen vocabulary, record original artifact SHA256, source revision, extraction rules, normalized-key collisions and missing words. No inferred subword vectors in this arm. Compare independently against character baseline and retain all failures. Do not commit resource bytes or derived vectors until license obligations are reviewed. No new fits or accuracy measurements.
