"""Private, source-labelled distinct lexical entry controls (no semantics).

Only explicitly authorized editorial citation fields are interpreted. No
definition, paradigm, example text, source IDs or rows leave private memory.
Selection is source-only; inference lexicon availability is stratified after
freezing, never used to define identity or choose controls.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import xml.etree.ElementTree as ET
import unicodedata

from .compound_editorial_qualification import _verify
from .morphology_partition import _digest
from .morphology_source_preflight import _norm
from .morphology_development import TaskQuery
from .morphology_eval import evaluate_distinct_pairs
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer


@dataclass(frozen=True)
class LexicalEntry:
    word: str = field(repr=False)
    category: str = field(repr=False)
    identity: str = field(repr=False)
    article: str = field(repr=False)
    variant: str = field(repr=False)


def read_citations(raw, receipt_raw, *, receipt_sha):
    _verify(raw, receipt_raw, receipt_sha, "TOK-D069", "swe_swe.xml")
    import json
    if "lexical identity" not in json.loads(receipt_raw)["operator_use_scope"]:
        raise ValueError("separate lexical-identity scope required")
    root = ET.fromstring(raw)
    if root.tag != "Dictionary" or any(a.tag != "Article" for a in root):
        raise ValueError("unexpected editorial XML schema")
    grouped = defaultdict(set)
    counts = Counter()
    for article in root:
        counts["articles"] += 1
        lemma = article.find("Lemma")
        if lemma is None:
            raise ValueError("article has no lemma")
        word = lemma.attrib["Value"].replace("|", "").lower()
        # Exclude explicitly marked spelling variants, punctuation and
        # multiword entries. Distinct LemmaID, ArticleID and VariantID all
        # required; never infer equivalence from similar spelling.
        if (lemma.attrib["Variant"] or not word.isalpha()
                or not unicodedata.is_normalized("NFC", word) or not 4 <= len(word) <= 128):
            counts["ineligible_variant_or_surface"] += 1
            continue
        category = lemma.attrib["Type"]
        identity, variant = lemma.attrib["LemmaID"], lemma.attrib["VariantID"]
        aid = article.attrib["ArticleID"]
        if not (category and identity and variant and aid):
            counts["missing_identity"] += 1
            continue
        grouped[_norm(word)].add(LexicalEntry(word, category, identity, aid, variant))
    rows = tuple(sorted((next(iter(v)) for v in grouped.values() if len(v)==1),key=lambda r:r.word))
    counts["ambiguous_spelling"] = sum(len(v)>1 for v in grouped.values())
    counts["unique_citations"] = len(rows)
    return rows, dict(counts)


def freeze_pairs(rows, *, exposure, primary):
    """Match same publisher category, distinct entries, nearest spelling first."""
    exposure = {_norm(w) for w in exposure}
    counts = Counter()
    eligible = {}
    for r in rows:
        key = _norm(r.word)
        if key in exposure:
            counts["exposed"] += 1
        elif primary.partition_of(key) is not None:
            counts["primary_graph"] += 1
        else:
            eligible[key] = r
    deletes = defaultdict(list)
    prefixes = defaultdict(list)
    for w in sorted(eligible):
        for key in {w[:i]+w[i+1:] for i in range(len(w))}:
            deletes[key].append(w)
        prefixes[w[:3]].append(w)
    candidates = {}
    def add(a,b,rank):
        if a==b:return
        x,y=eligible[a],eligible[b]
        if (x.category!=y.category or x.article==y.article or
                x.identity==y.identity or x.variant==y.variant):
            return
        key=tuple(sorted((a,b)))
        candidates[key]=min(rank,candidates.get(key,rank))
    for key,words in deletes.items():
        for i,a in enumerate(words):
            if key in eligible:add(a,key,0)
            for b in words[i+1:]:
                if len(a)==len(b) and sum(x!=y for x,y in zip(a,b))==1:add(a,b,0)
    for words in prefixes.values():
        for i,a in enumerate(words):
            for b in words[i+1:]:
                if abs(len(a)-len(b))<=2:add(a,b,1)
    used=set()
    pairs=[]
    strata=[]
    for (a,b),rank in sorted(candidates.items(),key=lambda item:(item[1],_digest(item[0]))):
        ids={('article',eligible[w].article) for w in (a,b)} | {
            ('lemma',eligible[w].identity) for w in (a,b)} | {
            ('variant',eligible[w].variant) for w in (a,b)}
        if used.intersection(ids):continue
        used.update(ids)
        pairs.append((eligible[a].word,eligible[b].word))
        strata.append("edit_one" if rank==0 else "shared_prefix")
    return tuple(pairs),tuple(strata),{
        "eligible":len(eligible),"dispositions":dict(counts),"candidate_pairs":len(candidates),
        "pairs":len(pairs),"strata":dict(Counter(strata)),"pairs_sha256":_digest(list(zip(pairs,strata))),
        "source_distinct_identity_not_semantic_equivalence":True,
        "exposure_sha256":_digest(sorted(exposure))}


def score_pairs(pairs,strata,entries):
    """Compare bounded and productive; retain unknown/ambiguous/coverage."""
    report={}
    for profile in ("bounded","productive"):
        m=MorphologyAnalyzer(entries,rule_profile=profile)
        a=TaskQuery(m,"inflection")
        groups={"all":pairs,
                "edit_one":tuple(p for p,s in zip(pairs,strata) if s=="edit_one"),
                "shared_prefix":tuple(p for p,s in zip(pairs,strata) if s=="shared_prefix"),
                "both_citation_known":tuple(p for p in pairs if all(w in entries for w in p)),
                "at_least_one_citation_unknown":tuple(p for p in pairs if any(w not in entries for w in p))}
        report[profile]={name:evaluate_distinct_pairs(group,analyzer=a) for name,group in groups.items()}
    return report
