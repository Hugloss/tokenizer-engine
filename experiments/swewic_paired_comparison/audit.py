"""Independent WSD007 source-bound arithmetic and original numerical receipt auditor.

No new model fitting, publisher text or case-level gold/prediction exports.
Original WSD006 source-blob-pinned auditors must accept both unchanged receipts.
"""
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re

from experiments.swewic_paired_comparison.evaluate import (
    read_verified_original, FIRST_RECEIPT_SHA256, MODEL_SHA, ZIP_SHA256,
    CLEAN_IDS_SHA256, ROUTER_IDS_SHA256, SECOND_RECEIPT_GIT_BLOB,
)

RECEIPT = Path(__file__).with_name("receipt_WSD007.json")
EXPECTED_SHA256 = "e2713ea3286fa0ae5e0ee6780eb04d2a09869f38aa8fe3574ffad6ddae34feaa"


def require(value, reason):
    if not value:
        raise ValueError("WSD007 audit: "+reason)


def read_original(path=RECEIPT):
    raw=Path(path).read_bytes()
    require(len(raw)<100_000, "receipt resource limit")
    require(hashlib.sha256(raw).hexdigest()==EXPECTED_SHA256,
            "original source-free receipt SHA256 mismatch")
    return json.loads(raw)


def exact_binomial_tail(first_only: int, second_only: int) -> Fraction:
    """Independent exact rational, never infer from rounded p-value."""
    n=first_only+second_only
    require(0<=n<=2048, "paired discordance count too large")
    twice=2*sum(math.comb(n,i)
                for i in range(min(first_only,second_only)+1))
    return Fraction(min(twice,1<<n),1<<n)


def check_record(rec, *, verify_sources=True):
    require(type(rec) is dict and rec.get("study")=="WSD007" and
            rec.get("scope")=="post_hoc_exploratory_two_already_frozen_wsd006_models",
            "study identity/policy")
    require(rec["zip_sha256"]==ZIP_SHA256 and
            rec["clean_case_ids_sha256"]==CLEAN_IDS_SHA256 and
            rec["router_clean_case_ids_sha256"]==ROUTER_IDS_SHA256,
            "original publisher and clean cohort identities")
    require(rec["baseline_first_sha256"]==FIRST_RECEIPT_SHA256 and
            rec["baseline_first_frozen_model_sha256"]==MODEL_SHA and
            rec["baseline_second_git_blob"]==SECOND_RECEIPT_GIT_BLOB,
            "original WSD006 source/fit/receipt identities")
    require("CC BY-SA 4.0" in rec["original_data_rights"] and
            rec["publisher_original_sentences_or_weights_committed"] is False,
            "publisher rights and data boundary")
    require(rec["python"].startswith("3.13.") and
            rec["cpu_affinity"]==[0,1] and rec["hash_seed"]=="0",
            "original two-core and hash environment")
    require(rec["new_model_fits_for_selection"]==0 and
            rec["refit_purely_to_reproduce_first_frozen_train_only_model"] is True and
            rec["new_test_threshold_tuning"] is False and
            rec["cross_study_superiority_promoted"] is False,
            "post hoc limitations or test-set model selection")
    require(all(re.fullmatch(r"[a-f0-9]{64}",rec[key])
                for key in ("gold_sha256","first_binary_decision_sha256",
                            "second_binary_decision_sha256")),
            "source-derived public numerical fingerprint format")
    names=("all_original_clean_cases","joint_selected","first_only_selected",
           "second_only_selected","both_abstained","both_correct","both_wrong",
           "first_only_correct","second_only_correct","first_correct_total",
           "second_correct_total","net_second_minus_first")
    require(all(type(rec[k]) is int for k in names), "original count must be plain integer")
    require(rec["all_original_clean_cases"]==999 and rec["joint_selected"]==999,
            "missing or diluted clean comparison denominator")
    require(rec["first_only_selected"]==rec["second_only_selected"]==
            rec["both_abstained"]==0,
            "silently selected/abstained WSD006 model changed")
    both=rec["both_correct"]
    both_wrong=rec["both_wrong"]
    first=rec["first_only_correct"]
    second=rec["second_only_correct"]
    require(min(both,both_wrong,first,second)>=0 and
            both+both_wrong+first+second==999,
            "joint per-case outcome conservation")
    require(both+first==rec["first_correct_total"]==538 and
            both+second==rec["second_correct_total"]==542 and
            rec["net_second_minus_first"]==second-first==4,
            "original independently frozen WSD006 correctness")
    require((both,both_wrong,first,second)==(359,278,179,183),
            "changed original exploratory paired results")
    p=exact_binomial_tail(first,second)
    require(rec["exact_two_sided_p_numerator"]==str(p.numerator) and
            rec["exact_two_sided_p_denominator"]==str(p.denominator) and
            math.isclose(rec["exact_two_sided_p_float"],float(p),
                         rel_tol=0,abs_tol=1e-14),
            "independent exact rational paired test arithmetic")
    if verify_sources:
        first_rec, second_rec=read_verified_original()
        require(first_rec["scores"]["exact_pair_clean_test_999"]["B2_train_logistic"]["correct"]==538,
                "original first model absent")
        require(second_rec["original"]["test_views"]["clean_test"]["window_cosine"]["correct"]==542,
                "original second model absent")
    return {
        "study":"WSD007",
        "status":"verified_exploratory_same_case_no_model_promotion",
        "total":999,"both_correct":both,"both_wrong":both_wrong,
        "first_only_correct":first,"second_only_correct":second,
        "exact_two_sided_p":float(p),
        "original_receipt_sha256":EXPECTED_SHA256,
    }


if __name__=="__main__":
    print(json.dumps(check_record(read_original()),sort_keys=True))
