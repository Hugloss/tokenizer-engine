"""Independent replay/audit of all retained synthetic context timing pairs."""

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import statistics


ROOT = Path(__file__).resolve().parents[2]
RECEIPT = Path(__file__).with_name("receipt.json")
# Independent Git blob pin catches single-pair tampering even if medians agree.
EXPECTED_RECEIPT_BLOB = "8e60f39912a7b809948a67885d19d93b1e4f8729"


def git_blob_sha(path):
    raw = Path(path).read_bytes()
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\x00" + raw).hexdigest()


def audit_data(data, *, check_source=True):
    def require(condition, message):
        if not condition:
            raise ValueError(message)

    require(data["kind"] == "synthetic_component_benchmark", "kind")
    require(len(data["source_commit"]) == 40 and len(data["source_tree"]) == 40,
            "source identities")
    require(data["tests"]["total"] == sum(data["tests"]["counts"]) == 50,
            "test counts")
    require(data["tests"]["status"] == "passed", "test status")
    report = data["measurement"]
    require(report["seed"] == 14030 and report["repetitions"] == 7, "protocol identity")
    require(len(report["cpu_affinity"]) == 2 and
            len(set(report["cpu_affinity"])) == 2, "two CPU cores")
    require(report["identical_render"] is True, "renderer parity")
    require(report["source_occurrences"] == 2048 and
            report["surface_queries"] == 1200 and
            report["templates"] == 1502 and
            report["render_mentions"] == 32 and
            report["renders_per_pair"] == 4, "workload mismatch")
    for name in ("mentions", "construction", "template_reuse", "cold_compiled"):
        arm = report[name]
        for side in ("first", "second"):
            raw = arm[side + "_ns"]
            require(len(raw) == 7 and all(type(v) is int and v > 0 for v in raw),
                    name + " invalid timing pairs")
            require(statistics.median(raw) == arm[side + "_median_ns"],
                    name + " median mismatch")
        require(math.isclose(
            arm["steady_ratio_first_over_second"],
            arm["first_median_ns"] / arm["second_median_ns"],
            rel_tol=1e-12), name + " ratio mismatch")
    if check_source:
        require(git_blob_sha(ROOT / "experiments/context_reuse/benchmark.py") ==
                data["benchmark_file_blob_sha"], "benchmark source identity")
        require(git_blob_sha(ROOT / "tests/test_context_reuse.py") ==
                data["test_file_blob_sha"], "test source identity")
    return True


def audit_receipt(path=RECEIPT):
    if git_blob_sha(path) != EXPECTED_RECEIPT_BLOB:
        raise ValueError("receipt identity does not match frozen original")
    return audit_data(json.loads(Path(path).read_text(encoding="utf-8")))


if __name__ == "__main__":
    assert audit_receipt()
    print("AUDIT_OK=4 timing cohorts x 7 paired values, 50 tests, exact Git blobs")
