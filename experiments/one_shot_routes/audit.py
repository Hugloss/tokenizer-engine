"""Independent EXP025 receipt/source auditor without SentencePiece model fits.

Checks exact original synthetic test identity, full-route outcomes, every
five-way cold timing round and negative outcomes. It cannot certify model
training provenance beyond archived source/model identities or Swedish gold.
"""
from argparse import ArgumentParser
import hashlib
import json
import lzma
import math
from pathlib import Path
import re
import statistics

ROOT=Path(__file__).resolve().parents[2]
GRID=(("bpe",512,"raw"),("bpe",512,"hybrid"),
      ("unigram",512,"raw"),("unigram",512,"hybrid"))
ARMS=("codec_only","direct_k1","direct_k3","snapshot16_k1","snapshot16_k3")
SOURCES=(
    "src/tokenizer_engine/compounds.py",
    "src/tokenizer_engine/compound_routing.py",
    "src/tokenizer_engine/compound_snapshot.py",
    "experiments/compound_lattice/fixture.py",
    "experiments/marker_free_compounds/benchmark.py",
    "experiments/hybrid_compounds/benchmark.py",
    "experiments/compiled_route_depths/benchmark.py",
    "experiments/competitive_codec_routes/benchmark.py",
    "experiments/one_shot_routes/benchmark.py",
)


def require(ok, message):
    if not ok: raise ValueError(message)


def sha(s):
    return type(s) is str and bool(re.fullmatch(r"[a-f0-9]{64}",s))


def pairs(items):
    result={}
    for key,value in items:
        require(key not in result,"duplicate JSON key: "+key)
        result[key]=value
    return result


def read_receipt(path):
    path=Path(path)
    data=path.read_bytes()
    if path.suffix==".xz":
        data=lzma.decompress(data)
    return json.loads(data.decode("utf-8"),object_pairs_hook=pairs)


def summarize(rows):
    return {
        "n":len(rows),
        "whole_tokens":sum(r["whole"] for r in rows),
        "direct_k1_tokens":sum(r["direct_k1"] for r in rows),
        "direct_k3_tokens":sum(r["direct_k3"] for r in rows),
        "snapshot16_k1_tokens":sum(r["snapshot16_k1"] for r in rows),
        "snapshot16_k3_tokens":sum(r["snapshot16_k3"] for r in rows),
        "public_parity_k1":sum(r["public_parity_k1"] for r in rows),
        "public_parity_k3":sum(r["public_parity_k3"] for r in rows),
        "direct_k1_compounds":sum(r["selected"]["direct_k1"]=="compound" for r in rows),
        "direct_k3_compounds":sum(r["selected"]["direct_k3"]=="compound" for r in rows),
        "snapshot16_k1_compounds":sum(r["selected"]["snapshot16_k1"]=="compound" for r in rows),
        "snapshot16_k3_compounds":sum(r["selected"]["snapshot16_k3"]=="compound" for r in rows),
        "unknown_whole_tokens":sum(r["unknown_whole"] for r in rows),
        "unknown_direct_tokens":sum(r["unknown_direct_k1"] for r in rows),
        "groups":{group:{
            "n":sum(r["group"]==group for r in rows),
            "direct_k1":sum(r["direct_k1"] for r in rows if r["group"]==group),
            "whole":sum(r["whole"] for r in rows if r["group"]==group),
        } for group in sorted({r["group"] for r in rows})},
    }


def audit_receipt(raw, *, source_root=ROOT, check_sources=True):
    require(type(raw) is dict and raw.get("schema_version")==1
            and raw.get("experiment")=="EXP025","wrong experiment/schema")
    env=raw.get("environment")
    require(type(env) is dict and env.get("hashseed")=="0"
            and env.get("sentencepiece")=="0.2.1"
            and env.get("timing_unit")=="nanoseconds"
            and type(env.get("cpu_affinity")) is list
            and len(env["cpu_affinity"])==2 and env["cpu_affinity"][0]!=env["cpu_affinity"][1]
            and all(type(x) is int and x>=0 for x in env["cpu_affinity"]),
            "unqualified environment")
    w=raw.get("workload")
    require(type(w) is dict
            and [w.get(k) for k in ("train","validation","test","lexicon_size")]==[122,98,93,37]
            and w.get("grid")==[list(x) for x in GRID]
            and w.get("arms")==list(ARMS)
            and w.get("rounds_per_model")==9
            and w.get("real_swedish_gold") is False,
            "original fixture/budget changed")
    source=raw.get("source_sha256")
    require(type(source) is dict and set(source)==set(SOURCES)
            and all(sha(s) for s in source.values()),"missing source SHA")
    if check_sources:
        for path in SOURCES:
            require(hashlib.sha256((Path(source_root)/path).read_bytes()).hexdigest()==source[path],
                    "source SHA mismatch: "+path)
    models=raw.get("models")
    require(type(models) is list and len(models)==4,"expected four codecs")
    original_ids=None
    training_by_policy={}
    output={}
    for (family,cap,policy),item in zip(GRID,models):
        require(type(item) is dict and type(item.get("model")) is dict,"model missing")
        model=item["model"]
        require((model.get("family"),model.get("requested_cap"),model.get("policy"))
                ==(family,cap,policy)
                and type(model.get("realized_vocab")) is int
                and 259<=model["realized_vocab"]<=512
                and all(sha(model.get(k)) for k in (
                    "model_sha256","canonical_model_sha256","training_sha256")),
                "model grid/identity invalid")
        exposure=model.get("exposure")
        require(type(exposure) is dict and exposure.get("original_utf8_bytes")==11366,
                "original training source byte exposure changed")
        if policy in training_by_policy:
            require(training_by_policy[policy]==model["training_sha256"],
                    "training text differed for same policy")
        else: training_by_policy[policy]=model["training_sha256"]
        options=model.get("trainer_options")
        require(type(options) is dict
                and options.get("model_type")==family
                and options.get("vocab_size")==cap
                and options.get("byte_fallback") is True
                and options.get("normalization_rule_name")=="identity"
                and options.get("add_dummy_prefix") is False
                and options.get("remove_extra_whitespaces") is False
                and options.get("split_by_whitespace") is False
                and options.get("num_threads")==2,
                "historical EXP012 trainer options altered")
        rows=item.get("test_rows")
        require(type(rows) is list and len(rows)==93,"expected all original test rows")
        ids=[]
        for row in rows:
            require(type(row) is dict and type(row.get("word")) is str
                    and row["word"] and type(row.get("group")) is str
                    and type(row.get("source_id")) is str
                    and row["source_id"]==f'EXP008|{row["group"]}|{row["word"]}',
                    "test source identity changed")
            fold=hashlib.sha256(row["source_id"].encode("utf-8")).digest()[0]%3
            require(fold==2,"test/train fold leakage")
            ids.append(row["source_id"])
            require(row.get("n_bytes")==len(row["word"].encode("utf-8"))
                    and row.get("known_simplex") is (row["group"]=="known_simplex")
                    and row.get("original_bytes_exact") is True,
                    "byte length or roundtrip claim missing")
            for key in ("whole","direct_k1","direct_k3","snapshot16_k1",
                        "snapshot16_k3","unknown_whole","unknown_direct_k1"):
                require(type(row.get(key)) is int and row[key]>=0,
                        "missing/invalid token count "+key)
            require(row["whole"]>0
                    and 0<row["direct_k1"]<=row["whole"]
                    and 0<row["direct_k3"]<=row["direct_k1"]
                    and 0<row["snapshot16_k1"]<=row["whole"]
                    and 0<row["snapshot16_k3"]<=row["snapshot16_k1"],
                    "token monotonicity failed")
            for flag,depth in (("public_parity_k1","k1"),("public_parity_k3","k3")):
                require(type(row.get(flag)) is bool
                        and row[flag] is ((row["direct_"+depth]
                                          ==row["snapshot16_"+depth])
                                         or row[flag] is False),
                        "malformed parity flag")
                if row[flag]:
                    require(row["direct_"+depth]==row["snapshot16_"+depth],
                            "parity claim conflicts with token count")
            selected=row.get("selected")
            reasons=row.get("route_decision_reasons")
            outcomes=row.get("route_candidate_outcomes")
            require(type(selected) is dict and set(selected)==set(ARMS[1:])
                    and type(reasons) is dict and set(reasons)==set(ARMS[1:])
                    and type(outcomes) is dict and set(outcomes)==set(ARMS[1:]),
                    "complete route decisions missing")
            for arm in ARMS[1:]:
                require(selected[arm] in ("whole","compound")
                        and type(reasons[arm]) is str and reasons[arm]
                        and type(outcomes[arm]) is dict
                        and outcomes[arm].get("whole")==1
                        and all(type(x) is int and x>=0 for x in outcomes[arm].values()),
                        "invalid route reason/candidate evidence")
                require((selected[arm]=="compound") is
                        (row[arm]<row["whole"]),
                        "selected source/token savings inconsistent")
            require(type(row.get("whole_protected")) is bool
                    and (not row["known_simplex"] or row["whole_protected"])
                    and (not row["whole_protected"] or selected["direct_k1"]=="whole"),
                    "known complete-word protection violated")
        require(len(set(ids))==93,"duplicate source identities in held-out test")
        compared=tuple(sorted(ids))
        if original_ids is None: original_ids=compared
        else: require(original_ids==compared,"model training arms used different test forms")
        require(sha(item.get("test_signature_sha256"))
                and item.get("test_summary")==summarize(rows),
                "per-word summary/digest invalid")
        timing=item.get("timing")
        require(type(timing) is dict and timing.get("arms")==list(ARMS),
                "five-arm timing metadata missing")
        rounds=timing.get("rounds")
        require(type(rounds) is list and len(rounds)==9,"incomplete five-way timing rounds")
        for i,rec in enumerate(rounds):
            expected=list(ARMS[i%len(ARMS):]+ARMS[:i%len(ARMS)])
            require(type(rec) is dict
                    and set(rec)=={"round","order",*(arm+"_ns" for arm in ARMS)}
                    and rec.get("round")==i and rec.get("order")==expected
                    and all(type(rec.get(arm+"_ns")) is int and rec[arm+"_ns"]>0
                            for arm in ARMS),
                    "wrong timing order or raw sample")
        sha_original=hashlib.sha256(json.dumps(rounds,sort_keys=True,
                                                separators=(",",":")).encode()).hexdigest()
        require(timing.get("rounds_sha256")==sha_original,
                "original nonmedian timing changed")
        medians={arm+"_ns":statistics.median(round_row[arm+"_ns"] for round_row in rounds)
                 for arm in ARMS}
        require(timing.get("median_ns")==medians,"median mismatch")
        ratios={
            "snapshot16_k1_over_direct_k1":medians["snapshot16_k1_ns"]/medians["direct_k1_ns"],
            "snapshot16_k3_over_direct_k3":medians["snapshot16_k3_ns"]/medians["direct_k3_ns"],
            "direct_k1_over_codec_only":medians["direct_k1_ns"]/medians["codec_only_ns"],
            "direct_k3_over_codec_only":medians["direct_k3_ns"]/medians["codec_only_ns"],
        }
        supplied=timing.get("ratios")
        require(type(supplied) is dict and set(supplied)==set(ratios)
                and all(type(supplied[k]) in (float,int)
                        and math.isfinite(supplied[k])
                        and math.isclose(supplied[k],v,rel_tol=1e-12)
                        for k,v in ratios.items()),
                "speedup arithmetic altered")
        output[f"{family}:{cap}:{policy}"]={
            "realized_vocab":model["realized_vocab"],
            "whole_tokens":item["test_summary"]["whole_tokens"],
            "direct_k1_tokens":item["test_summary"]["direct_k1_tokens"],
            "direct_k3_tokens":item["test_summary"]["direct_k3_tokens"],
            "parity_k1":item["test_summary"]["public_parity_k1"],
            "parity_k3":item["test_summary"]["public_parity_k3"],
            "speedups":ratios,
        }
    require(output["bpe:512:raw"]["whole_tokens"]==198
            and output["bpe:512:hybrid"]["whole_tokens"]==194,
            "EXP012 historic BPE512 source counts not reproduced")
    return output


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("receipt",type=Path)
    parser.add_argument("--root",type=Path,default=ROOT)
    args=parser.parse_args()
    print(json.dumps(audit_receipt(read_receipt(args.receipt),
                                   source_root=args.root),sort_keys=True,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
