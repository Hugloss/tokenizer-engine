"""EXP050: independently preserve an incidental complete unchanged-source run.

The second workflow was triggered by committing the primary original
receipt, before changing CI to archive-only verification. It is not a
second preregistered comparison or a new Swedish gold dataset.
"""
import hashlib
import json
from pathlib import Path
from audit import audit_file, require


ROOT=Path(__file__).resolve().parents[2]
REPLAY_COMMIT="16c9f5a591db189c766be9b80c647db2f715c928"
REPLAY_SHA256="df3889e9dbf8c9569fcb64d3850630a1f38335c9f88a7531a44008ddecac4aae"


def audit_replay(value,*,strict_sha=True,source_check=False):
    require(type(value) is dict,"incidental receipt must be object")
    if strict_sha:
        canonical=(json.dumps(value,indent=2,sort_keys=True)+"\n").encode("utf-8")
        require(hashlib.sha256(canonical).hexdigest()==REPLAY_SHA256,
                "complete incidental receipt hash altered")
    require(value.get("source_commit")==REPLAY_COMMIT,
            "original incidental measured commit altered")
    primary_path=ROOT/"experiments/root_component_split/receipt_050.json"
    baseline=json.loads(primary_path.read_text(encoding="utf-8"))
    # This recomputes EXP008 and EXP050 independently from the frozen source.
    audit_file(source_check=source_check,recompute=True)
    require(set(value)==set(baseline),"incidental source schema changed")
    for key in baseline:
        if key=="source_commit":
            continue
        require(value[key]==baseline[key],
                "original deterministic full cohort evidence drift: "+key)
    return {
        "incidental_full_arms":2,
        "original_checkout_verified":source_check,
        "original_outcomes_same":True,
        "separate_raw_receipt_preserved":True,
        "preregistered_second_trial":False,
    }


def audit_replay_file(path=None,*,source_check=False):
    source=Path(path) if path is not None else (
        ROOT/"experiments/root_component_split/replay_050_01.json")
    raw=source.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==REPLAY_SHA256,
            "incidental receipt bytes altered")
    return audit_replay(json.loads(raw),strict_sha=True,
                        source_check=source_check)


if __name__=="__main__":
    print(audit_replay_file(source_check=True))
