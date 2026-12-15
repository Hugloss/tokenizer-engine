"""WSD019: independently replay original exposure stratification WITHOUT publisher.

Reads only WSD019 source-ID exposure flags and the already-redacted pinned
WSD014 case decisions. Recomputes every original confusion/paired group.
Cannot independently prove individual TRAIN word-form memberships without
re-reading the publisher ZIP; this limitation is part of the trust contract.
"""
from hashlib import sha1,sha256
import json
from pathlib import Path

from experiments.swewic_char_context.audit import (
    audit as old_wsd014_audit,
    SUMMARY as OLD_SUMMARY,
    TRACES as OLD_TRACES,
)
from experiments.swewic_evaluation import inspect_publisher_zip as publisher


ROOT=Path(__file__).resolve().parents[2]
ORIGINAL="f994f5d8be7f5772305ed4ea8288ada9dfb6c90b341cc29fa28a7521ee1d40e7"
MEASURED="4751ef7ac2458779da0144ba7bf0d3f11fb3bfee"
PREREGISTERED="f41cbe47e724040cf3f4d71a9cbe8dfcd8b0c4d6"
ORIGINAL_WSD014_TRACE_BLOB="2e6e4a87ce2de85871582997a40f2d37b862847d"
SOURCE_GIT_BLOBS={
    "experiments/swewic_lexical_exposure/PROTOCOL_WSD019.md": "37bc4d8e9c61762385d4e18eb841ec0c18e6eaaf",
    "experiments/swewic_lexical_exposure/exposure.py": "af764a910f2646949a700a9a7beadf951017b2b8",
    "experiments/swewic_lexical_exposure/evaluate.py": "3def7c1d1537e7a4e6cea4e9b83149db9b7ed08a",
    "experiments/swewic_context_baselines/evaluate.py": "f173f88d4308daf90bf2d2648a2a7fa571795197",
    "experiments/swewic_char_context/audit.py": "eaf8b06fe497d934a74051de39045b6c59381c83"
}
SOURCE_SHA256={
    "experiments/swewic_char_context/audit.py": "d0d863d293a349993d02ff3bfffeffef635240d2a6c199aa53661211221dca83",
    "experiments/swewic_context_baselines/evaluate.py": "b8981040df799455c1efe03233009ff91d3f64f5e56f251ddda9d64b3472feba",
    "experiments/swewic_lexical_exposure/PROTOCOL_WSD019.md": "3e18619ccf04a759cd320fce87b3090ea4b6a9961e5f7608afcaec19d043f997",
    "experiments/swewic_lexical_exposure/evaluate.py": "26b9246bcd648b86f3f47fa9badb4bc66c26d2a627478374f195ce1f488240ea",
    "experiments/swewic_lexical_exposure/exposure.py": "f407d348889032d8d94c839c01d04a874ffc311a91c67659fe41e8a030658c09"
}
COHORTS=("both_seen","one_seen","neither_seen")
MODELS=("word_idf","char_idf","blend_50_50")
SCOPE="original_publisher_exposure_post_existing_test_descriptive"
LIMIT_N=30
LIMIT_CLASS=10


def require(ok,where):
    if not ok:
        raise ValueError("WSD019 audit: "+where)


def canonical_digest(value):
    return sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,
                             separators=(",",":"),allow_nan=False)
                  .encode("utf-8")).hexdigest()


def original_bytes(value):
    return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False,
                       allow_nan=False)+"\n").encode("utf-8")


def git_blob(data):
    return sha1(b"blob "+str(len(data)).encode("ascii")+b"\x00"+data).hexdigest()


def source_check():
    for path,blob in SOURCE_GIT_BLOBS.items():
        raw=(ROOT/path).read_bytes()
        require(git_blob(raw)==blob,"original Git blob drift: "+path)
        require(sha256(raw).hexdigest()==SOURCE_SHA256[path],
                "original byte SHA mismatch: "+path)
    require(git_blob(OLD_TRACES.read_bytes())==ORIGINAL_WSD014_TRACE_BLOB,
            "original prior WSD014 redacted Boolean traces changed")


def _confusion(rows,name):
    n=len(rows)
    tp=sum(x["gold_same"] and x["decisions"][name] for x in rows)
    tn=sum(not x["gold_same"] and not x["decisions"][name] for x in rows)
    fp=sum(not x["gold_same"] and x["decisions"][name] for x in rows)
    fn=sum(x["gold_same"] and not x["decisions"][name] for x in rows)
    same,different=tp+fn,tn+fp
    return {
        "n":n,"same":same,"different":different,
        "tp":tp,"tn":tn,"fp":fp,"fn":fn,"correct":tp+tn,
        "accuracy":(tp+tn)/n if n else None,
        "balanced_accuracy":(tp/same+tn/different)/2
            if same and different else None,
        "same_recall":tp/same if same else None,
        "different_recall":tn/different if different else None,
    }


def _paired(rows):
    counts={"both_correct":0,"word_only_correct":0,
            "char_only_correct":0,"both_wrong":0}
    for x in rows:
        w=x["decisions"]["word_idf"] is x["gold_same"]
        c=x["decisions"]["char_idf"] is x["gold_same"]
        key=("both_correct" if w and c else
             "word_only_correct" if w else
             "char_only_correct" if c else "both_wrong")
        counts[key]+=1
    return {
        "n":len(rows),**counts,
        "char_minus_word_correct":
            counts["char_only_correct"]-counts["word_only_correct"],
    }


def _stats(rows):
    n=len(rows)
    same=sum(x["gold_same"] for x in rows)
    return {
        "n":n,"same":same,"different":n-same,
        "sufficient_descriptive_support":n>=LIMIT_N and
            min(same,n-same)>=LIMIT_CLASS,
        "models":{name:_confusion(rows,name) for name in MODELS},
        "paired_char_vs_word":_paired(rows),
    }


def _groups(rows,key,options):
    partitions={option:[] for option in options}
    for case in rows:
        require(case[key] in partitions,"unknown source-defined stratum")
        partitions[case[key]].append(case)
    out={str(k).lower() if type(k) is bool else k:_stats(v)
         for k,v in partitions.items()}
    require(sum(s["n"] for s in out.values())==len(rows),
            "cases disappeared in source stratum")
    return out


def _validate_flags(case_rows,split):
    expected=500 if split=="dev" else 1000
    require(type(case_rows) is list and len(case_rows)==expected,
            "original complete source-ID flag cohort required")
    result=[]
    for i,rec in enumerate(case_rows,1):
        require(type(rec) is dict and set(rec)=={
            "case_id","train_exposure","within_pair_same_surface",
            "router_both_compatible","dev_any_seen",
        },"no source text, per-lexeme hash or extra redacted row fields")
        require(rec["case_id"]==f"{split}:{i}","original source ID/order changed")
        require(rec["train_exposure"] in COHORTS,
                "invalid original focal training exposure")
        require(type(rec["within_pair_same_surface"]) is bool and
                type(rec["router_both_compatible"]) is bool,
                "original source Boolean flags required")
        if split=="dev":
            require(rec["dev_any_seen"] is None,
                    "development source must not borrow a DEV-self exposure")
        else:
            require(type(rec["dev_any_seen"]) is bool,
                    "complete original DEV overlap flag required")
        result.append(rec)
    return result


def independent_audit(data,*,strict_sha=True,verify_git_sources=False):
    require(type(data) is dict,"original receipt object")
    if strict_sha:
        require(sha256(original_bytes(data)).hexdigest()==ORIGINAL,
                "whole original archive hash changed")
    require(data.get("study")=="WSD019" and data.get("scope")==SCOPE,
            "study scope")
    require(data.get("source_commit")==MEASURED,
            "measured original Git checkout")
    require(data.get("source_zip_sha256")==publisher.ZIP_SHA256 and
            data.get("source_members_sha256")==dict(publisher.MEMBER_SHA256),
            "original publisher ZIP/member SHA256 mismatch")
    require(data.get("cpu_affinity")==[0,1] and data.get("python")=="3.11.18"
            and data.get("hash_seed")=="0",
            "original two-core Python checkout changed")
    require(data.get("original_source_counts")=={
        "train":4486,"dev":500,"test":1000},
        "source cardinalities")
    require(data.get("train_focus_forms_count")==1768 and
            data.get("dev_focus_forms_count")==570,
            "original source verified exact-surface inventory count changed")
    for flag in (
        "train_focus_forms_exported","per_word_hashes_exported",
        "model_fit_or_selection","new_threshold_chosen",
        "publisher_text_committed",
    ):
        require(data.get(flag) is False,"source/policy trust flag: "+flag)
    require(data.get("original_source_read_passes_per_member")==1,
            "once-read source member contract")
    require(data.get("known_dev_test_exact_pair_duplicate")==[
        "dev:4","test:455"],"known publisher leakage identity")
    require(data.get("old_WSD014_traces_sha256")=={
        "dev":"358dd3dd537fd397b3009f6e96441c6f4f9b06285878994589f5d148e6ed50cb",
        "test":"5f59ad002a2a5b9b5bb5c6d318cbf90e8aaaef3dc2c96143a326f8ee26c2d17a",
    },"historical original source prediction trace SHA")
    require(data.get("original_source_sha256")==SOURCE_SHA256,
            "original source script identities")
    if verify_git_sources:
        source_check()
    raw_flags=data.get("case_flags")
    require(type(raw_flags) is dict and set(raw_flags)=={"dev","test"},
            "complete 500/1000 exposed source ID inventories required")
    require(data.get("case_flags_sha256")==canonical_digest(raw_flags),
            "redacted exposure flag full integrity hash altered")
    flags={name:_validate_flags(raw_flags[name],name)
           for name in ("dev","test")}
    old_summary=json.loads(OLD_SUMMARY.read_text(encoding="utf-8"))
    old_traces=json.loads(OLD_TRACES.read_text(encoding="utf-8"))
    replay=old_wsd014_audit(old_summary,old_traces)
    require(replay["baseline_clean_correct"]==542 and
            replay["char_clean_correct"]==569,
            "historic old source original prior model no-source audit failed")
    out={}
    for split in ("dev","test"):
        source=old_traces["complete_"+split+"_trace"]
        require(len(flags[split])==len(source),"joined ID cardinality")
        out[split]=[]
        for f,case in zip(flags[split],source,strict=True):
            require(f["case_id"]==case["case_id"],
                    "exposure source IDs do not align with prior decisions")
            out[split].append({
                **f,"gold_same":case["gold_same"],
                "decisions":case["decisions"],
            })
    dev,test=out["dev"],out["test"]
    clean=[x for x in test if x["case_id"]!="test:455"]
    router=[x for x in clean if x["router_both_compatible"]]
    require(len(clean)==999 and len(router)==997,
            "existing original source cleaning/eligibility mask changed")
    views={
        "dev_all":_stats(dev),
        "test_full":_stats(test),
        "test_primary_clean":_stats(clean),
        "test_router_clean":_stats(router),
        "dev_by_train_exposure":_groups(dev,"train_exposure",COHORTS),
        "test_clean_by_train_exposure":_groups(clean,"train_exposure",COHORTS),
        "test_clean_by_within_pair_same_surface":
            _groups(clean,"within_pair_same_surface",(True,False)),
        "test_clean_by_dev_any_seen":_groups(clean,"dev_any_seen",(True,False)),
    }
    require(data.get("scorecards")==views and
            data.get("scorecards_sha256")==canonical_digest(views),
            "all fixed original source strata/confusion/paired metrics differ")
    require(views["test_primary_clean"]["models"]["word_idf"]["correct"]==542
            and views["test_primary_clean"]["models"]["char_idf"]["correct"]==569
            and views["test_primary_clean"]["models"]["blend_50_50"]["correct"]==555
            and views["dev_all"]["models"]["word_idf"]["correct"]==273
            and views["dev_all"]["models"]["char_idf"]["correct"]==285,
            "historic source model aggregate accuracy drift")
    require(type(data.get("limitations")) is list
            and len(data["limitations"])>=5,
            "historic already-viewed test/lemma caveat must remain")
    return {
        "source_verified_by_original_runner":True,
        "publisher_original_downloaded_for_audit":False,
        "public_word_forms_retained":False,
        "old_WSD014_model_replayed_without_refitting":True,
        "flags_audited":1500,
        "clean_test_cases":999,
        "train_unseen_both_forms":views[
            "test_clean_by_train_exposure"]["neither_seen"]["n"],
        "word_correct":542,"char_correct":569,
        "per_word_memberships_independently_rederived":False,
        "code_git_source_pinned":verify_git_sources,
    }


def audit_file(path=None,*,verify_git_sources=False):
    file=Path(path) if path is not None else (
        ROOT/"experiments/swewic_lexical_exposure/receipt_WSD019.json")
    raw=file.read_bytes()
    require(sha256(raw).hexdigest()==ORIGINAL,
            "original complete receipt archive bytes altered")
    return independent_audit(json.loads(raw),strict_sha=True,
                             verify_git_sources=verify_git_sources)


if __name__=="__main__":
    print(audit_file(verify_git_sources=True))
