"""Aggregate-only audit of distinct-identity pair receipts. No inference."""
from pathlib import Path
from .verify_compound_qualification import _read,_check


def audit_identity(directory):
    root=Path(directory)
    fr,fsha=_read(root/"identity_freeze.json")
    s,ssha=_read(root/"identity_score.json")
    _,esha=_read(root/"editorial_score.json")
    _check(s["freeze_sha256"]==fsha and fr["editorial_score_sha256"]==esha,
           "identity receipt linkage mismatch")
    _check(fr["no_inference_before_freeze"] and not fr["training_performed"]
           and not s["previous_compound_validation_rescored"]
           and not s["prior_primary_heldout_rescored"] and not s["source_rows_published"]
           and not s["promotion_authorized"],"scope mismatch")
    n=fr["pairs"]["pairs"]
    edit=fr["pairs"]["strata"].get("edit_one",0)
    prefix=fr["pairs"]["strata"].get("shared_prefix",0)
    _check(edit+prefix==n,"pair strata mismatch")
    for profile in ("bounded","productive"):
        groups=s["results"][profile]
        _check(groups["all"]["total"]==n and groups["edit_one"]["total"]==edit
               and groups["shared_prefix"]["total"]==prefix,"pair strata denominator mismatch")
        for r in groups.values():
            total,resolved,errors=r["total"],r["resolved"],r["false_merges"]
            _check(0<=errors<=resolved<=total,"pair resolution denominator mismatch")
            _check(r["coverage"]==(resolved/total if total else None) and
                   r["error_rate"]==(errors/total if total else None) and
                   r["conditional_error"]==(errors/resolved if resolved else None),
                   "pair rate mismatch")
        for key in ("total","resolved","false_merges"):
            _check(groups["edit_one"][key]+groups["shared_prefix"][key]==groups["all"][key]
                   and groups["both_citation_known"][key]+groups["at_least_one_citation_unknown"][key]==groups["all"][key],
                   "pair group accounting mismatch")
    p=s["results"]["productive"]["all"]
    gates={"pair_support":n>=30,"edit_one_support":edit>=5,
           "resolved_coverage":p["coverage"] is not None and p["coverage"]>=.70,
           "zero_false_merges_with_resolved_support":p["resolved"]>0 and p["false_merges"]==0}
    _check(gates==s["gates"],"pair gate mismatch")
    return {"evidence_class":"lexin-identity-aggregate-review-v1","pass":True,
            "freeze_sha256":fsha,"score_sha256":ssha,"prior_score_sha256":esha,
            "gates":gates,"no_inference_performed":True,
            "review_limitation":"Source entry identity, not expert semantic-equivalence or complete-history review.",
            "promotion_authorized":False}


if __name__=="__main__":
    import sys,json
    print(json.dumps(audit_identity(sys.argv[1]),sort_keys=True,indent=2))
