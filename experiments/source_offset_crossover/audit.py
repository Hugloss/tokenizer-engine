"""Independent EXP047 original receipt and crossover-gate auditor.

Does not import the benchmark or candidate implementation. All exact-source
and raw-timing pins come from original successful Python 3.11.18 GH jobs.
"""
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
RUN = 49386109693
CHECKOUT = "5dff2538631065914327836785c78a946e50de60"
PYTHON = "3.11.18"
FIXTURE = "f6334734aae029aecf187079875da242215144fe73d19014f5dd3739a4872610"
JOBS = {"0": 151997485293, "123": 151997486032}
RAW = {
    "0": "fca5a97419ad53cdd055cbbdf132736ead2e0a55ecf34838abec7b15ad9e8362",
    "123": "1f098db0dc96ad1aeb7cb1da2e6715bb1e210bdb7775f21bb64b3632d696356f",
}
SOURCES = {
    "experiments/ordinal_utf8_offsets/candidate.py": "0f4146b3f630bc65caac37a4c9210a3d9997e246c147cab69ec2cdb497fb32c8",
    "experiments/source_offset_crossover/benchmark.py": "79d443bf55b2a760fb86b864ab59e719a856edd84016fb6cb766098637ff8156",
    "src/tokenizer_engine/sense_fusion.py": "4da0b2ff12d8f2817969677e86db505f5a13f06eec5b7204c2bcf8c49ea40163",
    "src/tokenizer_engine/sense_router.py": "5ba895b989b84e34bdb9986097fddbe9f6c5daba8806068b23adf5202943c94b",
}
# (class, codepoints, repetitions, words, original text SHA256, complete document SHA256)
CASES = {
    "empty": ("short", 0, 4000, 0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "ee912c387a6b0917c620abaa2838cda3e9b7b66a6b5282498861577bf8ea3baa"),
    "single_ascii": ("short", 1, 4000, 1,
        "ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb",
        "5d02980de19a2078308ade7027444c3b920b59d1bbe8b25c67fa137da36dca26"),
    "short_swedish": ("short", 27, 800, 5,
        "cbed0314b188c2f8c413de974854b547f936ccf009207a57adb6e121a41e7b2d",
        "92e5301255bcf740970590fd55d2fa750d74d7c0fbe8501b531f6aed5ca1b08c"),
    "short_multibyte": ("short", 17, 800, 3,
        "1debacd7b7bfbdee70907b8b897576605ddd364a0336e62af537cde87ae390a7",
        "aa1d498388963dcfdf470c0f98be12986fb8221b545e9be36af44afac717806e"),
    "medium_ascii": ("medium", 376, 150, 72,
        "de4025c16e45ca28b0afe7d84e6656bb442d43c75612c9a32587ebcc8bcff978",
        "d8edfeaa6863cd52a815a1fc74cdef804a13e1d3252330c45fd1e3d8489002e1"),
    "medium_mixed": ("medium", 690, 150, 135,
        "250b38d452aaf2aec7e5ebeb28fef0eeb97434a05418eeb54ce73544767096e1",
        "bbdef25e2cb2f2c7038c0a255955ffc6508366657e2e3af7db5e59d95fbeda9c"),
    "long_ascii": ("long", 14960, 10, 2860,
        "b23cc038b7ece8528ac2c25b2eb12ed4cd12ffa206ad68e06523f7c6bd153392",
        "047ab3a7f840e15bc1df4d32665a31e3d79e21fa0f2a7e21f97f8a463378a1cc"),
    "long_mixed": ("long", 11700, 10, 1980,
        "9abbeeede95c48d0969f59e10e72f00ef66346514b641ead40765c16e33ad8bb",
        "29f028d671b468ba2742bdfc86006e97d6f63208cfa31ebdf32e351957ef27f1"),
}
ARMS = ("original", "ordinal")


def digest(value):
    binary = json.dumps(value, ensure_ascii=False, sort_keys=True,
                        separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(binary).hexdigest()


def audit_one(receipt, seed):
    if (type(receipt) is not dict or receipt.get("study") != "EXP047"
            or receipt.get("protocol") != 1
            or receipt.get("checkout") != CHECKOUT
            or receipt.get("hashseed") != seed
            or receipt.get("python") != PYTHON
            or receipt.get("fixture_sha256") != FIXTURE
            or receipt.get("sources_sha256") != SOURCES):
        raise ValueError("frozen study, checkout or source identity differs")
    cores = receipt.get("cpus")
    if (type(cores) is not list or len(cores) != 2 or
            any(type(n) is not int or n < 0 for n in cores) or
            len(set(cores)) != 2):
        raise ValueError("expected precisely two distinct pinned CPU cores")
    cases = receipt.get("cases")
    if type(cases) is not dict or set(cases) != set(CASES):
        raise ValueError("required eight original source cohorts missing")
    for name, pins in CASES.items():
        row = cases[name]
        if (type(row) is not dict or set(row) != {
            "class", "codepoints", "repetitions", "words",
            "text_sha256", "document_sha256"
        }):
            raise ValueError("frozen source case shape changed")
        got = (row["class"], row["codepoints"], row["repetitions"],
               row["words"], row["text_sha256"], row["document_sha256"])
        if got != pins:
            raise ValueError("frozen source SHA or length/class altered")
    runs = receipt.get("runs")
    if type(runs) is not dict or set(runs) != set(CASES):
        raise ValueError("missing original benchmark cohort")
    raw_for_hash = {}
    ratios = {}
    for name, row in runs.items():
        if type(row) is not dict or set(row) != {
            "raw_ns", "median_ns", "original_over_ordinal"
        }:
            raise ValueError("original paired observation structure changed")
        raw = row["raw_ns"]
        if type(raw) is not dict or set(raw) != set(ARMS):
            raise ValueError("original timing arm is missing")
        for arm in ARMS:
            samples = raw[arm]
            if (type(samples) is not list or len(samples) != 9 or
                    any(type(n) is not int or n <= 0 for n in samples)):
                raise ValueError("incomplete or forged original timing samples")
        medians = {arm: statistics.median(raw[arm]) for arm in ARMS}
        if medians != row["median_ns"]:
            raise ValueError("reported median differs from original raw samples")
        ratio = medians["original"] / medians["ordinal"]
        if type(row["original_over_ordinal"]) is not float or ratio != row["original_over_ordinal"]:
            raise ValueError("reported ratio differs from original raw samples")
        raw_for_hash[name] = raw
        ratios[name] = ratio
    if (digest(raw_for_hash) != receipt.get("raw_timing_sha256")
            or receipt["raw_timing_sha256"] != RAW[seed]):
        raise ValueError("raw observations differ from original job pin")
    return ratios


def audit_bundle(bundle):
    if (type(bundle) is not dict or bundle.get("study") != "EXP047"
            or bundle.get("kind") != "first-exact-source-successful-two-seed-checkout"
            or bundle.get("run_id") != RUN or bundle.get("checkout") != CHECKOUT
            or type(bundle.get("test_preflight_history")) is not str):
        raise ValueError("original job bundle provenance changed")
    rows = bundle.get("receipts")
    if type(rows) is not list or len(rows) != 2:
        raise ValueError("require exactly two independently seeded original receipts")
    results = {}
    for item in rows:
        if type(item) is not dict or type(item.get("receipt")) is not dict:
            raise ValueError("invalid original receipt")
        seed = item["receipt"].get("hashseed")
        if seed not in JOBS or seed in results or item.get("job_id") != JOBS[seed]:
            raise ValueError("original hash-seed job substitution")
        results[seed] = audit_one(item["receipt"], seed)
    if set(results) != set(JOBS):
        raise ValueError("incomplete original hash seed pair")
    for seed, ratios in results.items():
        for name, ratio in ratios.items():
            cls = CASES[name][0]
            accepted = (ratio > 1.05 if cls == "long" else
                        ratio >= 1.00 if cls == "medium" else
                        ratio >= 0.97)
            if not accepted:
                raise ValueError(f"{seed}/{name}: frozen crossover guard FAILED")
    return results


def audit_original():
    return audit_bundle(json.loads((HERE / "receipt_047.json").read_text(
        encoding="utf-8")))


if __name__ == "__main__":
    print(json.dumps(audit_original(), indent=2, sort_keys=True))
