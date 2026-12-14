"""EXP009 independent exact receipt reconstruction and metric audit."""

from collections import Counter
from dataclasses import asdict
import hashlib
import json
import lzma
import math
from pathlib import Path

from fixture import make_fixture

ROOT=Path(__file__).parent
SOURCE_COMMIT="e865dde1e281fefe88d7ba01dcf21c590e5037d7"
RAW_SHA256="29f96744ebdeecda3435c4dbca4ce0976f15a594d04a7ab27b42f87e5c0b1e4b"
PACK_SHA256="adc280f78e6e768f00bb6b02fe22d88794e0f813610ad92a2b31ed8293dbe965"
SOURCE_SHA256={
    "src/tokenizer_engine/compounds.py":"56b8bcd65fca058825880eb2861681752f351566771482ea8e0ba42c46585f66",
    "experiments/compound_ambiguity/benchmark.py":"7582268fca36efcc81bea92e813ea1f018e4b2cc7dd79a86f010eecdcdfc3047",
    "experiments/compound_ambiguity/fixture.py":"0412c922d2176a7655c7b8f7ba14a140ba5768341c2d81de4b7601b1226633f3",
}
ARMS=("ranked","conservative")
PRED_KEYS=("cuts","lexemes","status","abstained","reason","had_whole","had_compound",
           "round_trip","suggested_split","whole_round_trip")


def unpacked_receipt(path:Path=ROOT/"receipt_009.packed.json.xz") -> dict:
    compressed=path.read_bytes()
    if hashlib.sha256(compressed).hexdigest()!=PACK_SHA256:
        raise ValueError("packed evidence digest mismatch")
    p=json.loads(lzma.decompress(compressed),
                 parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
    if p.get("schema")!="exp009-packed/v1":
        raise ValueError("packed schema mismatch")
    doc=p["meta"]
    _,splits=make_fixture()
    expected=[(arm,split,row) for arm in ARMS for split,rows in splits.items() for row in rows]
    if len(p["predictions"])!=len(expected):
        raise ValueError("incomplete prediction grid")
    doc["per_row"]=[]
    for (arm,split,row),vals in zip(expected,p["predictions"]):
        if not isinstance(vals,list) or len(vals)!=len(PRED_KEYS):
            raise ValueError("invalid packed prediction")
        r={"arm":arm,"split":split,"source_id":row.source_id,"group":row.group,
           "word":row.word,"gold_cuts":row.cuts}
        r.update(dict(zip(PRED_KEYS,vals)))
        doc["per_row"].append(r)
    original=json.dumps(doc,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()+b"\n"
    if hashlib.sha256(original).hexdigest()!=RAW_SHA256:
        raise ValueError("original JSON reconstruction digest mismatch")
    return doc


def verify_document(d:dict)->dict:
    lexicon,splits=make_fixture()
    if (d.get("experiment")!="009" or d.get("synthetic_only") is not True
            or d.get("source_commit")!=SOURCE_COMMIT or d.get("source_sha256")!=SOURCE_SHA256
            or d.get("lexicon_size")!=len(lexicon)):
        raise ValueError("source or lexicon identity invalid")
    if len(d.get("cpu_affinity",[]))!=2 or d.get("arms")!=list(ARMS):
        raise ValueError("CPU or arm policy mismatch")
    if d.get("cohorts")!={s:len(rows) for s,rows in splits.items()}:
        raise ValueError("cohort sizes mismatch")
    fixture_hash=hashlib.sha256(json.dumps(
       {key:[asdict(row) for row in rows] for key,rows in splits.items()},
       sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    if d.get("fixture_sha256")!=fixture_hash:
        raise ValueError("fixture identity mismatch")
    expected={(arm,s,row.source_id):row for arm in ARMS for s,rows in splits.items() for row in rows}
    seen={}; bycohort={}
    for r in d["per_row"]:
        key=(r["arm"],r["split"],r["source_id"])
        if key not in expected or key in seen:
            raise ValueError("unrecognized/duplicate row")
        row=expected[key]
        if (r["group"]!=row.group or r["word"]!=row.word or tuple(r["gold_cuts"])!=row.cuts):
            raise ValueError("row or authored label mismatch")
        if (r["cuts"]!=sorted(set(r["cuts"])) or any(type(c) is not int or c<1 or c>=len(row.word) for c in r["cuts"])
                or len(r["lexemes"])!=len(r["cuts"])+1
                or r["status"] not in ("recognized","unknown")
                or r["round_trip"] is not True):
            raise ValueError("invalid predicted segmentation/reversibility")
        clash=row.group.startswith("collision_")
        if (r["had_whole"] != (row.group!="unknown" and row.group!="novel_s_compound")
                or r["had_compound"]!=clash
                or r["reason"]!=("whole_word_vs_compound" if clash else "none")
                or r["abstained"]!=(clash and r["arm"]=="conservative")):
            raise ValueError("structural ambiguity or abstention mismatch")
        seen[key]=r
        bycohort.setdefault((r["arm"],r["split"]),[]).append((row,r))
    if set(seen)!=set(expected):
        raise ValueError("incomplete per-row receipts")
    if set(d["metrics"])!=set(ARMS):
        raise ValueError("incomplete metric grid")
    summary={}
    for arm in ARMS:
        if set(d["metrics"][arm])!=set(splits):
            raise ValueError("incomplete cohort metric grid")
        summary[arm]={}
        for split,rows in splits.items():
            observations=bycohort[(arm,split)]
            exact=abst=recognized=roundtrip=tp=fp=fn=correct_nonabst=0
            groups={}
            for row,r in observations:
                pred=set(r["cuts"]);gold=set(row.cuts)
                ok=pred==gold
                exact+=ok;abst+=r["abstained"];recognized+=r["status"]=="recognized"
                roundtrip+=r["round_trip"]
                tp+=len(pred&gold);fp+=len(pred-gold);fn+=len(gold-pred)
                correct_nonabst+=ok and not r["abstained"]
                bucket=groups.setdefault(row.group,{"n":0,"correct":0,"abstained":0,
                                                     "false_splits":0,"missed_splits":0})
                bucket["n"]+=1;bucket["correct"]+=ok;bucket["abstained"]+=r["abstained"]
                bucket["false_splits"]+=not gold and bool(pred)
                bucket["missed_splits"]+=bool(gold) and not bool(pred)
            p=tp/(tp+fp) if tp+fp else 0
            recall=tp/(tp+fn) if tp+fn else 0
            expected_metrics={"n":len(rows),"correct":exact,"accuracy":exact/len(rows),
                              "recognized":recognized,"abstained":abst,
                              "coverage":(len(rows)-abst)/len(rows),
                              "correct_nonabstained":correct_nonabst,
                              "selective_accuracy":correct_nonabst/(len(rows)-abst),
                              "utf8_roundtrips":roundtrip,"tp":tp,"fp":fp,"fn":fn,
                              "precision":p,"recall":recall,
                              "f1":2*p*recall/(p+recall) if p+recall else 0,
                              "by_group":groups}
            got=d["metrics"][arm][split]
            if set(got)!=set(expected_metrics):
                raise ValueError("metric shape mismatch")
            for key,expected_val in expected_metrics.items():
                actual=got[key]
                if isinstance(expected_val,float):
                    if not math.isfinite(actual) or abs(actual-expected_val)>1e-12:
                        raise ValueError("metric arithmetic mismatch")
                elif actual!=expected_val:
                    raise ValueError("metric count/group mismatch")
            summary[arm][split]={"n":len(rows),"correct":exact,"abstained":abst,
                                 "coverage":(len(rows)-abst)/len(rows)}
    return summary


def audit(path:Path=ROOT/"receipt_009.packed.json.xz")->dict:
    for name,expected in SOURCE_SHA256.items():
        p=ROOT.parents[1]/name
        if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
            raise ValueError("source SHA-256 mismatch")
    return verify_document(unpacked_receipt(path))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2))
