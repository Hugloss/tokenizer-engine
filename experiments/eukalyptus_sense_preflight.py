"""Private, source-specific document and sense admission preflight for #162.

Beta and SweWiC are exposure only. The semantic SALDO view supplies exact
citation-form candidate IDs, never occurrence labels. No prediction, scoring,
training, extraction to disk, source-row output, or claim of historical
exhaustiveness. Source owner pins and separately reviewed use remain required.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from io import BytesIO
import json
from pathlib import PurePosixPath
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

from tokenizer_engine.occurrences import find_occurrences

from .swefn_sense_preflight import (
    PINS as FN_PINS, SWEFN_SCOPE, _marked, _member, _pin, json_frames, lemma,
    replay_swewic, tsv_frames, verify_receipt,
)
from .swewic_evaluation.inspect_publisher_zip import MEMBERS, MEMBER_SHA256
from .swewic_evaluation.source_preflight import read_jsonl, PUBLISHER_COUNTS

ORIGINALS = {
    "Eukalyptus-1.0.0.zip": ("TOK-D063", 4800962,
        "8562f80ddefa5daa4259a674f456347af53482f22e6606579e5761519951b47e",
        "#162 private Eukalyptus sense evaluation only; aggregate reporting, no training or corpus rows"),
    "Eukalyptus-0.2.0.zip": ("TOK-D063", 4397996,
        "49db3aadca616d859cbcec49e54e03426526dda04c60f871e1aef062174a03cf",
        "#162 private historical document exposure audit only; no scoring, training or publication"),
    "saldo.xml": ("TOK-D042", 74426646,
        "141ea24b6d821e9fd5bd724a909db4c11684cb64c43fd8955ed9de09536d187a",
        "#162 private SALDO candidate inventory lookup only; no training or dictionary rows"),
}


def key(value):
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", value).casefold())


def words(value):
    return tuple(re.findall(r"[^\W_]+", key(value), re.UNICODE))


def squash(value):
    return re.sub(r"\s+", "", value)


@dataclass(frozen=True)
class Document:
    text: str = field(repr=False)
    sentences: tuple = field(repr=False)


def read_corpus(raw, *, beta=False):
    """Match complete publisher source text to annotated document grouping.

    Beta uses sentence ID prefixes; 1.0.0 uses explicit named subcorpora.
    Neither the beta labels nor text enter a gold producer.
    """
    sources, groups = {}, defaultdict(list)
    prefix = "Eukalyptus-0.2.0/" if beta else "Eukalyptus-1.0.0/"
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        infos = archive.infolist()
        names = [e.filename for e in infos]
        if (len(names) != len(set(names)) or len(names) != (224 if beta else 227)
                or any(not n.startswith(prefix) or ".." in PurePosixPath(n).parts
                       for n in names) or any(e.flag_bits & 1 for e in infos)):
            raise ValueError("unexpected corpus archive layout")
        for entry in infos:
            n = entry.filename
            if "/Sources/" in n and n.endswith(".txt"):
                stem = PurePosixPath(n).stem
                if stem in sources:
                    raise ValueError("duplicate source document")
                sources[stem] = archive.read(entry).decode("utf-8-sig")
        if len(sources) != 200:
            raise ValueError("unexpected original source-document count")
        annotations = [e for e in infos if "/Annotations/" in e.filename
                       and e.filename.endswith(".xml")]
        if len(annotations) != 5:
            raise ValueError("unexpected annotation genres")
        for entry in annotations:
            root = ET.fromstring(archive.read(entry))
            if root.tag != "corpus":
                raise ValueError("unexpected annotation root")
            if beta:
                for sentence in root.iter("s"):
                    name = sentence.get("id", "")
                    keys = [k for k in sources if name.startswith(k + ".")]
                    if len(keys) != 1:
                        raise ValueError("ambiguous historical document identity")
                    groups[keys[0]].append(sentence)
            else:
                for block in root.iter("subcorpus"):
                    name = block.get("name")
                    if name not in sources or name in groups:
                        raise ValueError("unexpected or repeated current document ID")
                    groups[name].extend(block.iter("s"))
    if len(groups) != (200 if beta else 199):
        raise ValueError("unexpected annotated document count")
    result = {}
    seen_sentences = set()
    for name, sentences in groups.items():
        text = sources[name]
        for sentence in sentences:
            sid = sentence.get("id")
            if not sid or sid in seen_sentences:
                raise ValueError("missing or duplicate sentence identity")
            seen_sentences.add(sid)
        reconstructed = "".join(squash(t.get("word", "")) for s in sentences for t in s.iter("t"))
        if reconstructed != squash(text):
            raise ValueError("annotation does not cover complete source text")
        result[name] = Document(text, tuple(sentences))
    return result


@dataclass(frozen=True)
class FocusExposure:
    context: tuple = field(repr=False)
    surface: tuple = field(repr=False)
    sense: str = field(repr=False)
    is_eukalyptus: bool


def historic_focuses(raw):
    """Only call after replay_swewic has validated exact original and scope."""
    result = []
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        for split, name in MEMBERS.items():
            member = archive.read(name)
            parsed = read_jsonl(member, split=split, expected_sha256=MEMBER_SHA256[split],
                                expected_count=PUBLISHER_COUNTS[split][0])
            for line, item in zip(member.splitlines(), parsed.cases, strict=True):
                meta = json.loads(line)["meta"]
                for label, focus in (("first", item.first), ("second", item.second)):
                    result.append(FocusExposure(words(focus.document.text),
                        words(focus.mention.surface), meta[label + "_sense_id"],
                        meta[label + "_source"] == "Eukalyptus"))
    return result


def _sentence_variants(sentence):
    ts = tuple(sentence.iter("t"))
    return {words(" ".join(t.get("word", "") for t in ts)),
            words(" ".join(t.get("correction") or t.get("word", "") for t in ts))}


def exclude_documents(old, new, focuses, *, additional_contexts=()):
    """Conservative all-match lineage; fail closed if an old focus is unresolved.

    Old exact normalized sentence variants and contiguous full-text matches
    identify candidate documents. Remaining old contexts require a matching
    annotated target/sense and >=0.90 token similarity; exclude EVERY old
    source bearing the target OR the sense, not merely the best candidate.
    This is versioned source-record lineage, not a proof of historical
    completeness or rights. Shared names and unchanged non-whitespace source
    text are required for new candidates.
    """
    sentence_index, triples, formdocs, sensedocs, annotated = (
        defaultdict(set), defaultdict(set), defaultdict(set), defaultdict(set), defaultdict(list))
    old_words = {name: words(d.text) for name, d in old.items()}
    for name, d in old.items():
        sequence = old_words[name]
        for i in range(len(sequence)-2):
            triples[sequence[i:i+3]].add(name)
        for sentence in d.sentences:
            variants = _sentence_variants(sentence)
            for v in variants:
                sentence_index[v].add(name)
            for t in sentence.iter("t"):
                f, s = words(t.get("word", "")), t.get("sense", "")
                if f:
                    formdocs[f].add(name)
                if s:
                    sensedocs[s].add(name)
                if f and s:
                    annotated[(f,s)].append((name, variants))
    findings = Counter()
    direct, possible = set(), set()
    previous_contexts = set(additional_contexts)
    for focus in focuses:
        previous_contexts.add(focus.context)
        if not focus.is_eukalyptus:
            continue
        findings["historical_eukalyptus_contexts"] += 1
        v = focus.context
        if not v:
            raise ValueError("empty historical context")
        found = set(sentence_index.get(v, ()))
        if found:
            findings["exact_sentence_matches"] += 1
        candidates = set.intersection(*(triples.get(v[i:i+3], set())
                                       for i in range(len(v)-2))) if len(v) >= 3 else set(old)
        texts = {name for name in candidates if any(
            old_words[name][i:i+len(v)] == v for i,t in enumerate(old_words[name]) if t == v[0])}
        if texts:
            findings["exact_source_matches"] += 1
        found.update(texts)
        if found:
            direct.update(found)
            findings["exact_union_matches"] += 1
            findings["ambiguous_exact_context_matches"] += len(found) > 1
            continue
        # The 0.2.0 publisher annotation is the source of the historical
        # sense IDs. Conservative fallback covers all target and ID documents.
        options = annotated.get((focus.surface,focus.sense), ())
        best = max((SequenceMatcher(None,v,w,autojunk=False).ratio()
                    for _, variants in options for w in variants), default=0.0)
        if best < 0.90:
            findings["unresolved_contexts"] += 1
            continue
        findings["conservative_fallback_contexts"] += 1
        possible.update(formdocs[focus.surface] | sensedocs[focus.sense])
    shared = set(old) & set(new)
    unchanged = {name for name in shared if squash(old[name].text)==squash(new[name].text)}
    remain = unchanged - direct - possible
    other = {name for name in remain if any(
        words(" ".join(t.get("word", "") for t in sentence.iter("t"))) in previous_contexts
        for sentence in new[name].sentences)}
    remain -= other
    findings.update(old_documents=len(old), new_documents=len(new), shared_names=len(shared),
                    unchanged_source_documents=len(unchanged), direct_old_documents=len(direct),
                    direct_new_documents=len(direct & set(new)), fallback_old_documents=len(possible),
                    additional_context_documents=len(other), remaining_documents=len(remain),
                    unmapped_contexts=findings["unresolved_contexts"])
    if findings["unresolved_contexts"]:
        return frozenset(), dict(findings)
    return frozenset(remain), dict(findings)


def saldo_inventory(raw):
    """All exact alphabetic citation-form/sense associations in semantic LMF."""
    inventory = defaultdict(set)
    ids = set()
    entries = 0
    for _, element in ET.iterparse(BytesIO(raw), events=("end",)):
        if element.tag != "LexicalEntry":
            continue
        entries += 1
        forms = {key(f.get("val", "")) for f in element.findall("./Lemma/FormRepresentation/feat")
                 if f.get("att") == "writtenForm" and f.get("val", "").isalpha()}
        labels = [sense.get("id") for sense in element.findall("Sense")]
        if len(labels) != 1 or not labels[0] or labels[0] in ids:
            raise ValueError("missing or repeated SALDO sense ID")
        ids.add(labels[0])
        for form in forms:
            inventory[form].add(labels[0])
        element.clear()
    if entries != 131020:
        raise ValueError("unexpected semantic LMF entry count")
    return inventory, {"lexical_entries": entries, "sense_ids": len(ids),
                       "citation_forms": len(inventory),
                       "ambiguous_citation_forms": sum(len(ids) >= 2 for ids in inventory.values())}


def swefn_projection(originals):
    """Recheck earlier authorized views; only exclude previously marked targets."""
    if set(originals) != set(FN_PINS):
        raise ValueError("both previous SweFN views required")
    payloads = {}
    for filename,(raw,receipt,digest) in originals.items():
        verify_receipt(raw,receipt,digest,source="TOK-D028",filename=filename,scope=SWEFN_SCOPE)
        payloads[filename] = _member(raw,filename)
    js,ts = json_frames(payloads["swefn-2-0.json.zip"]),tsv_frames(payloads["swefn-2-0.tsv.zip"])
    surfaces, contexts, ids = set(),set(),set()
    for (n,l,ex),(name,lex,other) in zip(js,ts,strict=True):
        if n!=name or Counter(l)!=Counter(lex):
            raise ValueError("earlier cross-view identity differs")
        for example in set(ex)&set(other):
            _,marked=_marked(example)
            if marked is not None:
                surfaces.add(key(marked[1]))
                contexts.add(words(marked[0]))
    for _,lus,_ in js:
        ids.update(lu for lu in lus if lemma(lu) in surfaces)
    return surfaces,contexts,ids


def qualify(documents, selected, inventory, *, prior_words, prior_senses,
            fn_surfaces=frozenset(), fn_senses=frozenset()):
    """Only diagnostic counts; all D7 occurrences in a document/surface group
    must have eligible chosen quality (3/4) and exact candidate alignment."""
    reason = Counter()
    by_surface = defaultdict(list)
    before_fn = defaultdict(list)
    for name in sorted(selected):
        doc = documents[name]
        positions = [i for i,c in enumerate(doc.text) if not c.isspace()]
        cursor = 0
        groups = defaultdict(list)
        for sentence in doc.sentences:
            for t in sentence.iter("t"):
                word = t.get("word","")
                ln = len(squash(word))
                if not ln or cursor+ln > len(positions):
                    raise ValueError("empty token or source offset mismatch")
                start,end = positions[cursor],positions[cursor+ln-1]+1
                cursor += ln
                if squash(doc.text[start:end]) != squash(word):
                    raise ValueError("annotation/source span mismatch")
                if word.isalpha():
                    groups[key(word)].append((start,end,word,t.get("sense"),
                                             t.get("sense_quality"),t.get("read_as")))
        if cursor != len(positions):
            raise ValueError("source text not fully aligned")
        for surface, rows in groups.items():
            n=len(rows)
            reason["alpha_occurrences"]+=n
            allowed=inventory.get(surface,set())
            if len(allowed)<2:
                reason["not_ambiguous"]+=n
                continue
            if surface in prior_words:
                reason["prior_lexical_surface"]+=n
                continue
            if allowed & prior_senses:
                reason["prior_candidate_sense"]+=n
                continue
            if any(q not in ("3","4") or gold not in allowed or (read and read!=word)
                   for _,_,word,gold,q,read in rows):
                reason["quality_or_inventory"]+=n
                continue
            if [(m.start,m.end) for m in find_occurrences(doc.text,surface)] != [
                    (a,b) for a,b,*_ in rows]:
                reason["d7_misalignment"]+=n
                continue
            before_fn[surface].extend((name,gold) for _,_,_,gold,_,_ in rows)
            if surface in fn_surfaces or allowed & fn_senses:
                reason["swefn_surface_or_candidate_sense"]+=n
                continue
            by_surface[surface].extend((name,gold) for _,_,_,gold,_,_ in rows)
            reason["survived"]+=n
    def totals(d):
        contrast = [v for v in d.values() if len({g for _,g in v}) >=2]
        return dict(occurrences=sum(map(len,d.values())),surfaces=len(d),
                    documents=len({n for v in d.values() for n,_ in v}),
                    contrast_surfaces=len(contrast),contrast_occurrences=sum(map(len,contrast)))
    return {"dispositions":dict(reason),"before_swefn_exclusion":totals(before_fn),
            "after_all_supplied_exclusions":totals(by_surface),
            "complete_historical_exposure":False,"admitted":False,"scored":False,
            "training_performed":False,"source_rows_published":False}


def preflight(originals, swewic, swefn, *, authored_words):
    """Source receipts (raw bytes, receipt bytes, separately pinned receipt hash)."""
    if set(originals)!=set(ORIGINALS):
        raise ValueError("all scoped originals required")
    for filename,(source,length,digest,scope) in ORIGINALS.items():
        raw,receipt,receipt_hash=originals[filename]
        _pin(raw,(length,digest))
        verify_receipt(raw,receipt,receipt_hash,source=source,filename=filename,scope=scope)
    exposure,sw_report=replay_swewic(*swewic)
    focuses=historic_focuses(swewic[0])
    old=read_corpus(originals["Eukalyptus-0.2.0.zip"][0],beta=True)
    new=read_corpus(originals["Eukalyptus-1.0.0.zip"][0])
    fn_forms,fn_contexts,fn_senses=swefn_projection(swefn)
    selected,doc_report=exclude_documents(old,new,focuses,additional_contexts=fn_contexts)
    inventory,inv_report=saldo_inventory(originals["saldo.xml"][0])
    return {"source_lineage":doc_report,"saldo":inv_report,
            "swewic_exposure":sw_report,"swefn_exposure":{"surfaces":len(fn_forms),
            "contexts":len(fn_contexts),"sense_ids":len(fn_senses)},
            "qualification":qualify(new,selected,inventory,
                prior_words=set(authored_words)|exposure.words,prior_senses=exposure.sense_ids,
                fn_surfaces=fn_forms,fn_senses=fn_senses)}
