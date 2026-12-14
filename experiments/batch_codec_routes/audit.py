"""EXP043 independent exact-Git-source, timing and codec-evidence auditor.

Every original measurement is anchored by an independent complete raw-timing
SHA256 pin, not just its median. Validate historic Git source and fixture IDs,
full route checksums, callback counts and unfavorable one-off controls.
Trained BPE model SHA pins attest recorded model identity, not access to the
non-archived proprietary/protobuf model bytes.
"""

import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

from benchmark import DEPTHS, ROUNDS, ROOT, SOURCES, canonical, frozen_workloads, sha, training_text


ORIGINAL_CHECKOUT="c561eb4989452b1d81e5c1808f7b3f830d9cb22a"
BASELINE_MAIN="3af075605244a93d1dfdce8e7aab855af235bef9"
PINS={
    "0":{
        "raw":"98e9e3e76a07c51acf9e3dfd2ccfe9fde7a0fdab67b51a2d537e7a9a59f63f6c",
        "model":"0f618c2c7db3cfae42ab4d8cb3876249eb6e60fe60792c5aa5fa388e2044232d",
    },
    "123":{
        "raw":"e3fbe5544f013721760e39523cc971e1226d3f19a2401e182db263aca936ca34",
        "model":"77626fcd9ef63c7a86e20e738e0f174e066f1cd75f0e585fa6fd0155a499dfee",
    },
}
ROUTE_HASHES=(
    "0c95afd084bf76c0719265be328d11288670e5594e16f4806a47883ce320c05e",
    "bcb1031dffc44d014dfccf586961814b1b2aa0eb629b64bc404426689e273d92",
    "6d6c93c78406999872d957e2e7593c56e6c431f62772c7d4902cb31f41061df7",
    "d44709b73c5e279907c30dc69a51c46c3ae4be2b2c60aae1d1c333d20444c1b0",
    "a2f94dcc0e7bbe48470d14d2c956e451f528433a6727b4ccfdb6d46dff323fc3",
    "be7e4da3d943c8dd28eaa9f6640b13eea99422849b13385a5021768d3ab35bbd",
    "05b7404270136783a2f62abeb7e836a3f037f412981aae88322f68e9ec8fd581",
    "593459725bf35231ee1f096755729dba05c5e67bae3959377bed101aa4d17128",
    "f8b2217317a061ef929b6051943730d5280810fee140703e71afdaf3044d3b23",
    "fd09ebade48c3e6cb93fca9ab0693226be5654b93a7a0e53fa906e4047f1083e",
)
CALLBACKS={
    "sparse_repeat":(192,48,64,16),
    "dense_repeat":(100,25,12,3),
    "unicode_repeat":(144,36,48,12),
    "unknown_repeat":(64,16,64,16),
    "unique_control":(48,48,16,16),
}
MODEL_TRAIN_SHA="e285ff3d29b288bcf0b3b52e067cc9112db38a2fadcda4c566e3f615f860362d"


def git_bytes(commit,path):
    return subprocess.check_output(
        ["git","show",f"{commit}:{path}"],cwd=ROOT,
    )


def inspect(data):
    seed=data.get("hashseed") if type(data) is dict else None
    if (seed not in PINS or type(data) is not dict
            or data.get("study")!="EXP043" or data.get("protocol")!=1
            or data.get("checkout")!=ORIGINAL_CHECKOUT
            or data.get("rounds")!=ROUNDS
            or data.get("depths")!=list(DEPTHS)):
        raise ValueError("Original EXP043 source, protocol or seed identity changed")
    if type(data.get("python")) is not str or not data["python"].startswith("3.11."):
        raise ValueError("Frozen Python version changed")
    cpus=data.get("cpu_affinity")
    if (type(cpus) is not list or len(cpus)!=2
            or any(type(c) is not int or c<0 for c in cpus)
            or cpus[0]>=cpus[1]):
        raise ValueError("Expected exactly two original pinned CPU cores")
    sources=data.get("source_sha256")
    if type(sources) is not dict or set(sources)!=set(SOURCES):
        raise ValueError("Incomplete original Git source hash inventory")
    for path in SOURCES:
        exact=git_bytes(ORIGINAL_CHECKOUT,path)
        if sources[path]!=hashlib.sha256(exact).hexdigest():
            raise ValueError(f"{path}: original tested Git source SHA changed")
        if path not in (
            "src/tokenizer_engine/compiled_route_batch.py",
            "experiments/batch_codec_routes/benchmark.py",
        ) and git_bytes(BASELINE_MAIN,path)!=exact:
            raise ValueError(f"{path}: historical source implementation modified")
    if git_bytes(ORIGINAL_CHECKOUT,
                 "experiments/batch_codec_routes/benchmark.py")!=(
                 ROOT/"experiments/batch_codec_routes/benchmark.py").read_bytes():
        raise ValueError("Original frozen benchmark code changed")
    fixtures=frozen_workloads()
    if data.get("dataset_sha256")!=sha([
        (name,sorted(vocab.items()),words,max_parts)
        for name,vocab,words,max_parts in fixtures
    ]):
        raise ValueError("Original authored fixture hash changed")

    model=data.get("sentencepiece_model")
    if (type(model) is not dict or model.get("family")!="sentencepiece_bpe"
            or model.get("library_version")!="0.2.1"
            or model.get("model_sha256")!=PINS[seed]["model"]
            or model.get("realized_vocabulary")!=512
            or model.get("training_sha256")!=MODEL_TRAIN_SHA
            or model["training_sha256"]!=hashlib.sha256(
                training_text(fixtures).encode("utf-8")).hexdigest()):
        raise ValueError("Original BPE codec identity or training text changed")
    options=model.get("trainer_options")
    expected_options={
        "model_type":"bpe", "vocab_size":512,
        "character_coverage":1.0, "byte_fallback":True,
        "hard_vocab_limit":False, "num_threads":2,
        "input_sentence_size":0, "shuffle_input_sentence":False,
        "normalization_rule_name":"identity", "add_dummy_prefix":False,
        "remove_extra_whitespaces":False, "split_by_whitespace":False,
        "bos_id":-1, "eos_id":-1, "pad_id":-1, "unk_id":0,
    }
    if options!=expected_options:
        raise ValueError("Original exact-byte BPE trainer options changed")

    records=data.get("scenarios")
    grid=tuple((codec,case) for codec in ("byte","sentencepiece_bpe")
               for case in fixtures)
    if type(records) is not list or len(records)!=len(grid):
        raise ValueError("Incomplete original codec/cohort scenario grid")

    exact_total=0
    sample_total=0
    results=[]
    for i,(row,(codec,(name,vocab,words,max_parts))) in enumerate(zip(records,grid)):
        if (type(row) is not dict or row.get("codec")!=codec
                or row.get("name")!=name
                or row.get("full_route_sha256")!=ROUTE_HASHES[i]):
            raise ValueError("Original route identity/output digest changed")
        expected={
            "unique_words":len(set(words)),
            "occurrences":len(words),
            "max_parts":max_parts,
            "full_public_equalities":len(words)*len(DEPTHS),
        }
        if any(type(row.get(key)) is not int or row[key]!=value
               for key,value in expected.items()):
            raise ValueError("Original exact public route counts changed")
        counts=(
            row.get("baseline_encoder_calls"),row.get("reuse_encoder_calls"),
            row.get("baseline_decoder_calls"),row.get("reuse_decoder_calls"),
        )
        if counts!=CALLBACKS[name] or any(type(n) is not int for n in counts):
            raise ValueError("Original physical encoder/decoder callback counts changed")
        raw=row.get("raw_ns")
        if (type(raw) is not dict or set(raw)!={"baseline_ns","reuse_ns"}
                or any(type(a) is not list or len(a)!=ROUNDS
                       or any(type(v) is not int or v<=0 for v in a)
                       for a in raw.values())):
            raise ValueError("Original complete raw timing observations missing")
        medians={k:statistics.median(v) for k,v in raw.items()}
        if (type(row.get("median_ns")) is not dict
                or row["median_ns"]!=medians
                or type(row.get("cold_speedup")) is not float
                or not math.isclose(row["cold_speedup"],
                                    medians["baseline_ns"]/medians["reuse_ns"],
                                    rel_tol=1e-14)):
            raise ValueError("Original timing medians or speedups changed")
        exact_total+=expected["full_public_equalities"]
        sample_total+=sum(map(len,raw.values()))
        results.append({
            "codec":codec,"cohort":name,
            "cold_speedup":row["cold_speedup"],
        })
    digest=sha({
        f'{s["codec"]}/{s["name"]}':s["raw_ns"] for s in records
    })
    if (data.get("raw_timing_sha256")!=digest
            or digest!=PINS[seed]["raw"]):
        raise ValueError("Original unselected raw timing SHA pin changed")
    passed=all(
        row["cold_speedup"]>=1.05
        and row["reuse_encoder_calls"]<row["baseline_encoder_calls"]
        and row["reuse_decoder_calls"]<row["baseline_decoder_calls"]
        for row in records if row["name"]!="unique_control"
    )
    if (data.get("all_raw_timing_samples")!=sample_total
            or sample_total!=140 or data.get("all_full_route_equalities")!=exact_total
            or exact_total!=1632
            or data.get("passes_frozen_repeated_guard") is not passed):
        raise ValueError("Original total evidence or preregistered guard changed")
    return {
        "original_seed":seed,
        "original_checkout":ORIGINAL_CHECKOUT,
        "raw_original_timing_samples":sample_total,
        "complete_exact_route_equalities":exact_total,
        "original_model_sha256":model["model_sha256"],
        "preregistered_guard_passed":passed,
        "cohorts":results,
    }


def audit(path):
    return inspect(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    directory=Path(__file__).resolve().parent
    records=[audit(directory/f"receipt_043_seed{seed}.json")
             for seed in ("0","123")]
    print(json.dumps(records,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    sys.exit(main())
