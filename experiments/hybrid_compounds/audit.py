"""EXP012 independent evidence auditor; no SentencePiece fits or checkpoints.

Validates original byte-exact receipt reconstruction, frozen training input,
4,584 candidate/routed observations, adaptive min-length decisions, grouped
metrics and comparisons. Hashes alone cannot independently replay model bytes.
"""
import hashlib
import importlib.util
import json
import lzma
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PROJECT=ROOT.parents[1]
EXP=ROOT.parent
sys.path.insert(0,str(EXP/"compound_lattice"))
from fixture import make_fixture
sys.path.remove(str(EXP/"compound_lattice"))
from tokenizer_engine.compounds import CompoundTokenizer

spec=importlib.util.spec_from_file_location("exp011_evidence_math",EXP/"marker_free_compounds/audit.py")
shared=importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)

SOURCE_COMMIT="2c56d855baaef83ef9c473083d1ad61e18c2d3ca"
RAW_SHA256="9bce600c2e23f77785f7ddeba0708fc9acb906117ee41be32587ff243c1d54ad"
RAW_BYTES=1380384  # independently reconstructed from frozen packed receipt
PACK_SHA256="0c60508f6c1f06aa5e11fd70f0e9feece4d70edd5b1039a65b4367c420d1c572"
SOURCES={
 "experiments/compound_lattice/fixture.py":"3eb694f4f1a9a0230986efd0181d08eb65bca6488adb2e448136aabd17822246",
 "experiments/hybrid_compounds/benchmark.py":"b9f496da5ec58d6b67baa701cf5e9d18b68aef5d01cf387e09389186231b6eea",
 "experiments/marker_free_compounds/benchmark.py":"f90b98d9265ec2d22e7dade1a6d4d3678bab2aa2b189819eba5d2a11bc9093c9",
 "src/tokenizer_engine/compounds.py":"56b8bcd65fca058825880eb2861681752f351566771482ea8e0ba42c46585f66",
}
FAMILIES=("bpe","unigram")
CAPS=(384,512)
POLICIES=("raw","hybrid")
MODES=("whole","components","adaptive")
SPLITS=("validation","test")
FIELDS=("tokens","segments","selected_route","unknown_tokens","round_trip")


def expected_rows(splits):
    for family in FAMILIES:
        for cap in CAPS:
            for policy in POLICIES:
                for split in SPLITS:
                    for mode in MODES:
                        for row in splits[split]:
                            yield family,cap,policy,mode,split,row


def unpacked_receipt(path=ROOT/"receipt_012.packed.json.xz"):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PACK_SHA256:
        raise ValueError("archive SHA-256 mismatch")
    p=json.loads(lzma.decompress(raw),
                 parse_constant=lambda value:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
    if p.get("schema")!="exp012-packed/v1":
        raise ValueError("unknown packed schema")
    d=p["meta"]
    _,splits=make_fixture()
    expected=list(expected_rows(splits))
    if len(expected)!=len(p["predictions"]):
        raise ValueError("missing per-word observations")
    d["per_row"]=[]
    for (family,cap,policy,mode,split,row),vals in zip(expected,p["predictions"]):
        if not isinstance(vals,list) or len(vals)!=len(FIELDS):
            raise ValueError("invalid packed record")
        r={"family":family,"cap":cap,"policy":policy,"mode":mode,"split":split,
           "source_id":row.source_id,"group":row.group,"word":row.word,
           "n_bytes":len(row.word.encode("utf-8"))}
        r.update(dict(zip(FIELDS,vals)))
        d["per_row"].append(r)
    original=json.dumps(d,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()+b"\n"
    if len(original)!=RAW_BYTES:
        raise ValueError("original JSON byte length mismatch")
    if hashlib.sha256(original).hexdigest()!=RAW_SHA256:
        raise ValueError("original receipt reconstruction digest mismatch")
    return d


def aggregate(rows):
    toks=[x["tokens"] for x in rows]
    total=sum(toks)
    return {
        "n":len(rows),"tokens_total":total,
        "tokens_per_word":statistics.mean(toks),
        "median_tokens":statistics.median(toks),
        "original_bytes":sum(x["n_bytes"] for x in rows),
        "bytes_per_token":sum(x["n_bytes"] for x in rows)/total,
        "roundtrips":sum(x["round_trip"] for x in rows),
        "unknown_tokens":sum(x["unknown_tokens"] for x in rows),
        "selected_components":sum(x["selected_route"]=="components" for x in rows),
        "by_group":{name:{
            "n":len(sub),"token_sum":sum(x["tokens"] for x in sub),
            "selected_components":sum(x["selected_route"]=="components" for x in sub),
            "roundtrips":sum(x["round_trip"] for x in sub)}
            for name in sorted({x["group"] for x in rows})
            for sub in [[x for x in rows if x["group"]==name]]}
    }


def training_text(splits,vocab,splitter,policy):
    words=[r.word for r in splits["train"]]*8+sorted(vocab)
    lines=[]
    for repeat in range(8):
        for row in splits["train"]:
            if policy=="raw" or repeat%2==0:
                lines.append(row.word)
            else:
                pieces=splitter.analyze(row.word)[0].pieces
                lines.extend(p.surface for p in pieces)
    lines.extend(sorted(vocab))
    text="\n".join(lines)+"\n"
    return text,{
        "source_words":len(words),"training_lines":len(lines),
        "original_utf8_bytes":sum(len(w.encode("utf-8")) for w in words),
        "prepared_utf8_bytes":len(text.encode("utf-8")),
        "added_newline_bytes":len(lines)-len(words),
        "segmented_repetitions":0 if policy=="raw" else 4}


def route_decomposition(d: dict, split: str = "test") -> dict:
    """Public deterministic route totals derived from original per-row evidence.

    No refitting, hidden cache, test-selection logic or model callbacks.
    Never substitute hand-written result tables for this receipt-based view.
    """
    if split not in SPLITS:
        raise ValueError("unrecognized evaluation split")
    _,cohorts=make_fixture()
    expected_count=len(cohorts[split])
    output={}
    for family in FAMILIES:
        for cap in CAPS:
            route_totals={}
            for policy,mode in (("raw","whole"),("raw","adaptive"),
                                ("hybrid","whole"),("hybrid","adaptive")):
                rows=[r for r in d["per_row"]
                      if (r["family"],r["cap"],r["policy"],r["mode"],r["split"])
                      ==(family,cap,policy,mode,split)]
                if (len(rows)!=expected_count or
                        {row["source_id"] for row in rows} !=
                        {row.source_id for row in cohorts[split]} or
                        any(type(row["tokens"]) is not int or row["tokens"]<=0
                            for row in rows)):
                    raise ValueError("missing or invalid route observations")
                route_totals[f"{policy}_{mode}"]=sum(row["tokens"] for row in rows)
            output[f"{family}_{cap}"]=route_totals
    return output


def verify_document(d):
    vocab,splits=make_fixture()
    if (d.get("experiment")!="012" or d.get("synthetic_only") is not True
            or d.get("source_commit")!=SOURCE_COMMIT or d.get("source_sha256")!=SOURCES
            or d.get("sentencepiece")!="0.2.1" or d.get("lexicon_size")!=len(vocab)):
        raise ValueError("source/runtime identity mismatch")
    if (len(d.get("cpu_affinity",[]))!=2 or d.get("families")!=list(FAMILIES)
            or d.get("requested_caps")!=list(CAPS) or d.get("policies")!=list(POLICIES)
            or d.get("modes")!=list(MODES) or
            d.get("sizes")!={k:len(rows) for k,rows in splits.items()}):
        raise ValueError("cohort/training policy mismatch")
    expected=list(expected_rows(splits))
    if len(d.get("per_row",[]))!=len(expected):
        raise ValueError("incomplete prediction grid")
    splitter=CompoundTokenizer(vocab)
    partcounts={row.word:len(splitter.analyze(row.word)[0].pieces)
                for split in SPLITS for row in splits[split]}
    grouped={}
    for ((family,cap,policy,mode,split,row),r) in zip(expected,d["per_row"]):
        identity={"family":family,"cap":cap,"policy":policy,"mode":mode,"split":split,
                  "source_id":row.source_id,"group":row.group,"word":row.word,
                  "n_bytes":len(row.word.encode("utf-8"))}
        if any(r.get(k)!=v for k,v in identity.items()):
            raise ValueError("per-word identity mismatch")
        if (type(r.get("tokens")) is not int or r["tokens"]<=0
                or type(r.get("segments")) is not int
                or type(r.get("unknown_tokens")) is not int or
                not 0<=r["unknown_tokens"]<=r["tokens"] or
                r.get("round_trip") is not True):
            raise ValueError("invalid candidate decoder or token counts")
        key=(family,cap,policy,split,row.source_id)
        grouped.setdefault((family,cap,policy,mode,split),[]).append(r)
    byword={}
    for row in d["per_row"]:
        key=(row["family"],row["cap"],row["policy"],row["split"],row["source_id"])
        byword.setdefault(key,{})[row["mode"]]=row
    for (family,cap,policy,split,source_id),entries in byword.items():
        if set(entries)!=set(MODES):
            raise ValueError("missing route")
        whole,comp,ad=(entries[k] for k in MODES)
        if (whole["selected_route"]!="whole" or whole["segments"]!=1 or
                comp["selected_route"]!="components" or comp["segments"]!=partcounts[whole["word"]]):
            raise ValueError("whole/segment route mismatch")
        winner=comp if comp["tokens"]<whole["tokens"] else whole
        if (ad["tokens"]!=winner["tokens"] or ad["selected_route"]!=winner["selected_route"]
                or ad["segments"]!=winner["segments"]):
            raise ValueError("adaptive min-token selection mismatch")
    if len(d.get("fits",[]))!=8:
        raise ValueError("incomplete fit grid")
    seen=set()
    for fit in d["fits"]:
        k=(fit["family"],fit["requested_cap"],fit["policy"])
        if k not in {(f,c,p) for f in FAMILIES for c in CAPS for p in POLICIES} or k in seen:
            raise ValueError("duplicate or unrecognized fit")
        seen.add(k)
        if (type(fit["actual_vocab"]) is not int or not 0<fit["actual_vocab"]<=k[1]
                or len(fit["model_sha256"])!=64 or len(fit["training_sha256"])!=64
                or not math.isfinite(fit["fit_seconds"]) or fit["fit_seconds"]<0):
            raise ValueError("invalid model metadata")
        source,meta=training_text(splits,vocab,splitter,k[2])
        if fit["training"]!=meta or fit["training_sha256"]!=hashlib.sha256(source.encode("utf-8")).hexdigest():
            raise ValueError("training input budget/fingerprint mismatch")
        metrics={split:{mode:aggregate(grouped[k+(mode,split)]) for mode in MODES}
                 for split in SPLITS}
        if set(fit["metrics"])!=set(metrics):
            raise ValueError("missing metric cohort")
        for split in SPLITS:
            for mode in MODES:
                got=fit["metrics"][split][mode]
                for name,val in metrics[split][mode].items():
                    shared.require_equal(got[name],val,"metric/"+split+"/"+mode+"/"+name)
    if set(seen)!={(f,c,p) for f in FAMILIES for c in CAPS for p in POLICIES}:
        raise ValueError("missing model fits")
    comps=[]
    for family in FAMILIES:
        for cap in CAPS:
            base=grouped[family,cap,"raw","whole","test"]
            raw_adapt=grouped[family,cap,"raw","adaptive","test"]
            hybrid_adapt=grouped[family,cap,"hybrid","adaptive","test"]
            hybrid_whole=grouped[family,cap,"hybrid","whole","test"]
            comps.append({"family":family,"requested_cap":cap,
                          "raw_inference":shared.paired(base,raw_adapt),
                          "hybrid_vs_raw":shared.paired(base,hybrid_adapt),
                          "hybrid_inference":shared.paired(hybrid_whole,hybrid_adapt)})
    if d.get("comparisons")!=comps:
        raise ValueError("paired comparison arithmetic mismatch")
    return {"fits":len(seen),"word_observations":len(expected),
            "test_decomposition":route_decomposition(d),
            "primary_test_deltas":{f"{v['family']}_{v['requested_cap']}":
                v["hybrid_vs_raw"]["right_minus_left"] for v in comps}}


def audit(path=ROOT/"receipt_012.packed.json.xz"):
    for pathrel,digest in SOURCES.items():
        if hashlib.sha256((PROJECT/pathrel).read_bytes()).hexdigest()!=digest:
            raise ValueError("frozen source digest mismatch")
    return verify_document(unpacked_receipt(path))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,ensure_ascii=False,indent=2))
