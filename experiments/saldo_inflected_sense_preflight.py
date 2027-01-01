"""Private inflected candidate inventory + lexicographic source qualifier (#162).

No acquisition, training, predictions or data export. The morphology LMF
supplies candidates, not gold. The example LMF identifies sense-linked
records but has no original source-document IDs in this exact edition.
Never treat surviving example records as admitted independent gold.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
from io import BytesIO
import json
import re
import xml.etree.ElementTree as ET

from tokenizer_engine.occurrences import find_occurrences

from .eukalyptus_sense_preflight import (
    ORIGINALS, key, words, read_corpus, historic_focuses, exclude_documents,
    swefn_projection, qualify,
)
from .swefn_sense_preflight import _pin, verify_receipt, replay_swewic

MORPH_PIN = (254107385, "8e484c61722e6ac1b40812aa09d9bea56852c178a95754d7406e752943ea05b2")
EXAMPLE_PIN = (1140446, "b7c3749309bbc3e4b8b4749f5874dc7e5d408b1b67f55e135a8dc4ee44db1930")
MORPH_SCOPE = "#162 private SALDO morphology inflected-form candidate inventory lookup only; no training or dictionary rows"
EXAMPLE_SCOPE = "#162 private SALDO examples sense-evaluation qualification only; aggregate reporting, no training or source rows"
MORPH_URL = "https://svn.spraakbanken.gu.se/sb-arkiv/pub/lmf/saldom/saldom.xml"
STREAM_FIELDS = frozenset({
    "schema_version", "record_type", "source_id", "source_url",
    "original_filename", "downloaded", "acquired_at_utc",
    "permission_evidence_ref", "operator_use_scope", "bytes_verified",
    "sha256", "bytes_in_git", "catalog_independently_attested",
    "rights_independently_authenticated", "training_authorized", "point_in_time_verified",
})


def _unique(pairs):
    r={}
    for k,v in pairs:
        if k in r:
            raise ValueError("duplicate receipt field")
        r[k]=v
    return r


def _stream_identity(stream):
    stream.seek(0)
    h=sha256()
    n=0
    while part:=stream.read(1024*1024):
        h.update(part)
        n+=len(part)
        if n>MORPH_PIN[0]:
            raise ValueError("unexpected stream length")
    stream.seek(0)
    return n,h.hexdigest()


def verify_morph_original(stream, receipt, digest):
    """Recheck the sealed native streamed original and narrow operator scope."""
    if (type(receipt) is not bytes or not 0<len(receipt)<=128*1024
            or sha256(receipt).hexdigest()!=digest):
        raise ValueError("pinned streamed receipt required")
    try:
        r=json.loads(receipt,object_pairs_hook=_unique)
    except (UnicodeError,ValueError):
        raise ValueError("invalid streamed receipt") from None
    if (type(r) is not dict or set(r)!=STREAM_FIELDS
            or type(r["schema_version"]) is not int or r["schema_version"]!=1
            or r["record_type"]!="CALLER_PINNED_STREAM_BYTES_ONLY"
            or r["source_id"]!="TOK-D002" or r["source_url"]!=MORPH_URL
            or r["original_filename"]!="saldom.xml" or r["operator_use_scope"]!=MORPH_SCOPE
            or type(r["bytes_verified"]) is not int
            or (r["bytes_verified"],r["sha256"])!=MORPH_PIN
            or type(r["downloaded"]) is not bool
            or not isinstance(r["permission_evidence_ref"],str)
            or not r["permission_evidence_ref"].strip()
            or any(r[k] is not False for k in ("bytes_in_git","training_authorized",
                "rights_independently_authenticated","catalog_independently_attested","point_in_time_verified"))):
        raise ValueError("streamed receipt or authorized use differs")
    if _stream_identity(stream)!=MORPH_PIN:
        raise ValueError("unexpected streamed original identity")


@dataclass(frozen=True)
class SemanticIndex:
    citation: dict = field(repr=False)
    lemgrams: dict = field(repr=False)
    aliases: dict = field(repr=False)
    ids: frozenset = field(repr=False)


def _feats(e,paths,att):
    return {f.get("val") for path in paths for f in e.findall(path)
            if f.get("att")==att and f.get("val")}


LEMMA_PATH="./Lemma/FormRepresentation/feat"
WORD_PATH="./WordForm/feat"


def semantic_index(raw,targets,*,expected_entries=131020):
    """Preserve all semantic IDs and all exact published lemgram links.

    Citation forms are restricted to queried surfaces for storage only;
    all citation aliases of each sense are retained for exclusion.
    """
    citation,lemgrams,aliases=defaultdict(set),defaultdict(set),defaultdict(set)
    ids=set()
    counts=Counter()
    for _,e in ET.iterparse(BytesIO(raw),events=("end",)):
        if e.tag!="LexicalEntry":
            continue
        labels=[s.get("id") for s in e.findall("Sense")]
        if len(labels)!=1 or not labels[0] or labels[0] in ids:
            raise ValueError("unexpected semantic sense identity")
        sid=labels[0]
        ids.add(sid)
        counts["entries"]+=1
        lg=_feats(e,(LEMMA_PATH,),"lemgram")
        counts["no_lemgram"]+=not lg
        counts["multiple_lemgrams"]+=len(lg)>1
        for l in lg:
            lemgrams[l].add(sid)
        forms={key(f) for f in _feats(e,(LEMMA_PATH,),"writtenForm") if f.isalpha()}
        aliases[sid].update(forms)
        for f in forms&targets:
            citation[f].add(sid)
        e.clear()
    if counts["entries"]!=expected_entries:
        raise ValueError("unexpected semantic entry count")
    return SemanticIndex(dict(citation),dict(lemgrams),dict(aliases),frozenset(ids)),{
        **counts,"sense_ids":len(ids),"lemgrams":len(lemgrams),
        "multi_sense_lemgrams":sum(len(v)>1 for v in lemgrams.values())}


def morphology_inventory(stream,semantic,targets,*,expected_entries=128036):
    """Enumerate all candidate associations to queried exact form strings.

    An unlinked publisher lemgram makes each of its queried forms incomplete.
    Do not silently drop it and then call the partial candidate set complete.
    The input stream must be independently byte-verified before parsing.
    """
    inventory=defaultdict(set,{k:set(v) for k,v in semantic.citation.items()})
    incomplete=set()
    seen=set()
    counts=Counter()
    for _,e in ET.iterparse(stream,events=("end",)):
        if e.tag!="LexicalEntry":
            continue
        counts["entries"]+=1
        lg=_feats(e,(LEMMA_PATH,),"lemgram")
        forms={key(f) for f in _feats(e,(LEMMA_PATH,WORD_PATH),"writtenForm") if f.isalpha()}
        counts["normalized_alpha_entry_form_associations"]+=len(forms)
        counts["no_lemgram"]+=not lg
        counts["multiple_lemgrams"]+=len(lg)>1
        if seen&lg:
            raise ValueError("duplicate morphology lemgram")
        seen.update(lg)
        matched=forms&targets
        if matched:
            counts["queried_entries"]+=1
            if not lg or any(l not in semantic.lemgrams for l in lg):
                incomplete.update(matched)
                counts["queried_unlinked_entries"]+=1
            if lg:
                ids=set().union(*(semantic.lemgrams.get(l,set()) for l in lg))
                for f in matched:
                    inventory[f].update(ids)
        e.clear()
    if counts["entries"]!=expected_entries:
        raise ValueError("unexpected morphology entry count")
    complete={f:ids for f,ids in inventory.items() if ids and f not in incomplete}
    return complete,{**counts,"unique_lemgrams":len(seen),
        "morphology_only_lemgrams":len(seen-set(semantic.lemgrams)),
        "semantic_only_lemgrams":len(set(semantic.lemgrams)-seen),
        "queried_incomplete_surfaces":len(incomplete),"queried_candidate_surfaces":len(complete),
        "queried_ambiguous_surfaces":sum(len(ids)>1 for ids in complete.values())}


@dataclass(frozen=True)
class Example:
    sense: str = field(repr=False)
    text: str = field(repr=False)
    surface: str = field(repr=False)


_MARK = re.compile(r"\[([^\[\]]+)\]")


def example_records(raw,*,expected_entries=3334,expected_examples=4489):
    """Analyze the observed bracket convention, without granting gold or provenance."""
    ids=set()
    record_counts=Counter()
    counts=Counter()
    rows=[]
    for _,e in ET.iterparse(BytesIO(raw),events=("end",)):
        if e.tag!="LexicalEntry":
            continue
        counts["entries"]+=1
        labels=e.findall("Sense")
        if len(labels)!=1 or not labels[0].get("id") or labels[0].get("id") in ids:
            raise ValueError("unexpected example sense identity")
        s=labels[0]
        sid=s.get("id")
        ids.add(sid)
        for x in s.findall("SenseExample"):
            counts["example_records"]+=1
            fs=list(x)
            if (x.attrib or len(fs)!=1 or fs[0].tag!="feat"
                    or set(fs[0].attrib)!={"att","val"} or fs[0].get("att")!="text"
                    or not fs[0].get("val","").strip()):
                raise ValueError("example structure requires independent review")
            text=fs[0].get("val")
            stripped=_MARK.sub(lambda m:m[1],text)
            record_counts[words(stripped)]+=1
            matches=list(_MARK.finditer(text))
            if len(matches)!=1 or "[" in stripped or "]" in stripped:
                counts["not_single_marker"]+=1
                continue
            m=matches[0]
            surface=m[1]
            if not surface.isalpha():
                counts["nonalpha_marker"]+=1
                continue
            occurrences=find_occurrences(stripped,surface)
            if len(occurrences)!=1 or occurrences[0].start!=m.start() or occurrences[0].end!=m.end()-2:
                counts["not_unique_aligned_target"]+=1
                continue
            counts["aligned_marker"]+=1
            rows.append(Example(sid,stripped,surface))
        e.clear()
    if (counts["entries"]!=expected_entries or counts["example_records"]!=expected_examples):
        raise ValueError("unexpected example release counts")
    return rows,record_counts,{**counts,"distinct_sense_ids":len(ids),
                               "original_document_identity_available":False}


def example_qualification(rows,record_counts,inventory,*,prior_contexts,prior_words,
                          prior_senses,fn_surfaces,fn_senses,alias_surfaces):
    """Aggregate released-record diagnostics; never admit as full documents."""
    counts=Counter()
    survivors=defaultdict(list)
    for row in rows:
        k=key(row.surface)
        record=words(row.text)
        inv=inventory.get(k,set())
        if record in prior_contexts:
            counts["prior_exact_context"]+=1
        elif record_counts[record]!=1:
            counts["duplicate_context"]+=1
        elif len(inv)<2 or row.sense not in inv:
            counts["no_complete_ambiguous_gold_inventory"]+=1
        elif k in prior_words or inv&prior_senses or k in fn_surfaces or inv&fn_senses:
            counts["prior_surface_or_candidate"]+=1
        elif k in alias_surfaces:
            counts["candidate_alias_overlap"]+=1
        else:
            counts["remaining_released_record_only"]+=1
            survivors[k].append(row.sense)
    if sum(counts.values())!=len(rows):
        raise ValueError("example dispositions do not reconcile")
    contrast=[v for v in survivors.values() if len(set(v))>=2]
    return {"dispositions":dict(counts),"remaining_surfaces":len(survivors),
            "contrast_surfaces":len(contrast),"contrast_occurrences":sum(map(len,contrast)),
            "original_document_identity_available":False,"admitted":False,"scored":False,
            "source_rows_published":False,"training_performed":False}


def preflight(originals,swewic,swefn,morph,example,*,authored_words):
    """Recheck exact scope/pins, then return an aggregate-only preflight.

    morph is a binary seekable stream + native receipt bytes + receipt digest.
    example and other originals are (bytes, native receipt bytes, digest).
    """
    if set(originals)!=set(ORIGINALS):
        raise ValueError("all scoped Eukalyptus/SALDO originals required")
    for filename,(source,length,digest,scope) in ORIGINALS.items():
        raw,receipt,receipt_hash=originals[filename]
        _pin(raw,(length,digest))
        verify_receipt(raw,receipt,receipt_hash,source=source,filename=filename,scope=scope)
    stream,receipt,digest=morph
    verify_morph_original(stream,receipt,digest)
    raw,receipt,digest=example
    _pin(raw,EXAMPLE_PIN)
    verify_receipt(raw,receipt,digest,source="TOK-D101",filename="saldoe.xml",scope=EXAMPLE_SCOPE)
    exposure,sw_report=replay_swewic(*swewic)
    focuses=historic_focuses(swewic[0])
    old=read_corpus(originals["Eukalyptus-0.2.0.zip"][0],beta=True)
    new=read_corpus(originals["Eukalyptus-1.0.0.zip"][0])
    fn_forms,fn_contexts,fn_senses=swefn_projection(swefn)
    selected,doc_report=exclude_documents(old,new,focuses,additional_contexts=fn_contexts)
    rows,record_counts,record_report=example_records(raw)
    targets={key(t.get("word","")) for name in selected for s in new[name].sentences
             for t in s.iter("t") if t.get("word","").isalpha()}
    # Query examples alongside Eukalyptus targets, never by gold label.
    targets.update(key(row.surface) for row in rows)
    semantic,semantic_report=semantic_index(originals["saldo.xml"][0],targets)
    inventory,morph_report=morphology_inventory(stream,semantic,targets)
    # Detect mutation of held source bytes between verification and parse.
    if _stream_identity(stream)!=MORPH_PIN:
        raise ValueError("stream changed during parsing")
    prior_words=set(authored_words)|exposure.words
    prior_ids=exposure.sense_ids
    alias_surfaces={f for f,ids in inventory.items() if any(
        semantic.aliases[sid]&(prior_words|fn_forms) for sid in ids)}
    euka=qualify(new,selected,inventory,prior_words=prior_words,prior_senses=prior_ids,
                fn_surfaces=fn_forms,fn_senses=fn_senses)
    stricter=qualify(new,selected,inventory,prior_words=prior_words|alias_surfaces,
                    prior_senses=prior_ids,fn_surfaces=fn_forms,fn_senses=fn_senses)
    # All prior source context records, not only SweWiC gold labels, are exclusions.
    prior_contexts={focus.context for focus in focuses}|fn_contexts
    prior_contexts.update(words(" ".join(t.get("word","") for t in s.iter("t")))
                          for d in new.values() for s in d.sentences)
    return {"source_lineage":doc_report,"query_surfaces":len(targets),
            "semantic_inventory":semantic_report,"morphology_inventory":morph_report,
            "eukalyptus_inflected":euka,"eukalyptus_with_alias_exclusion":stricter,
            "example_structure":record_report,
            "example_qualification":example_qualification(rows,record_counts,inventory,
               prior_contexts=prior_contexts,prior_words=prior_words,prior_senses=prior_ids,
               fn_surfaces=fn_forms,fn_senses=fn_senses,alias_surfaces=alias_surfaces),
            "swewic_exposure":sw_report,"swefn_exposure":{"surfaces":len(fn_forms),
               "contexts":len(fn_contexts),"sense_ids":len(fn_senses)}}
