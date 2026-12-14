"""Independent EXP050 original authored-context prediction and source auditor.

This independently reconstructs all full-denominator metrics and original
codepoint/UTF-8 observations, pins the first complete source Git checkout,
and rejects corrupted predictions even if a reported score is unchanged.
The source is synthetic. Verified labels do not imply real-world WSD skill.
"""

from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
MEASURED_HEAD="6b851bb1efd128f96e57078e67e0241f829adef1"
RECORDED_BASE_MAIN="3d813620c10a06d92f3c8e87422bb653d5f7a949"
RULE_SHA="e228e7d6cba224b42b19eac40b580f6c3a6ba3d2603dd8bb7aa3c6fbef9c0778"
CASE_SHA="140e4a1658d8ccc92822ff3dd5699b39495b493aa423610e681033109fb92774"
RULES_COMPILED_SHA="02c9c7fbcac4fcc282376071ed2ede9abddc22d52e2c4805db22ba21e40c7fc9"
ORIGINAL_OUTCOME_SHA="9d909a3260445b9b0527e4bb20e2a64dc2220b51d6ee7bdb8b4d36eab8257d7d"
SOURCE_FILES=(
    "src/tokenizer_engine/contextual_cues.py",
    "src/tokenizer_engine/sense_router.py",
    "src/tokenizer_engine/sense_fusion.py",
    "experiments/anchored_cue_evidence/benchmark.py",
    "experiments/anchored_cue_evidence/rules_050.json",
    "experiments/anchored_cue_evidence/cases_050.jsonl",
)


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def git_original(path, commit=MEASURED_HEAD):
    return subprocess.check_output(
        ["git","show",f"{commit}:{path}"],cwd=ROOT,
    )


def audited_cases():
    path=HERE/"cases_050.jsonl"
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CASE_SHA:
        raise ValueError("Original authored case source SHA256 changed")
    if raw!=git_original("experiments/anchored_cue_evidence/cases_050.jsonl"):
        raise ValueError("Author-frozen case bytes differ from tested Git source")
    return tuple(json.loads(line) for line in raw.decode("utf-8").splitlines())


def audited_rules():
    path=HERE/"rules_050.json"
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=RULE_SHA:
        raise ValueError("Original authored cue declarations SHA256 changed")
    if raw!=git_original("experiments/anchored_cue_evidence/rules_050.json"):
        raise ValueError("Author-frozen rule bytes differ from tested Git source")
    rules=json.loads(raw)
    if rules.get("study")!="EXP050" or len(rules["rules"])!=29:
        raise ValueError("Original source rule inventory changed")
    return rules["rules"]


def _metrics(cases,choices,multi):
    clear=[c for c in cases if c["gold_sense"] is not None]
    ambiguous=[c for c in cases if c["gold_sense"] is None]
    selected=[c for c in clear if choices[c["id"]] is not None]
    subset=[c for c in cases if c["id"] in multi]
    hits=sum(choices[c["id"]]==c["gold_sense"] for c in cases)
    return {
        "n":len(cases),
        "exact_correct":hits,"exact_accuracy":hits/len(cases),
        "answerable_n":len(clear),
        "answerable_correct":sum(
            choices[c["id"]]==c["gold_sense"] for c in clear),
        "answerable_coverage":len(selected)/len(clear) if clear else None,
        "selected_accuracy":sum(
            choices[c["id"]]==c["gold_sense"] for c in selected
        )/len(selected) if selected else None,
        "abstention_n":len(ambiguous),
        "abstention_correct":sum(choices[c["id"]] is None for c in ambiguous),
        "multioccurrence_n":len(subset),
        "multioccurrence_correct":sum(
            choices[c["id"]]==c["gold_sense"] for c in subset),
        "per_group":{
            k:{"n":len(rows),
               "correct":sum(choices[x["id"]]==x["gold_sense"]
                             for x in rows)}
            for k,rows in sorted({
                key:tuple(c for c in cases if c["group"]==key)
                for key in {c["group"] for c in cases}
            }.items())
        }
    }


def inspect(data):
    if (type(data) is not dict or data.get("study")!="EXP050"
            or data.get("checkout")!=RECORDED_BASE_MAIN
            or data.get("scope")!=
              "frozen_authored_controlled_capability_not_natural_language_accuracy"
            or type(data.get("python")) is not str
            or not data["python"].startswith("3.11.")
            or data.get("case_count")!=44 or data.get("rule_count")!=29
            or data.get("multioccurrence_cases")!=16
            or data.get("compiled_rule_sha256")!=RULES_COMPILED_SHA
            or data.get("rule_source_sha256")!=RULE_SHA
            or data.get("case_source_sha256")!=CASE_SHA
            or data.get("parameters")!={
                "min_score":2.0,"min_margin":1.0,
                "min_sources":2,"per_source_cap":3.0
            }):
        raise ValueError("Original EXP050 source/protocol/result identity changed")
    hashes=data.get("source_sha256")
    if type(hashes) is not dict or set(hashes)!=set(SOURCE_FILES):
        raise ValueError("Original Git source file SHA inventory is incomplete")
    for path in SOURCE_FILES:
        b=git_original(path)
        if hashes[path]!=hashlib.sha256(b).hexdigest():
            raise ValueError(f"{path}: original source Git blob digest changed")
        if path in (
            "src/tokenizer_engine/sense_router.py",
            "src/tokenizer_engine/sense_fusion.py",
        ) and b!=git_original(path, RECORDED_BASE_MAIN):
            raise ValueError("Historical original WSD001 source was modified")
    cases=audited_cases()
    rules=audited_rules()
    if len(cases)!=44 or len({c["id"] for c in cases})!=44:
        raise ValueError("Original authored evaluation denominator changed")
    ids=tuple(c["id"] for c in cases)
    source_multiple=Counter((c["text"],c["focus"]) for c in cases)
    multi={c["id"] for c in cases if source_multiple[c["text"],c["focus"]]>1}
    if len(multi)!=16:
        raise ValueError("Original same-surface multiple-occurrence controls changed")
    rows=data.get("full_original_outcomes")
    if type(rows) is not list or len(rows)!=len(cases):
        raise ValueError("Original complete raw occurrence predictions missing")
    if (data.get("outcomes_sha256")!=sha(rows)
            or data["outcomes_sha256"]!=ORIGINAL_OUTCOME_SHA):
        raise ValueError("Original complete unfiltered predictions SHA pin changed")

    predictions={key:{} for key in ("abstain_all","global","anchored")}
    for row,case in zip(rows,cases):
        if (type(row) is not dict or row.get("id")!=case["id"]
                or row.get("group")!=case["group"]
                or row.get("gold")!=case["gold_sense"]
                or row.get("source_sha256")!=hashlib.sha256(
                    case["text"].encode("utf-8")).hexdigest()
                or row.get("abstain_all") is not None):
            raise ValueError("Original raw case/gold/source identity or order changed")
        text=case["text"]
        start=0
        # Independently anchor the exact indexed whole-word occurrence
        # without calling the candidate router or reading benchmark gold.
        import re
        matches=tuple(re.finditer(
            r"(?<!\w)"+re.escape(case["focus"])+r"(?!\w)",
            text, flags=re.IGNORECASE | re.UNICODE,
        ))
        position=case["occurrence"]
        if position>=len(matches):
            raise ValueError("Original focus occurrence no longer exists")
        m=matches[position]
        if (row.get("focus_start")!=m.start()
                or row.get("focus_end")!=m.end()
                or row.get("focus_byte_start")!=len(text[:m.start()].encode("utf-8"))
                or row.get("focus_byte_end")!=len(text[:m.end()].encode("utf-8"))):
            raise ValueError("Original annotated word Unicode/byte coordinates changed")
        matches=row.get("matched_cues")
        if (type(matches) is not list
                or row.get("matched_cue_count")!=len(matches)):
            raise ValueError("Original physical cue evidence is incomplete")
        for matched in matches:
            if (type(matched) is not dict or set(matched)!={
                    "sense_id","family","start","end",
                    "byte_start","byte_end","word_distance"}):
                raise ValueError("Malformed original per-occurrence cue trace")
            a,b=matched["start"],matched["end"]
            if (type(a) is not int or type(b) is not int
                    or not 0<=a<b<=len(text)
                    or matched["byte_start"]!=len(text[:a].encode("utf-8"))
                    or matched["byte_end"]!=len(text[:b].encode("utf-8"))
                    or type(matched["word_distance"]) is not int
                    or not 1<=matched["word_distance"]<=16):
                raise ValueError("Original source cue byte/word boundaries changed")
            if not any(r["focus"].casefold()==case["focus"].casefold()
                       and r["sense_id"]==matched["sense_id"]
                       and r["family"]==matched["family"]
                       for r in rules):
                raise ValueError("Original cue family was absent from reviewed source")
        if row.get("reason") not in (
                "selected","no_evidence","low_support","too_few_sources",
                "conflicting_evidence"):
            raise ValueError("Original route reason is not a WSD001 outcome")
        for arm in predictions:
            choice=row.get(arm)
            if choice is not None and (type(choice) is not str
                or choice not in {
                    rule["sense_id"] for rule in rules
                    if rule["focus"].casefold()==case["focus"].casefold()
                }):
                raise ValueError("Original predicted sense absent from reviewed source")
            predictions[arm][case["id"]]=choice
        if row["anchored"] is None and row["reason"]=="selected":
            raise ValueError("Selected route cannot silently abstain")
        if row["anchored"] is not None and row["reason"]!="selected":
            raise ValueError("Selected meaning lacks sufficient source support")

    expected={arm:_metrics(cases,predictions[arm],multi)
              for arm in predictions}
    if data.get("scores")!=expected:
        raise ValueError("Full denominator accuracy/coverage metrics were corrupted")
    guard=(
        expected["anchored"]["multioccurrence_correct"]>
        expected["global"]["multioccurrence_correct"]
        and expected["anchored"]["abstention_correct"]==
            expected["anchored"]["abstention_n"]
    )
    if data.get("preregistered_guard_passed") is not guard:
        raise ValueError("Frozen contrast/abstention gate changed")
    # These are original immutable checksum-pinned observations, not a
    # trained/independent natural-language generalization guarantee.
    return {
        "source_commit_tested":MEASURED_HEAD,
        "cases":len(cases),"rules":len(rules),
        "anchored_correct":expected["anchored"]["exact_correct"],
        "global_correct":expected["global"]["exact_correct"],
        "anchored_multi_correct":expected["anchored"]["multioccurrence_correct"],
        "global_multi_correct":expected["global"]["multioccurrence_correct"],
        "anchored_abstentions_correct":expected["anchored"]["abstention_correct"],
        "anchored_answerable_coverage":expected["anchored"]["answerable_coverage"],
        "preregistered_guard_passed":guard,
    }


def audit(path):
    return inspect(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    rows=[audit(HERE/f"receipt_WSD010_seed{seed}.json")
          for seed in ("0","123")]
    if rows[0]!=rows[1]:
        raise ValueError("Original seed runs produced different predictions")
    print(json.dumps({"seed_reports":rows,
                      "source_pins_valid":True},
                     indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    sys.exit(main())
