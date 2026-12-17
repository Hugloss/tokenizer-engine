# External historical evidence inventory

Source metadata reviewed; no corpus downloaded or benchmark executed.

- Swedish Diachronic Corpus: https://doi.org/10.23695/hcj3-ye70 (Pettersson and Borin; updated 2026-12-07). Broad dated text collection.
- Non-fiction subset: https://doi.org/10.23695/mj80-8e98 (651698 tokens, 29839 sentences, CC-BY-4.0 as listed). Source page https://sprakbanken.se/en/resources/svedia-secular-nonfiction-1800 lists works spanning multiple periods; do not infer date from resource name.
- HistCorp: https://sprakbanken-clarin.lingfil.uu.se/histcorp/ lists GaW 1527–1812 with normalized text and research-use terms. Verify exact redistribution rights before copying.
- https://github.com/coastalcph/histnorm README directly inspected: GaW 65571 tokens, historical/normalized two-column TSV, existing normalization baselines. Cite Bollmann 2019 https://aclanthology.org/N19-1389/ and original corpus. Attempt to fetch datasets/swedish-gaw.train.txt returned 404; actual path and split bytes remain unresolved.
- SALDO modern lexicon and SUC3 frequency corpus are identified in HistCorp normalization documentation; verify versions and licenses independently.

Qualification: freeze source URLs, checksums, license, author/work and passage dates, preserve upstream train/dev/test partitions, report seen/unseen source forms separately, retain unchanged tokens and name controls. Never fit vocabulary or transformations on evaluation labels. Compare identity, training-only memorization and learned edits before compound/semantic extensions. Separate OCR errors, spelling, inflection and translation. No raw corpus redistribution until terms verified. No accuracy claim from this inventory.
