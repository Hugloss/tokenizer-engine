"""EXP050 independent original-source connected-root split receipt auditor.

Never confuses toy split retention with verified Swedish morphology. Replays
the two original cohorts and both EXP008/EXP050 algorithms independently
from original fixture sources, checking exact Git blob provenance.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

from experiments.real_swedish.preflight import certify
from experiments.root_component_split.component_split import (
    MAX_COMPONENT_SHARE, SALT, certify_connected_components,
)
from experiments.root_component_split.fixture import authored_fixture


ROOT = Path(__file__).resolve().parents[2]
MEASURED_SOURCE = "421c4615d2abd247b787fdf7b71cc7b37e09baba"
ORIGINAL_SHA256 = "19a52f425294db7523dc63d2833f59a214e7114e8e72d72776e23b9f7e9ad76c"
FROZEN_ARMS = ("isolated_pairs", "giant_chain")
FROZEN_THRESHOLDS = {"min_compounds":25, "min_controls":10}
ORIGINAL_BLOBS = {
    "experiments/root_component_split/component_split.py": "6b577a0dffed3c80ddc7b310623dc31f25844660",
    "experiments/root_component_split/fixture.py": "8ae51d28045c83446769975e59a67b2390005830",
    "experiments/root_component_split/compare.py": "f3f0ae15f9fc587a0fba169efc18719887ae86fc",
    "tests/test_root_component_split.py": "55678cedff57949c1a6dcce26775534efe51b3b2",
    "experiments/real_swedish/preflight.py": "2ea5924d665572ce461ebed1cb514025ce899851"
}
EXPECTED_SCRIPT_HASHES = {
    "component": "1acefc0de456aff7b3a30992e729d7c02feda8eea32b0aab4052d52d93b35088",
    "fixture": "a28810c99c4ba9a211cba93dc67de332f175c89d555cc49c541f4de1687ea660",
    "preflight": "1813bad0703871693e2d0a08f659612c08a29c12f4f8beaa8a88b2b7687ef1ba"
}


def require(ok, message):
    if not ok:
        raise ValueError("EXP050 evidence: " + message)


def git_blob(data):
    return hashlib.sha1(
        b"blob " + str(len(data)).encode("ascii") + b"\x00" + data,
    ).hexdigest()


def validate_original_checkout():
    for path, digest in ORIGINAL_BLOBS.items():
        require(git_blob((ROOT / path).read_bytes()) == digest,
                "original Git source blob changed: " + path)
    checks = {
        "component": "experiments/root_component_split/component_split.py",
        "fixture": "experiments/root_component_split/fixture.py",
        "preflight": "experiments/real_swedish/preflight.py",
    }
    for kind, path in checks.items():
        require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
                == EXPECTED_SCRIPT_HASHES[kind],
                "original source SHA256 changed: " + kind)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8"),
    ).hexdigest()


def _summary(audit):
    return {
        "source_rows": audit.source_rows,
        "unique_surfaces": audit.unique_surfaces,
        "unique_families": audit.unique_families,
        "retained_surfaces": sum(len(rows) for rows in audit.cohorts.values()),
        "excluded_source_rows": len(audit.exclusions),
        "exclusion_reasons": dict(sorted(Counter(
            why for _, why in audit.exclusions).items())),
        "cohort_counts": {k: len(v) for k,v in audit.cohorts.items()},
        "cohort_formation_counts": audit.cohort_formation_counts,
        "eligible_test_compounds": audit.eligible_test_compounds,
        "eligible_test_controls": audit.eligible_test_controls,
        "strict_root_qualified": audit.strict_root_qualified,
        "input_manifest_sha256": audit.input_manifest_sha256,
    }


def _proof_no_leakage(audit):
    names=("train","validation","test")
    root_sets={k:{r for w in audit.cohorts[k] for r in w.canonical_roots}
               for k in names}
    surface_sets={k:{w.surface for w in audit.cohorts[k]} for k in names}
    for i,a in enumerate(names):
        for b in names[i+1:]:
            require(not (root_sets[a] & root_sets[b]),"root leakage")
            require(not (surface_sets[a] & surface_sets[b]),"surface leakage")


def independent_original_audit(value, *, strict_sha=True,
                               source_check=False, recompute=True):
    require(type(value) is dict,"receipt must be an object")
    if strict_sha:
        canonical=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode("utf-8")
        require(hashlib.sha256(canonical).hexdigest()==ORIGINAL_SHA256,
                "complete original receipt SHA256 mismatch")
    require(value.get("study")=="EXP050","study identity")
    require(value.get("source_commit")==MEASURED_SOURCE,
            "original measured source checkout")
    require(value.get("design")=="first_party_synthetic_split_feasibility_only",
            "source evidence type")
    require(value.get("method")=="fixed_hash_connected_components",
            "partition algorithm identity")
    require(value.get("salt")==SALT,"frozen root hash salt")
    require(value.get("giant_component_limit")==MAX_COMPONENT_SHARE,
            "giant-component admission limit")
    require(value.get("thresholds")==FROZEN_THRESHOLDS,
            "preregistered test support thresholds")
    require(value.get("python")=="3.11.18",
            "original Python version")
    require(value.get("component_source_sha256")==EXPECTED_SCRIPT_HASHES["component"]
            and value.get("fixture_source_sha256")==EXPECTED_SCRIPT_HASHES["fixture"]
            and value.get("historical_exp008_source_sha256")
                ==EXPECTED_SCRIPT_HASHES["preflight"],
            "original frozen algorithm source identity")
    require(type(value.get("arms")) is list and len(value["arms"])==2,
            "two original fixed cohorts required")
    if source_check:
        validate_original_checkout()
    for expected_name,arm in zip(FROZEN_ARMS,value["arms"],strict=True):
        require(type(arm) is dict and arm.get("name")==expected_name,
                "arm identity/order changed")
        require(arm.get("source_root_disjoint") is True
                and arm.get("source_surface_disjoint") is True,
                "claimed root/surface proof absent")
        require(arm.get("no_real_source_bytes") is True,
                "source data identity improperly promoted")
        if recompute:
            words=authored_fixture(expected_name)
            old=certify(words,**FROZEN_THRESHOLDS)
            plan=certify_connected_components(words,**FROZEN_THRESHOLDS)
            fresh_original=_summary(old)
            fresh_connected=_summary(plan.audit)
            require(arm.get("original")==fresh_original,
                    "historical EXP008 original output mismatch")
            require(arm.get("connected")==fresh_connected,
                    "component cohort output mismatch")
            require(old.input_manifest_sha256==plan.audit.input_manifest_sha256,
                    "same source manifest required for both compared methods")
            require(arm.get("connected_component_count")==plan.component_count,
                    "connected component count changed")
            require(arm.get("connected_eligible_surfaces")==plan.eligible_surfaces,
                    "original eligible word count changed")
            require(arm.get("largest_component_words")
                    ==plan.largest_component_words,
                    "largest component words changed")
            require(arm.get("largest_component_fraction")
                    ==plan.largest_component_fraction,
                    "largest component population fraction changed")
            require(arm.get("giant_component_warning")
                    is plan.giant_component_warning,
                    "giant component safety gate changed")
            require(arm.get("cohort_root_counts")
                    ==dict(plan.cohort_root_counts),
                    "root-family cohort counts changed")
            originals=sorted((id,cohort)
                             for cohort,rows in old.cohorts.items()
                             for word in rows for id in word.duplicate_ids)
            components=tuple(
                (x.representative,x.canonical_roots,x.original_source_ids,x.cohort)
                for x in plan.components)
            assignments=sorted((id,cohort)
                               for cohort,rows in plan.audit.cohorts.items()
                               for word in rows for id in word.duplicate_ids)
            require(arm.get("original_assignments_sha256")==digest(originals),
                    "legacy split assignment digest changed")
            require(arm.get("component_assignments_sha256")==digest(components),
                    "original component groups or cohort assignments changed")
            require(arm.get("connected_assignments_sha256")==digest(assignments),
                    "source word-to-cohort mapping changed")
            require(len(assignments)==360 and len(set(assignments))==360,
                    "retained source ID coverage incomplete")
            _proof_no_leakage(plan.audit)
            _proof_no_leakage(old)
            if expected_name=="isolated_pairs":
                require(len(plan.components)==360 and plan.retained_surfaces==360,
                        "isolated-pair full retained count lost")
                require(old.source_rows==360 and len(old.exclusions)==116,
                        "historical original cross-bucket rejection count changed")
                require(plan.audit.strict_root_qualified
                        and not old.strict_root_qualified,
                        "isolated-pair positive/negative admission changed")
                require(plan.audit.eligible_test_compounds==42
                        and old.eligible_test_compounds==7,
                        "frozen held-out compound supports changed")
            else:
                require(plan.largest_component_words==240
                        and plan.largest_component_fraction>MAX_COMPONENT_SHARE,
                        "giant connected component no longer detected")
                require(plan.giant_component_warning
                        and not plan.audit.strict_root_qualified,
                        "unqualified giant must stay rejected")
                require(plan.audit.eligible_test_compounds==0,
                        "giant incorrectly appears to have held-out compounds")
    return {"arms":2,"original_source_verified":source_check,
            "independently_recomputed":recompute,
            "strict_original_sha":strict_sha,
            "isolated_retention":"244/360 -> 360/360",
            "giant_result":"rejected_no_test_compounds",
            "real_swedish_gold_tested":False}


def audit_file(path=None, *, source_check=False, recompute=True):
    file=Path(path) if path is not None else (
        ROOT / "experiments/root_component_split/receipt_050.json"
    )
    source=file.read_bytes()
    require(hashlib.sha256(source).hexdigest()==ORIGINAL_SHA256,
            "archived receipt bytes changed")
    return independent_original_audit(
        json.loads(source),strict_sha=True,source_check=source_check,
        recompute=recompute,
    )


if __name__=="__main__":
    print(audit_file(source_check=True,recompute=True))
