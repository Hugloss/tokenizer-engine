"""Receipt-only independent arithmetic/commitment audit. Never re-score a cohort."""
from hashlib import sha256
import json
from pathlib import Path


def _check(condition, reason):
    if not condition:
        raise ValueError(reason)


def _read(path):
    raw=Path(path).read_bytes()
    return json.loads(raw),sha256(raw).hexdigest()


def _metrics(r, expected):
    for label in ("positive","negative"):
        n=r.get(label,0)
        _check(n==expected[label], "cohort denominator mismatch")
        exact={a:r.get(f"{a}_{label}_exact",0) for a in ("baseline","candidate")}
        split={a:r.get(f"{a}_{label}_recognized_split",0) for a in ("baseline","candidate")}
        unknown={a:r.get(f"{a}_{label}_unknown",0) for a in ("baseline","candidate")}
        for a in exact:
            _check(0<=exact[a]<=n and 0<=split[a]<=n and 0<=unknown[a]<=n,
                   "metric outside denominator")
            _check(exact[a]<=split[a] if label=="positive" else exact[a]==n-split[a],
                   "exact/recognition inconsistency")
        gain,loss=r.get(label+"_gained",0),r.get(label+"_lost",0)
        _check(0<=gain<=n-exact["baseline"] and 0<=loss<=exact["baseline"],
               "invalid paired gain/loss support")
        _check(exact["candidate"]-exact["baseline"]==gain-loss,
               "paired delta mismatch")


def _choose(reports):
    base=reports["baseline"]["compound"]
    eligible=[]
    for name,r in reports.items():
        _metrics(r["compound"],{"positive":base["positive"],"negative":base["negative"]})
        a=r["derivation_splits"]
        _check(a["candidate"]["count"]-a["baseline"]["count"]==a["introduced"]-a["removed"],
               "derivation paired delta mismatch")
        if (r["compound"]["candidate_negative_recognized_split"]<=
                base["candidate_negative_recognized_split"]+0.05*base["negative"] and
                a["candidate"]["count"]<=reports["baseline"]["derivation_splits"]["candidate"]["count"]):
            eligible.append(name)
    selected=max(eligible,key=lambda k:(reports[k]["compound"]["candidate_positive_exact"],
          -reports[k]["compound"]["candidate_negative_recognized_split"],k=="baseline",k))
    return selected,set(eligible)


def audit(directory):
    root=Path(directory)
    fr,fsha=_read(root/"compoundpiece_freeze.json")
    d,dsha=_read(root/"compoundpiece_development.json")
    ef,efsha=_read(root/"editorial_freeze.json")
    gd,gdsha=_read(root/"guarded_development.json")
    s,ssha=_read(root/"editorial_score.json")
    _check(d["freeze_sha256"]==fsha and ef["cp_freeze_sha256"]==fsha
           and ef["first_development_sha256"]==dsha and gd["freeze_sha256"]==efsha
           and s["freeze_sha256"]==efsha and s["development_sha256"]==gdsha,
           "receipt commitment mismatch")
    for result,reports in ((d,d["development_reports"]),(gd,gd["reports"])):
        chosen,eligible=_choose(reports)
        _check(chosen==result["selected"] and eligible==set(result["eligible"]),
               "development selection mismatch")
    _check(s["selected"]==gd["selected"],"scored candidate differs from selection")
    _check(gd["editorial_scored"] is False and ef["no_validation_predictions"] is True
           and s["prior_heldout_scored"] is False and s["no_training"] is True
           and s["source_rows_published"] is False and s["promotion_authorized"] is False,
           "scope or evidence claim mismatch")
    expected={"compoundpiece_surface":fr["cohorts"]["validation"],
              "compoundpiece_strict":fr["cohorts"]["strict"]}
    for name in ("emea","lexin"):
        expected[name+"_surface"]=ef["cohorts"][name]["surface_novel"]
        expected[name+"_strict"]=ef["cohorts"][name]["strict"]
    _check(set(expected)==set(s["results"]),"unexpected score arm")
    for key,count in expected.items():_metrics(s["results"][key],count)
    p=s["distinct_pair_scores"]["productive"]
    _check(p["total"]==ef["cohorts"]["distinct_pairs"]["count"]
           and 0<=p["false_merges"]<=p["resolved"]<=p["total"],"pair denominator mismatch")
    if p["total"]==0:
        _check(p["coverage"] is None and p["conditional_error"] is None
               and not s["support_gates"]["distinct_pairs"],"empty pair evidence misrepresented")
    _check(s["eligible_for_promotion_review"]==
           (all(s["support_gates"].values()) and all(s["metric_gates"].values())),
           "promotion arithmetic mismatch")
    return {"evidence_class":"aggregate-only-compound-receipt-audit-v1","pass":True,
            "receipt_sha256":{"compoundpiece_freeze":fsha,"compoundpiece_development":dsha,
                "editorial_freeze":efsha,"guarded_development":gdsha,"editorial_score":ssha},
            "development_arms_checked":len(d["development_reports"])+len(gd["reports"])-1,
            "score_arms_checked":len(expected),"selected":s["selected"],
            "promotion_authorized":False,"no_inference_performed":True,
            "review_limitation":"Arithmetic and receipt linkage, not independent linguistic reannotation."}


if __name__=="__main__":
    import sys
    print(json.dumps(audit(sys.argv[1]),sort_keys=True,indent=2))
