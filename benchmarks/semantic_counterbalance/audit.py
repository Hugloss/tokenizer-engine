"""Independent SEM002 original-byte, source, full-denominator auditor.

Checks both ORIGINAL separate hash-seed records, source Git blobs, public
model inputs with no gold, and independently calculated arithmetic controls.
There is no actual language-model prediction result in either receipt.
"""
from hashlib import sha1,sha256
import json
from pathlib import Path

from benchmarks.semantic_choices import benchmark as old


ROOT=Path(__file__).resolve().parents[2]
MEASURED_SOURCE="6f8b32ff09d0e4164b28ce8d9be62078e681ed6d"
PREREGISTERED="d939a644d5eee12fe4c793fcadf504f449010f06"
FIXED_GOLD_SHA256="51ef2b9ef5f9eb12e095cc2e037889168948bf1aac292c5f3727c024f6b9d689"
RECEIPT_SHA256={"0":"0bd8de5eeafa6decffdb6ad91baa3e520ea3057d788a2ef6f2953c92e1a7bf9a","123":"96601e7baaf085dcf3abf7cd87310a5fc2162bb5e5a91fd3b6211d739af4b180"}
SOURCE_GIT_BLOBS={
    "benchmarks/semantic_choices/cases.jsonl": "d82748b4943ced5b2e1e89539e09d836afc27c3d",
    "benchmarks/semantic_choices/benchmark.py": "ebed51ffcda46fa07e4371f18f164b8b25d3dd27",
    "benchmarks/semantic_counterbalance/benchmark.py": "6c301553eb7228eb05c78cc041474619e996a49a",
    "benchmarks/semantic_counterbalance/record.py": "fd58ff303cb9057db304df596a697d86e0501267",
    "tests/test_semantic_counterbalance.py": "ecc60b4c2bb4d861c0e5722dff144532e9f1d24e",
    "benchmarks/semantic_counterbalance/PROTOCOL_SEM002.md": "fa59c3aa37ddef1185e3154fecea5bc20dfdcf4b"
}
SOURCE_SHA256={
    "original_cases": "51ef2b9ef5f9eb12e095cc2e037889168948bf1aac292c5f3727c024f6b9d689",
    "original_sem001_scorer": "d44c0dde7d9c2bff7016b1676e1349ade7253c383406fc68f80f10abdc3d5333",
    "paired_sem002_scorer": "2b8db2b2a5b871bd0a49f0bcccb46c5cb12d1386251091885a14075487035d94",
    "paired_sem002_tests": "c095d29b0b8389a2875d67ca99fe57419a435694107c1800d6839230a0c67ec0",
    "receipt_runner": "17b8d88a894769651ced1c8c4bf6f860c9a88a4134cae88ff72acfd815914456"
}
SOURCE_PATHS={
    "original_cases":"benchmarks/semantic_choices/cases.jsonl",
    "original_sem001_scorer":"benchmarks/semantic_choices/benchmark.py",
    "paired_sem002_scorer":"benchmarks/semantic_counterbalance/benchmark.py",
    "paired_sem002_tests":"tests/test_semantic_counterbalance.py",
    "receipt_runner":"benchmarks/semantic_counterbalance/record.py",
}
CONTROL_NAMES=(
    "scorer_oracle_not_a_model","always_a_both","always_b_both",
    "abstain_all_both","same_meaning_a_both",
)


def require(ok,message):
    if not ok:
        raise ValueError("SEM002 evidence: "+message)


def original_bytes(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode("utf-8")


def _git_blob(raw):
    return sha1(b"blob "+str(len(raw)).encode("ascii")+b"\x00"+raw).hexdigest()


def validate_sources():
    for path,blob in SOURCE_GIT_BLOBS.items():
        raw=(ROOT/path).read_bytes()
        require(_git_blob(raw)==blob,"original Git blob drift: "+path)
    for name,path in SOURCE_PATHS.items():
        raw=(ROOT/path).read_bytes()
        require(sha256(raw).hexdigest()==SOURCE_SHA256[name],
                "original content SHA256 drift: "+name)
    require(SOURCE_SHA256["original_cases"]==FIXED_GOLD_SHA256,
            "original public 36-case source identity")


def _case_inputs(rows,swapped):
    # Independent from the measured SEM002 model_inputs implementation.
    result=[]
    for row in rows:
        result.append({
            "id":row["id"],
            "text":row["text"],
            "focus":row["focus"],
            "occurrence":row["occurrence"],
            "candidate_a":row["candidate_b"] if swapped else row["candidate_a"],
            "candidate_b":row["candidate_a"] if swapped else row["candidate_b"],
        })
    return result


def _digest_json(data):
    return sha256(json.dumps(
        data,ensure_ascii=False,sort_keys=True,separators=(",",":"),
        allow_nan=False).encode("utf-8")).hexdigest()


def _swap(label):
    return None if label is None else ("b" if label=="a" else "a")


def _policy_value(label,case,side):
    gold=case["gold_choice"]
    if label=="scorer_oracle_not_a_model":
        return gold if side=="original" else _swap(gold)
    if label=="always_a_both":
        return "a"
    if label=="always_b_both":
        return "b"
    if label=="abstain_all_both":
        return None
    if label=="same_meaning_a_both":
        return "a" if side=="original" else "b"
    raise ValueError("unknown control")


def _expected(rows,label):
    original=[_policy_value(label,c,"original") for c in rows]
    raw_swapped=[_policy_value(label,c,"swapped") for c in rows]
    mapped=[_swap(x) for x in raw_swapped]
    clear=[i for i,c in enumerate(rows) if c["gold_choice"] is not None]
    ambiguous=[i for i,c in enumerate(rows) if c["gold_choice"] is None]
    by_type={}
    for name in sorted({c["phenomenon"] for c in rows}):
        indices=[i for i,c in enumerate(rows) if c["phenomenon"]==name]
        by_type[name]={
            "n":len(indices),
            "both_correct":sum(original[i]==mapped[i]==rows[i]["gold_choice"]
                               for i in indices),
            "semantic_consistent":sum(original[i]==mapped[i] for i in indices),
        }
    return {
        "both_correct":sum(original[i]==mapped[i]==c["gold_choice"]
                           for i,c in enumerate(rows)),
        "semantic_consistent":sum(original[i]==mapped[i]
                                   for i in range(len(rows))),
        "same_raw_position_selected":sum(
            original[i] is not None and original[i]==raw_swapped[i]
            for i in range(len(rows))),
        "answerable_both_coverage":sum(
            original[i] is not None and mapped[i] is not None for i in clear
        )/len(clear),
        "underspecified_both_abstained":sum(
            original[i] is None and mapped[i] is None for i in ambiguous),
        "original_accuracy":sum(
            original[i]==c["gold_choice"] for i,c in enumerate(rows)
        )/len(rows),
        "swapped_semantic_accuracy":sum(
            mapped[i]==c["gold_choice"] for i,c in enumerate(rows)
        )/len(rows),
        "per_phenomenon":by_type,
    }


def audit_data(value,*,seed,strict_original=True,source_check=False,
               independently_recompute=True):
    require(type(value) is dict,"receipt must be exact JSON object")
    require(seed in RECEIPT_SHA256,"original seeded receipt selector")
    if strict_original:
        require(sha256(original_bytes(value)).hexdigest()==RECEIPT_SHA256[seed],
                "complete original receipt SHA256 differs")
    expected_keys={
        "study","source_commit","preregistered","cohort","source",
        "original_inputs_sha256","swapped_inputs_sha256","seed","python",
        "cases","phenomena","gold_balance","controls",
        "external_model_predictions_tested","private_source_rows_loaded",
        "learned_model_accuracy_claim",
    }
    require(set(value)==expected_keys,"receipt field schema changed")
    require(value["study"]=="SEM002","study identity")
    require(value["source_commit"]==MEASURED_SOURCE,"original measured source")
    require(value["preregistered"]==PREREGISTERED,"preregistration identity")
    require(value["cohort"]=="original_public_sem001_nonblind",
            "source evidence type")
    require(value["source"]==SOURCE_SHA256,"all original source hashes")
    require(value["seed"]==seed,"original hashseed mismatch")
    require(value["python"]=="3.11.18","original Python runtime identity")
    require(value["cases"]==36,"original cohort size")
    require(value["phenomena"]==[
        "compound_interpretation","literal_figurative","sense_paraphrase",
    ],"original phenomenon order")
    require(value["gold_balance"]=={"a":15,"b":15,"abstain":6},
            "frozen label distribution")
    require(value["external_model_predictions_tested"] is False
            and value["private_source_rows_loaded"] is False
            and value["learned_model_accuracy_claim"] is False,
            "arithmetic controls cannot impersonate a trained model")
    require(type(value["controls"]) is dict
            and set(value["controls"])==set(CONTROL_NAMES),
            "all five original controls must be present")
    if source_check:
        validate_sources()
    if independently_recompute:
        # Original SEM001 schema and source bytes, not SEM002's own generator.
        require(sha256(old.CASES.read_bytes()).hexdigest()==FIXED_GOLD_SHA256,
                "original SEM001 public source drift")
        with old.CASES.open(encoding="utf-8") as file:
            rows=old.load_cases(file)
        require(len(rows)==36,"36 original public semantic rows required")
        require(value["original_inputs_sha256"]==_digest_json(
            _case_inputs(rows,False)),"original public prompt digest changed")
        require(value["swapped_inputs_sha256"]==_digest_json(
            _case_inputs(rows,True)),"swapped public prompt digest changed")
        require(all(set(row)=={
            "id","text","focus","occurrence","candidate_a","candidate_b"
        } for row in _case_inputs(rows,True)),"gold included in model input")
        for label in CONTROL_NAMES:
            require(value["controls"][label]==_expected(rows,label),
                    "independent original arithmetic control drift: "+label)
        require(value["controls"]["always_a_both"]["both_correct"]==0
                and value["controls"]["always_a_both"][
                    "semantic_consistent"]==0,
                "false position-bias negative result")
        require(value["controls"]["abstain_all_both"]["both_correct"]==6
                and value["controls"]["abstain_all_both"][
                    "semantic_consistent"]==36,
                "false abstain-all accuracy control")
    return {
        "original_receipt_seed":seed,
        "public_cases":36,"controls":5,
        "source_checked":source_check,
        "independently_recomputed":independently_recompute,
        "original_sha_checked":strict_original,
        "external_model_predictions_tested":False,
    }


def audit_file(path=None,*,seed,source_check=False):
    default=ROOT/f"benchmarks/semantic_counterbalance/receipt_SEM002_seed{seed}.json"
    p=Path(path) if path is not None else default
    raw=p.read_bytes()
    require(sha256(raw).hexdigest()==RECEIPT_SHA256[seed],
            "original archived receipt bytes altered")
    return audit_data(json.loads(raw),seed=seed,
                      strict_original=True,source_check=source_check,
                      independently_recompute=True)


if __name__=="__main__":
    for seed in ("0","123"):
        print(audit_file(seed=seed,source_check=True))
