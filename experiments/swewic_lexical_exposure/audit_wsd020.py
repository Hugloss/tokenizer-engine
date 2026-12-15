"""WSD020 administrative identity audit of original WSD019 source record.

No new model, original source download, source case, or refit.
"""
from hashlib import sha256
import json
from pathlib import Path

from audit import audit_file as original_audit_file


ROOT=Path(__file__).resolve().parents[2]
ORIGINAL_PATH=ROOT/"experiments/swewic_lexical_exposure/receipt_WSD019.json"
ORIGINAL_SHA256="f994f5d8be7f5772305ed4ea8288ada9dfb6c90b341cc29fa28a7521ee1d40e7"
WRAPPER=ROOT/"experiments/swewic_lexical_exposure/receipt_WSD020.json"
EXPECTED=json.loads(r'''{
    "canonical_study": "WSD020",
    "original_measurement_study_label": "WSD019",
    "administrative_identity_only": true,
    "original_protocol_preregistration_commit": "f41cbe47e724040cf3f4d71a9cbe8dfcd8b0c4d6",
    "original_measured_source_commit": "4751ef7ac2458779da0144ba7bf0d3f11fb3bfee",
    "original_source_run_id": 49478864550,
    "original_source_receipt": "experiments/swewic_lexical_exposure/receipt_WSD019.json",
    "original_receipt_sha256": "f994f5d8be7f5772305ed4ea8288ada9dfb6c90b341cc29fa28a7521ee1d40e7",
    "original_source_originals_unmodified": true,
    "raw_swedish_publisher_text_committed": false,
    "original_model_weights_committed": false,
    "new_model_qualified": false,
    "separate_other_study": "WSD019 source-gap safety, merged PR #104",
    "new_experiment_performed_for_renumbering": false
}''')


def verify_wrapper(record):
    if type(record) is not dict or record!=EXPECTED:
        raise ValueError("WSD020 administrative identity fields changed")
    if sha256(ORIGINAL_PATH.read_bytes()).hexdigest()!=ORIGINAL_SHA256:
        raise ValueError("original WSD019-measured source receipt bytes altered")
    original=original_audit_file(verify_git_sources=True)
    if original["flags_audited"]!=1500 or original["clean_test_cases"]!=999:
        raise ValueError("source-contingent original 500+1000 cases do not replay")
    if original["per_word_memberships_independently_rederived"] is not False:
        raise ValueError("the redacted audit cannot claim publisher word rederivation")
    return {
        "canonical_study":"WSD020",
        "historical_measurement_label":"WSD019",
        "original_study_receipt_integrity":True,
        "original_publisher_source_reacquired":False,
        "independently_recounted_original_flags":1500,
        "model_promoted":False,
        "historical_source_gap_WSD019_untouched":True,
    }


def audit_wrapper_file(path=None):
    target=Path(path) if path is not None else WRAPPER
    return verify_wrapper(json.loads(target.read_text(encoding="utf-8")))


if __name__=="__main__":
    print(audit_wrapper_file())
