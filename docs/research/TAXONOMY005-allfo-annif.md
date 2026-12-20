# TAXONOMY005 — ALLFO and Annif research

> Historical research. Follow the [current ownership handoff](TAXONOMY006-ownership-handoff.md).

2026-12-17. Documentation only. Reconciled concurrent XBRL contract at 3fd686579a80f0f59d03a042a4e1eeacdb4b2431; both TAXONOMY004 documents retained.

## Recovered findings from previous cycle
- https://www.kansalliskirjasto.fi/en/services/yso-general-finnish-ontology and https://finto.fi/yso/en/?clang=sv : previous publisher review reported >30,000 YSO concepts, approximately 1,000 annual additions, approximately 50,000 KOKO concepts, CC BY 4.0 for YSO, RDF/XML, Turtle and Swedish MARCXML. These are prior publisher-reported figures, not measured snapshot statistics; recheck artifact metadata before use.
- Previous review identified singular/plural distinctions (balett versus baletter), part-whole relations, deprecated concepts, SKOS-XL and remote owl:imports. Verify against pinned export. Morphology does not imply semantic equivalence.
- https://huggingface.co/NatLibFi/FintoAI-data-YSO : previous review reported CC0 model repository and Swedish models, Annif 1.4.1. Corpus rights and exact model versions remain separate gates. https://github.com/NatLibFi/Finto-data/tree/master/vocabularies/yso is an uninspected source lead.

## New verified documentation findings
- https://annif.org/ : Apache 2.0 code; configurable vocabulary (SKOS/TSV), language analyzers, multiple ML backends, CLI and REST. Do not equate code license with corpus/model licenses.
- https://github.com/NatLibFi/Annif/releases/ : v1.5.0 release notes describe EBM (embedding candidate retrieval followed by trained ranking), dm_rerank (decision service rescoring), PyTorch neural ensemble. Pin exact versions before comparison. No source code or model execution in this cycle.
- https://annif.readthedocs.io/en/stable/source/annif.html : documented corpus interfaces include CSV/TSV/JSONL and full text directories, subject URIs and language-aware label conversion. Preserve ambiguous labels rather than assuming unique URI conversion.
- https://www.kiwi.fi/spaces/Finto/pages/175865984/Annif%2BFinto%2BAI%2BUsers : Swedish production leads include KB SwePub and Yle Finnish/Swedish news; Yle uses its own KOKO/Wikidata-based vocabulary. Other users include DNB and ZBW. Production use is not evidence of our accuracy improvement.
- https://www.kiwi.fi/spaces/Finto/pages/165380109/Finto%2BAI%2Ba%2Bservice%2Bfor%2Bautomated%2Bsubject%2Bindexing : describes Finna metadata training and full-text fine-tuning, MLLM/Omikuji/neural ensemble. This describes a service configuration, not necessarily the latest model release.
- https://jlis.fupress.net/index.php/jlis/article/download/437/430/445 : published modular architecture separates analyzer, vocabulary, prediction and evaluation.

## Proposed experiment
Keep tokenizer-engine lexical evidence separate from classification-engine supervised prediction. Compare unchanged baseline, TF-IDF, subword-aware retrieval, typed lexical matching, embedding candidate retrieval, supervised reranking and lineage-aware fusion. Match candidate budget and coverage, report recall@k before reranking and exact top-1 after reranking, macro F1 for rare classes, multi-label F1 only where task supports it. Fit calibration on validation only. Group by document/source/concept family and upstream lineage; freeze test. Two CPU cores, three fixed seeds, no heavy hosted CI. Record failures and negative results. YSO subject indexing is not SNI/Kontoplan classification; no direct label equivalence. Evaluate Finnish-Swedish vs Sweden-Swedish transfer separately. No production promotion.

## Offline SKOS acceptance cases (proposed, not executed)
Preserve distinct concepts sharing surface forms; singular/plural distinctions; typed part-whole and nontransitive related edges; no remote imports; trace deprecated concepts; report unsupported SKOS-XL predicates; preserve original label Unicode and language tags (artifact bytes separately hashed); deterministic ordering; deduplicate upstream assertions. Bound parsing and output. Record exact source URL, release, retrieval UTC, bytes, SHA256, attribution and permitted uses. No real artifact acquired.

## Post-review
Existing XBRL and Nordic documents unchanged. No source bytes, corpus rights clearance, model runs, code changes or measured improvements. Next inspect SwePub integration and Annif corpus manifests, then acquire rights-cleared pinned export and run synthetic importer tests.
