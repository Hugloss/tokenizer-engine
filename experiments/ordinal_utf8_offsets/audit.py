"""Independent EXP040 original-receipt auditor; never rerun timing as evidence.

No imports from benchmark.py or candidate.py. Source/job IDs and original
raw-timing SHA256s are pinned to the completed exact-checkout run.
"""
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
RUN = 49383282946
CHECKOUT = "7dbff793d0bb5626e85bf72e6ec9c65e7c9b14d1"
PYTHON = "3.11.18"
FIXTURE = "19c2c24d9d22234eb2ae568ebef073c308165100cc38335f16049c62572c730e"
JOBS = {"0": 151987428764, "123": 151987429279}
RAW_PINS = {
    "0": "c0aef23964fbf5b24fa452b8c8ce38b9ee8b91665196ef28c0f52fbc7ef6b204",
    "123": "2a63cc9a69a03c7d3cb37f218ebb18c5fbc88d8ad6f4185d6d86558f263a9b80",
}
SOURCES = {
    "experiments/ordinal_utf8_offsets/benchmark.py": "dd41603cb54614afd68449c048caa4a0020982e764d61c319513b196f1e1d99e",
    "experiments/ordinal_utf8_offsets/candidate.py": "0f4146b3f630bc65caac37a4c9210a3d9997e246c147cab69ec2cdb497fb32c8",
    "experiments/utf8_offset_reuse/benchmark.py": "f4a527e3851bca333e00e15ddcc7f8f115c00a13d950a45a3ce9e34671581445",
    "src/tokenizer_engine/sense_fusion.py": "4da0b2ff12d8f2817969677e86db505f5a13f06eec5b7204c2bcf8c49ea40163",
    "src/tokenizer_engine/sense_router.py": "5ba895b989b84e34bdb9986097fddbe9f6c5daba8806068b23adf5202943c94b",
}
CASES = {
    "ascii": (27040,
        "c584aa4a6121d7f1a150a9407ceb00c0ab6fdb6f7d482686971a9568e7163904",
        "f8cd730aeeab52895e60e190804436fa443ab60a3ff9fe2d9a2adb0130884243"),
    "mixed": (21390,
        "3e520031b909e0444a1e2cdf2ad6d95141990d3c197435c2732a4d6adb99985c",
        "763cd5a5a024673d6f9e7c3d42d96c10d2cda5588611ff028712dba45e042bd0"),
    "multibyte": (13860,
        "c6850ce857ca69f04a2e1d0856b86a1c3557bdbea505035d11d7d6f3318b0eb7",
        "dfd5cfe63a019489843f2eb72da5e9fafeaa76d8d913100c2fde8dccadee83d3"),
    "swedish": (22990,
        "cccefa1ccbafe45eb1d45dc6b7cfa10960ea75c7eb4b292c70ab89b101b0b546",
        "4d743b98045192db9b773a2ea646010f1fb9a5675dfd1c1fbd6a536e15c165c8"),
}
ARMS = ("original", "ordinal")


def digest(value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def audit_one(receipt, seed):
    if (type(receipt) is not dict or receipt.get("study") != "EXP040"
            or receipt.get("protocol") != 1
            or receipt.get("checkout") != CHECKOUT
            or receipt.get("python") != PYTHON
            or receipt.get("hashseed") != seed
            or receipt.get("sources_sha256") != SOURCES
            or receipt.get("fixture_sha256") != FIXTURE):
        raise ValueError("original protocol, exact source or run identity differs")
    cores = receipt.get("cpus")
    if (type(cores) is not list or len(cores) != 2 or
            any(type(n) is not int or n < 0 for n in cores) or
            len(set(cores)) != 2):
        raise ValueError("two distinct CPU cores not recorded")
    actual_cases = receipt.get("cases")
    if type(actual_cases) is not dict or set(actual_cases) != set(CASES):
        raise ValueError("original source cohort missing")
    for name, pins in CASES.items():
        row = actual_cases[name]
        if (type(row) is not dict or
                (row.get("codepoints"), row.get("text_sha256"),
                 row.get("document_digest")) != pins):
            raise ValueError("original document source/parity pin changed")
    runs = receipt.get("runs")
    if type(runs) is not dict or set(runs) != set(CASES):
        raise ValueError("missing measured source workload")
    complete_original_ns = {}
    ratios = {}
    for name, row in runs.items():
        if type(row) is not dict or set(row) != {
            "raw_ns", "median_ns", "original_over_ordinal"
        }:
            raise ValueError("run schema differs")
        raw = row["raw_ns"]
        if type(raw) is not dict or set(raw) != set(ARMS):
            raise ValueError("a benchmark arm was removed")
        for arm in ARMS:
            samples = raw[arm]
            if (type(samples) is not list or len(samples) != 9 or
                    any(type(v) is not int or v <= 0 for v in samples)):
                raise ValueError("original timing observations omitted or malformed")
        medians = {arm: statistics.median(raw[arm]) for arm in ARMS}
        if medians != row["median_ns"]:
            raise ValueError("median does not match all nine original timings")
        ratio = medians["original"] / medians["ordinal"]
        if row["original_over_ordinal"] != ratio:
            raise ValueError("reported performance ratio differs")
        complete_original_ns[name] = raw
        ratios[name] = ratio
    if (digest(complete_original_ns) != receipt.get("raw_timing_sha256")
            or receipt["raw_timing_sha256"] != RAW_PINS[seed]):
        raise ValueError("original timing samples differ from completed run")
    return ratios


def audit_bundle(bundle):
    if (type(bundle) is not dict or bundle.get("study") != "EXP040"
            or bundle.get("kind") != "first-source-identical-two-seed-checkout"
            or bundle.get("run_id") != RUN or bundle.get("checkout") != CHECKOUT):
        raise ValueError("wrong original run identity")
    rows = bundle.get("receipts")
    if type(rows) is not list or len(rows) != 2:
        raise ValueError("original independent jobs missing")
    result = {}
    for row in rows:
        if type(row) is not dict or type(row.get("receipt")) is not dict:
            raise ValueError("malformed original receipt")
        seed = row["receipt"].get("hashseed")
        if seed not in JOBS or seed in result or row.get("job_id") != JOBS[seed]:
            raise ValueError("original seed/job pair differs")
        result[seed] = audit_one(row["receipt"], seed)
    if set(result) != set(JOBS):
        raise ValueError("both independent original seeds required")
    if any(v <= 1.05 for cohort in result.values() for v in cohort.values()):
        raise ValueError("the frozen eight-cell promotion gate did not pass")
    return result


def audit_original():
    return audit_bundle(json.loads((HERE / "RECEIPTS_040.json").read_text(
        encoding="utf-8")))


if __name__ == "__main__":
    print(json.dumps(audit_original(), indent=2, sort_keys=True))
