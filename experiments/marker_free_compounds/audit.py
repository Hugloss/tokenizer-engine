"""EXP011 receipt auditor; no fitted models, SentencePiece imports or external data.

Reconstruct the original JSON, verify frozen source and reconcile all word,
cohort, grouped and paired evidence. Model hashes identify uncommitted weights;
this auditor does not independently rerun those model decoders.
"""
import hashlib
import json
import lzma
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PROJECT=ROOT.parents[1]
sys.path.insert(0,str(ROOT.parent/"compound_lattice"))
from fixture import make_fixture
sys.path.remove(str(ROOT.parent/"compound_lattice"))
from tokenizer_engine.compounds import CompoundTokenizer

SOURCE_COMMIT="6ffe6324fd5a0cfb8db87f04c1ba9cf8385e151c"
RAW_SHA256="5f7414a23f34374ddd05e517e7ea3d78595865ad02463009671c374ad482b821"
PACK_SHA256="c85a70cdcab81db1a69600c2d12e7f061d912b24e2260d71bc713280c08fd99e"
SOURCES={
    "experiments/compound_lattice/fixture.py":"3eb694f4f1a9a0230986efd0181d08eb65bca6488adb2e448136aabd17822246",
    "experiments/marker_free_compounds/benchmark.py":"f90b98d9265ec2d22e7dade1a6d4d3678bab2aa2b189819eba5d2a11bc9093c9",
    "src/tokenizer_engine/compounds.py":"56b8bcd65fca058825880eb2861681752f351566771482ea8e0ba42c46585f66",
}
FAMILIES=("bpe","unigram")
CAPS=(384,512)
POLICIES=("raw","components")
SPLITS=("validation","test")
FIELDS=("tokens","segments","unknown_tokens","round_trip")


def expected_rows(splits):
    for family in FAMILIES:
        for cap in CAPS:
            for policy in POLICIES:
                for split in SPLITS:
                    mode="whole" if policy=="raw" else "components"
                    for row in splits[split]:
                        yield family,cap,policy,mode,split,row
                    if policy=="components":
                        for row in splits[split]:
                            yield family,cap,policy,"whole",split,row


def unpacked_receipt(path=ROOT/"receipt_011.packed.json.xz"):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PACK_SHA256:
        raise ValueError("archive SHA-256 mismatch")
    p=json.loads(lzma.decompress(raw),
                 parse_constant=lambda value:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
    if p.get("schema")!="exp011-packed/v1":
        raise ValueError("unknown packed schema")
    d=p["meta"]
    _,splits=make_fixture()
    expected=list(expected_rows(splits))
    if len(expected)!=len(p["predictions"]):
        raise ValueError("incomplete prediction grid")
    d["per_row"]=[]
    for (family,cap,policy,mode,split,row),vals in zip(expected,p["predictions"]):
        if not isinstance(vals,list) or len(vals)!=len(FIELDS):
            raise ValueError("invalid packed prediction")
        r={"family":family,"cap":cap,"policy":policy,"mode":mode,"split":split,
           "source_id":row.source_id,"group":row.group,"word":row.word,
           "n_bytes":len(row.word.encode("utf-8"))}
        r.update(dict(zip(FIELDS,vals)))
        d["per_row"].append(r)
    original=json.dumps(d,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()+b"\n"
    if hashlib.sha256(original).hexdigest()!=RAW_SHA256:
        raise ValueError("raw receipt SHA-256 reconstruction mismatch")
    return d


def metrics(rows):
    toks=[r["tokens"] for r in rows]
    by_group={}
    for group in sorted({r["group"] for r in rows}):
        sub=[r for r in rows if r["group"]==group]
        by_group[group]={"n":len(sub),"tokens":sum(r["tokens"] for r in sub),
                         "roundtrips":sum(r["round_trip"] for r in sub),
                         "segments_total":sum(r["segments"] for r in sub)}
    return {"n":len(rows),"tokens_total":sum(toks),
            "tokens_per_word":statistics.mean(toks),"median_tokens":statistics.median(toks),
            "original_bytes":sum(r["n_bytes"] for r in rows),
            "bytes_per_token":sum(r["n_bytes"] for r in rows)/sum(toks),
            "roundtrips":sum(r["round_trip"] for r in rows),
            "unknown_tokens":sum(r["unknown_tokens"] for r in rows),
            "segments_total":sum(r["segments"] for r in rows),
            "by_group":by_group}


def paired(left,right):
    l={r["source_id"]:r for r in left};r={x["source_id"]:x for x in right}
    if set(l)!=set(r):
        raise ValueError("paired row IDs mismatch")
    diffs=[r[key]["tokens"]-l[key]["tokens"] for key in sorted(l)]
    by_group={}
    for key in sorted(l):
        x,y=l[key],r[key]
        diff=y["tokens"]-x["tokens"]
        v=by_group.setdefault(x["group"],{"n":0,"delta":0,"gains":0,"losses":0,"ties":0})
        v["n"]+=1;v["delta"]+=diff;v["gains"]+=diff<0
        v["losses"]+=diff>0;v["ties"]+=diff==0
    return {"n":len(l),"left_tokens":sum(x["tokens"] for x in l.values()),
            "right_tokens":sum(x["tokens"] for x in r.values()),
            "right_minus_left":sum(diffs),
            "gains":sum(x<0 for x in diffs),"losses":sum(x>0 for x in diffs),
            "ties":sum(x==0 for x in diffs),"by_group":by_group}


def require_equal(actual,expected,subject):
    if actual==expected:
        return
    if isinstance(expected,float) and isinstance(actual,(int,float)):
        if math.isfinite(actual) and abs(actual-expected)<=1e-12:
            return
    raise ValueError(subject+" mismatch")


def verify_document(d):
    vocab,splits=make_fixture()
    if (d.get("experiment")!="011" or d.get("synthetic_only") is not True
            or d.get("source_commit")!=SOURCE_COMMIT or d.get("source_sha256")!=SOURCES
            or d.get("sentencepiece")!="0.2.1" or d.get("lexicon_size")!=len(vocab)):
        raise ValueError("source/runtime identity mismatch")
    if (len(d.get("cpu_affinity",[]))!=2 or d.get("families")!=list(FAMILIES)
            or d.get("requested_caps")!=list(CAPS) or d.get("policies")!=list(POLICIES)
            or d.get("sizes")!={k:len(v) for k,v in splits.items()}):
        raise ValueError("fit policy mismatch")
    expected=list(expected_rows(splits))
    if len(d["per_row"])!=len(expected):
        raise ValueError("incomplete per-row receipts")
    splitter=CompoundTokenizer(vocab)
    segment_count={row.word:len(splitter.analyze(row.word)[0].pieces)
                   for split in SPLITS for row in splits[split]}
    grouped={}
    for reference,rec in zip(expected,d["per_row"]):
        family,cap,policy,mode,split,row=reference
        id_fields={"family":family,"cap":cap,"policy":policy,"mode":mode,"split":split,
                   "source_id":row.source_id,"group":row.group,"word":row.word,
                   "n_bytes":len(row.word.encode("utf-8"))}
        if any(rec.get(k)!=v for k,v in id_fields.items()):
            raise ValueError("word identity mismatch")
        if (type(rec.get("tokens")) is not int or rec["tokens"]<=0
                or type(rec.get("segments")) is not int
                or rec["segments"]!=(1 if mode=="whole" else segment_count[row.word])
                or type(rec.get("unknown_tokens")) is not int or
                not 0<=rec["unknown_tokens"]<=rec["tokens"] or
                rec.get("round_trip") is not True):
            raise ValueError("invalid token/roundtrip/segment evidence")
        grouped.setdefault((family,cap,policy,mode,split),[]).append(rec)
    fits=d.get("fits",[])
    if len(fits)!=8:
        raise ValueError("incomplete model fit grid")
    seen=set()
    for fit in fits:
        k=(fit["family"],fit["requested_cap"],fit["policy"])
        if k not in {(f,c,p) for f in FAMILIES for c in CAPS for p in POLICIES} or k in seen:
            raise ValueError("duplicate or unknown trained arm")
        seen.add(k)
        if (type(fit["actual_vocab"]) is not int or not 0<fit["actual_vocab"]<=k[1]
                or len(fit["model_sha256"])!=64 or len(fit["source_text_sha256"])!=64
                or not math.isfinite(fit["fit_seconds"]) or fit["fit_seconds"]<0):
            raise ValueError("invalid fit metadata")
        words=[row.word for row in splits["train"]]*8+sorted(vocab)
        lines=words if k[2]=="raw" else [
            piece.surface for w in words for piece in splitter.analyze(w)[0].pieces]
        text="\n".join(lines)+"\n"
        training={"source_words":len(words),"lines":len(lines),
                  "original_word_utf8_bytes":sum(len(w.encode("utf-8")) for w in words),
                  "line_utf8_bytes":sum(len(w.encode("utf-8")) for w in lines),
                  "file_bytes_including_newlines":len(text.encode("utf-8")),
                  "extra_newline_bytes":len(lines)-len(words)}
        require_equal(fit["training"],training,"training metadata")
        require_equal(fit["source_text_sha256"],hashlib.sha256(text.encode("utf-8")).hexdigest(),"training digest")
        opts={"model_type":k[0],"vocab_size":k[1],"character_coverage":1.0,
              "byte_fallback":True,"hard_vocab_limit":False,"num_threads":2,
              "input_sentence_size":0,"shuffle_input_sentence":False,
              "normalization_rule_name":"identity","add_dummy_prefix":False,
              "remove_extra_whitespaces":False,"split_by_whitespace":False,
              "bos_id":-1,"eos_id":-1,"pad_id":-1,"unk_id":0}
        require_equal(fit["trainer_options"],opts,"trainer options")
        expected_metrics={}
        for split in SPLITS:
            mode="whole" if k[2]=="raw" else "components"
            expected_metrics[split]=metrics(grouped[k+(mode,split)])
            if k[2]=="components":
                expected_metrics[split+"_same_model_whole"]=metrics(grouped[k+("whole",split)])
        if set(fit["metrics"])!=set(expected_metrics):
            raise ValueError("metric inventory mismatch")
        for cohort,want in expected_metrics.items():
            got=fit["metrics"][cohort]
            for field,val in want.items():
                require_equal(got[field],val,"metric/"+cohort+"/"+field)
    pairs=[]
    for family in FAMILIES:
        for cap in CAPS:
            pairs.append({"family":family,"requested_cap":cap,
               "different_training_policy":paired(grouped[family,cap,"raw","whole","test"],
                    grouped[family,cap,"components","components","test"]),
               "same_model_inference":paired(grouped[family,cap,"components","whole","test"],
                    grouped[family,cap,"components","components","test"])})
    if d.get("comparisons")!=pairs:
        raise ValueError("paired comparison arithmetic mismatch")
    return {"fits":len(seen),"word_observations":len(expected),
            "test_deltas":{f"{p['family']}_{p['requested_cap']}":{
                "training_delta":p["different_training_policy"]["right_minus_left"],
                "inference_delta":p["same_model_inference"]["right_minus_left"]}
                for p in pairs}}


def audit(path=ROOT/"receipt_011.packed.json.xz"):
    for pathrel,hash_value in SOURCES.items():
        if hashlib.sha256((PROJECT/pathrel).read_bytes()).hexdigest()!=hash_value:
            raise ValueError("frozen source SHA-256 mismatch")
    return verify_document(unpacked_receipt(path))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,ensure_ascii=False,indent=2))
