"""Private editorial boundary references and morphology-aware development policy.

No source text, identifiers, per-word predictions, training or fitted weights.
The two author-labelled sources retain separate denominators.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
import json
import unicodedata
import xml.etree.ElementTree as ET

from .compoundpiece_qualification import Reference, _totals
from .morphology_partition import _digest
from .morphology_source_preflight import _norm
from tokenizer_engine.compounds import CompoundTokenizer, CompoundAnalysis, CompoundPiece
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer, _DERIVATIONS
from tokenizer_engine.productive_morphology import _EXTRA_DERIVATIONS, _LEGACY_OUTPUT

# Reuse the implementation's suffix inventories, not a second language table.
_SUFFIX_OUTPUT = {**_LEGACY_OUTPUT, **{s: targets for s, _, targets, _ in _EXTRA_DERIVATIONS}}
GUARDED_ARMS = {
    "guarded_conservative": ("conservative", 3, True),
    "guarded_allomorphs": ("allomorphs", 3, True),
    "guarded_cautious": ("cautious_edits", 3, True),
    "guarded_cautious_strict": ("cautious_edits", 2, True),
}


@dataclass(frozen=True)
class GuardedCompound:
    """Experimental abstention: plausible morphology is not compound proof.

    Retain a single unsplit surface when any derivation analysis exists, when
    a whole-form inflection is supported, or when a productive derivational
    ending competes with the split. Ending-only evidence is a conservative
    veto, never an asserted morphological relation. No default changes.
    """
    compound: CompoundTokenizer
    morphology: MorphologyAnalyzer
    entries: object = field(repr=False)
    min_suffix: int = 3
    guard_inflection: bool = True

    def analyze(self, word, *, top_k=1):
        if top_k != 1:
            raise ValueError("experimental top-1 policy only")
        original = self.compound.analyze(word)[0]
        if not original.is_compound:
            return (original,)
        derivation = self.morphology.analyze_derivation(word)
        inflection = self.morphology.analyze_inflection(word)
        pos = self.entries.get(word)
        competing_ending = any(
            len(s) >= self.min_suffix and len(word) > len(s) and word.endswith(s)
            and (pos is None or pos in outputs)
            for s, outputs in _SUFFIX_OUTPUT.items())
        if (not derivation.unknown or competing_ending or
                (self.guard_inflection and any(r.kind == "inflection" for r in inflection.relations))):
            if pos is not None:
                # The citation is a legitimate whole-form hypothesis.
                return (CompoundAnalysis(word, (CompoundPiece(word, word, 0, len(word), 0,
                                    len(word.encode("utf-8"))),), 0.0, "recognized"),)
            return (CompoundAnalysis(word, (CompoundPiece(word, None, 0, len(word), 0,
                                 len(word.encode("utf-8"))),), 0.0, "unknown"),)
        return (original,)


def _verify(raw, receipt_raw, receipt_sha, source, name):
    if sha256(receipt_raw).hexdigest() != receipt_sha:
        raise ValueError("receipt digest mismatch")
    r = json.loads(receipt_raw)
    if (r.get("source_id") != source or r.get("original_filename") != name
            or r.get("sha256") != sha256(raw).hexdigest() or r.get("bytes_verified") != len(raw)
            or r.get("training_authorized") is not False
            or "no training" not in r.get("operator_use_scope", "")):
        raise ValueError("source receipt does not bind approved original")


def _normalize(parts):
    parts = tuple(p.lower() for p in parts)
    return parts if all(p.isalpha() and unicodedata.is_normalized("NFC", p)
                        for p in parts) and 2 <= sum(map(len, parts)) <= 128 else None


def _unique(grouped):
    return tuple(sorted((next(iter(v)) for v in grouped.values() if len(v) == 1),
                        key=lambda r: (r.word, r.parts)))


def read_emea(raw, receipt_raw, *, receipt_sha):
    _verify(raw, receipt_raw, receipt_sha, "TOK-D065", "candidates.sv.txt")
    counts = Counter()
    grouped = defaultdict(set)
    for line in raw.decode("utf-8").splitlines():
        word, annotation = line.split("\t")
        positive = "+" in annotation
        counts["positive_rows" if positive else "negative_rows"] += 1
        # The author's evaluator lowercases, and attaches linking morphemes
        # to their left piece. Parentheses are suffix markup, not deletions.
        parts = _normalize(tuple(p.translate(str.maketrans("", "", "|()"))
                                 for p in annotation.split("+")))
        if parts is None or "".join(parts) != word.lower():
            counts["nonreversible_or_nonlexical"] += 1
            continue
        if not positive and annotation != word:
            counts["nonexact_negative"] += 1
            continue
        row = Reference(word.lower(), parts, positive)
        grouped[_norm(row.word)].add(row)
    rows = _unique(grouped)
    counts["conflicting_targets"] = sum(len(v) > 1 for v in grouped.values())
    counts["unique"] = len(rows)
    return rows, dict(counts)


def read_lexin(raw, receipt_raw, *, receipt_sha):
    _verify(raw, receipt_raw, receipt_sha, "TOK-D069", "swe_swe.xml")
    root = ET.fromstring(raw)
    if root.tag != "Dictionary" or any(a.tag != "Article" for a in root):
        raise ValueError("unexpected editorial XML schema")
    lemmas = {a.attrib["ArticleID"]: a.find("Lemma").attrib["Value"].replace("|", "").lower()
              for a in root}
    counts = Counter()
    grouped = defaultdict(set)
    links = defaultdict(set)
    for article in root:
        parent = article.attrib["ArticleID"]
        for e in article.iter("Compound"):
            counts["editorial_examples"] += 1
            parts = _normalize(tuple((e.text or "").split("|")))
            if parts is None or len(parts) != 2:
                counts["not_exact_two_part_alpha"] += 1
                continue
            row = Reference("".join(parts), parts, True)
            grouped[_norm(row.word)].add(row)
            target = e.get("ArticleID")
            if target in lemmas and lemmas[target] == row.word and target != parent:
                # IDs are lexical entry identity evidence, not sense
                # equivalence. Retained only inside private memory.
                links[row.word].add(target)
    rows = _unique(grouped)
    counts["conflicting_targets"] = sum(len(v) > 1 for v in grouped.values())
    counts["unique"] = len(rows)
    article_ids = {row.word: next(iter(links[row.word])) for row in rows
                   if len(links[row.word]) == 1}
    counts["unique_linked_identity"] = len(article_ids)
    return rows, article_ids, dict(counts)


def freeze_editorial(emea, lexin, links, *, prior, primary, cp_train, cp_valid):
    """No model input: exclude observed target exposure and reserved families.

    Known components allowed only in surface novelty; strict constituent
    control excludes all exposed/component-vocabulary words and primary graph.
    Cross-source duplicate/conflicting words removed before either score.
    """
    prior = {_norm(w) for w in prior}
    cp_vocab = {_norm(w) for r in (*cp_train, *cp_valid) for w in (r.word, *r.parts)}
    overlap = {_norm(r.word) for r in emea} & {_norm(r.word) for r in lexin}
    arms = {}
    report = {}
    for name, rows in (("emea", emea), ("lexin", lexin)):
        counts = Counter()
        kept = []
        for r in rows:
            w = _norm(r.word)
            if w in overlap:
                why = "cross_source_overlap"
            elif w in prior or w in cp_vocab:
                why = "prior_or_compoundpiece_target_exposure"
            elif primary.partition_of(w) is not None:
                why = "primary_graph_target"
            elif r.positive and any(primary.partition_of(p) in ("heldout", "excluded") for p in r.parts):
                why = "reserved_or_excluded_component"
            else:
                why = "kept"
                kept.append(r)
            counts[why + ("_positive" if r.positive else "_negative")] += 1
        strict = tuple(r for r in kept if not r.positive or all(
            _norm(p) not in prior and _norm(p) not in cp_vocab and primary.partition_of(p) is None
            for p in r.parts))
        arms[name] = (tuple(kept), strict)
        report[name] = {"surface_novel": _totals(kept), "strict": _totals(strict),
                        "dispositions": dict(counts)}
    # Fresh linked dictionary entries: only explicit, uniquely resolved IDs;
    # greedily select edit-distance-one first, then shared prefix (length gap <=2).
    # At most one pair per distinct lexical entry; no inferred semantic labels.
    words = sorted(r.word for r in arms["lexin"][0] if r.word in links)
    candidates = []
    for i, a in enumerate(words):
        if len(a) < 4:
            continue
        for b in words[i+1:]:
            if abs(len(a)-len(b)) > 2 or links[a] == links[b]:
                continue
            edit_one = (len(a)==len(b) and sum(x!=y for x,y in zip(a,b))==1
                        or len(a)+1==len(b) and any(a==b[:j]+b[j+1:] for j in range(len(b)))
                        or len(b)+1==len(a) and any(b==a[:j]+a[j+1:] for j in range(len(a))))
            if edit_one or a[:3] == b[:3]:
                candidates.append((0 if edit_one else 1, _digest((a,b)), a,b))
    used=set()
    pairs=[]
    strata=Counter()
    for rank, _, a,b in sorted(candidates):
        if links[a] in used or links[b] in used:
            continue
        pairs.append((a,b))
        used.update((links[a],links[b]))
        strata["edit_one" if rank==0 else "shared_prefix"] += 1
    report["distinct_pairs"]={"count":len(pairs),"strata":dict(strata),
                              "linked_entry_support":len(words),"sha256":_digest(pairs)}
    return arms, tuple(pairs), report
