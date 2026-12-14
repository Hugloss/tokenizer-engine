"""Independent EXP010 original-receipt reconstruction and metric audit.

No SentencePiece imports or model fitting. The model weights are not committed:
model SHA-256 metadata is evidence of the original local fits, not a way to
independently reproduce those fits without running benchmark.py again.
"""
from collections import Counter
import hashlib
import json
import lzma
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
EXP=ROOT.parent
sys.path.insert(0,str(EXP/"compound_lattice"))
from fixture import make_fixture
sys.path.remove(str(EXP/"compound_lattice"))

SOURCE_COMMIT="13253d66b6f0bb499896dd8dd8c2458d470bf203"
RAW_SHA256="c8add10410b5a14fa5f3f19dd2945ba2635a598977dcb6a7f230db6daf1ea4bb"
PACK_SHA256="066a943d6434695a7b4c339eccfd7edde01f89baea935ffcbdfd50260dbaf7e4"
SOURCE_SHA256={
  "experiments/compound_lattice/fixture.py":"3eb694f4f1a9a0230986efd0181d08eb65bca6488adb2e448136aabd17822246",
  "experiments/sentencepiece_compounds/benchmark.py":"b329c4aff40f50151cd7ea607428d2f487da71047b52fcddec6025d3080abafd",
  "src/tokenizer_engine/compounds.py":"56b8bcd65fca058825880eb2861681752f351566771482ea8e0ba42c46585f66",
}
KINDS=("bpe","unigram")
CAPS=(384,512)
POLICIES=("raw","compound")
SPLITS=("validation","test")
PRED_KEYS=("tokens","markers","unk_tokens","round_trip")


def unpacked_receipt(path:Path=ROOT/"receipt_010.packed.json.xz")->dict:
    compressed=path.read_bytes()
    if hashlib.sha256(compressed).hexdigest()!=PACK_SHA256:
        raise ValueError("packed receipt digest mismatch")
    p=json.loads(lzma.decompress(compressed),
                 parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
    if p.get("schema")!="exp010-packed/v1":
        raise ValueError("unknown packed receipt schema")
    doc=p["meta"]
    _,splits=make_fixture()
    expected=[(k,cap,policy,split,row) for k in KINDS for cap in CAPS for policy in POLICIES
              for split in SPLITS for row in splits[split]]
    if len(expected)!=len(p["predictions"]):
        raise ValueError("incomplete prediction grid")
    doc["per_row"]=[]
    for (kind,cap,policy,split,row),vals in zip(expected,p["predictions"]):
        if not isinstance(vals,list) or len(vals)!=len(PRED_KEYS):
            raise ValueError("invalid packed prediction")
        r={"kind":kind,"budget":cap,"policy":policy,"split":split,
           "source_id":row.source_id,"group":row.group,"word":row.word,
           "n_bytes":len(row.word.encode("utf-8"))}
        r.update(dict(zip(PRED_KEYS,vals)))
        doc["per_row"].append(r)
    original=json.dumps(doc,ensure_ascii=False,allow_nan=False,sort_keys=True).encode()+b"\n"
    if hashlib.sha256(original).hexdigest()!=RAW_SHA256:
        raise ValueError("raw receipt reconstruction digest mismatch")
    return doc


def verify_document(d:dict)->dict:
    lexicon,splits=make_fixture()
    if (d.get("experiment")!="010" or d.get("synthetic_only") is not True
            or d.get("source_commit")!=SOURCE_COMMIT or d.get("source_sha256")!=SOURCE_SHA256
            or d.get("lexicon_size")!=len(lexicon)):
        raise ValueError("source or lexicon identity invalid")
    if (len(d.get("cpu_affinity",[]))!=2 or d.get("sentencepiece")!="0.2.1"
            or d.get("kinds")!=list(KINDS) or d.get("requested_vocab_caps")!=list(CAPS)
            or d.get("policies")!=list(POLICIES)):
        raise ValueError("training budget or runtime policy mismatch")
    if d.get("split_sizes")!={k:len(rows) for k,rows in splits.items()}:
        raise ValueError("split identity mismatch")
    expected={(kind,cap,policy,split,row.source_id):row
              for kind in KINDS for cap in CAPS for policy in POLICIES
              for split in SPLITS for row in splits[split]}
    seen={};groups={}
    for record in d["per_row"]:
        key=(record["kind"],record["budget"],record["policy"],record["split"],record["source_id"])
        if key not in expected or key in seen:
            raise ValueError("missing/duplicate/unknown fitted prediction")
        row=expected[key]
        if (record["word"]!=row.word or record["group"]!=row.group
                or record["n_bytes"]!=len(row.word.encode("utf-8"))):
            raise ValueError("word/source identity mismatch")
        if (type(record["tokens"]) is not int or record["tokens"]<1
                or type(record["markers"]) is not int or not 0<=record["markers"]<=record["tokens"]
                or type(record["unk_tokens"]) is not int or not 0<=record["unk_tokens"]<=record["tokens"]
                or record["round_trip"] is not True):
            raise ValueError("token/round-trip evidence invalid")
        if record["policy"]=="raw" and record["markers"]!=0:
            raise ValueError("raw baseline illegally contains markers")
        seen[key]=record
        groups.setdefault(key[:4],[]).append(record)
    if set(seen)!=set(expected):
        raise ValueError("incomplete model/cohort evidence")
    fits=d.get("results",[])
    if not isinstance(fits,list) or len(fits)!=8:
        raise ValueError("incomplete trained fit grid")
    keys=[(r["kind"],r["requested_vocab_cap"],r["policy"]) for r in fits]
    if Counter(keys)!=Counter({(kind,cap,policy):1
                    for kind in KINDS for cap in CAPS for policy in POLICIES}):
        raise ValueError("duplicate or missing fit")
    result={}
    for fit in fits:
        kind,cap,policy=fit["kind"],fit["requested_vocab_cap"],fit["policy"]
        if (not 0<fit["actual_vocab_size"]<=cap
                or len(fit["model_sha256"])!=64 or len(fit["training_file_sha256"])!=64
                or not math.isfinite(fit["training_seconds"]) or fit["training_seconds"]<0):
            raise ValueError("unverified model/vocab metadata")
        t=fit["training"]
        if (t["training_sentences"]!=1013 or t["original_utf8_bytes"]!=11366 or
                t["prepared_utf8_bytes"]!=t["original_utf8_bytes"]+t["markers_as_extra_text_bytes"] or
                t["markers_as_extra_text_bytes"]!=len("<|cmp|>".encode())*t["inserted_markers"]):
            raise ValueError("training input budget mismatch")
        if policy=="raw" and t["inserted_markers"]!=0:
            raise ValueError("raw training line policy violated")
        if policy=="compound" and t["inserted_markers"]!=1544:
            raise ValueError("compound training marker budget changed")
        if set(fit["metrics"])!=set(SPLITS):
            raise ValueError("missing evaluation split")
        for split in SPLITS:
            rows=groups[(kind,cap,policy,split)]
            toks=[r["tokens"] for r in rows]
            m={"n":len(rows),"tokens_total":sum(toks),
               "mean_tokens_per_word":statistics.mean(toks),
               "median_tokens_per_word":statistics.median(toks),
               "utf8_bytes_total":sum(r["n_bytes"] for r in rows),
               "bytes_per_token":sum(r["n_bytes"] for r in rows)/sum(toks),
               "marker_tokens_total":sum(r["markers"] for r in rows),
               "unknown_tokens_total":sum(r["unk_tokens"] for r in rows),
               "exact_roundtrips":sum(r["round_trip"] for r in rows),
               "by_group":{name:{"n":len(sub),"token_sum":sum(r["tokens"] for r in sub),
                                 "marker_sum":sum(r["markers"] for r in sub)}
                           for name in sorted({r["group"] for r in rows})
                           for sub in [[r for r in rows if r["group"]==name]]}}
            got=fit["metrics"][split]
            if set(got)!=set(m):
                raise ValueError("metric field inventory mismatch")
            for name,val in m.items():
                actual=got[name]
                if isinstance(val,float):
                    if not math.isfinite(actual) or abs(actual-val)>1e-12:
                        raise ValueError("metric arithmetic mismatch")
                elif actual!=val:
                    raise ValueError("metric counts/breakdown mismatch")
        result[(kind,cap,policy)]=fit
    if len(d.get("comparisons",[]))!=4:
        raise ValueError("missing paired comparisons")
    for item in d["comparisons"]:
        kind,cap=item["kind"],item["requested_vocab_cap"]
        raw=result[kind,cap,"raw"];aware=result[kind,cap,"compound"]
        expected_delta=aware["metrics"]["test"]["tokens_total"]-raw["metrics"]["test"]["tokens_total"]
        checks={"n":len(splits["test"]),
                "raw_tokens":raw["metrics"]["test"]["tokens_total"],
                "compound_tokens":aware["metrics"]["test"]["tokens_total"],
                "delta_compound_minus_raw":expected_delta,
                "raw_actual_vocab":raw["actual_vocab_size"],
                "compound_actual_vocab":aware["actual_vocab_size"]}
        for k,v in checks.items():
            if item.get(k)!=v:
                raise ValueError("paired comparison arithmetic mismatch")
    return {"runs":8,"records":len(seen),"test_deltas":{f"{r['kind']}_{r['requested_vocab_cap']}":
                r["delta_compound_minus_raw"] for r in d["comparisons"]}}


def audit(path:Path=ROOT/"receipt_010.packed.json.xz")->dict:
    for name,expected in SOURCE_SHA256.items():
        if hashlib.sha256((ROOT.parents[1]/name).read_bytes()).hexdigest()!=expected:
            raise ValueError("frozen source digest mismatch")
    return verify_document(unpacked_receipt(path))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2))
