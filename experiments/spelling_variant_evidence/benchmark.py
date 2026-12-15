"""Replay exact / unsafe / guarded policies on precisely the same frozen cases."""
import json
from pathlib import Path
import sys

from tokenizer_engine.spelling_variants import SpellingVariantIndex, swedish_variant_keys
from fixture import VOCABULARY, ALIASES, CASES


def measure() -> dict:
    exact = SpellingVariantIndex(VOCABULARY)
    guarded = SpellingVariantIndex(VOCABULARY, reviewed_aliases=ALIASES,
                                  key_builder=swedish_variant_keys)
    if len({row[0] for row in CASES}) != len(CASES):
        raise ValueError("duplicate query in frozen fixture")
    rows = []
    for query, cohort, targets, expected in CASES:
        exact_result = exact.lookup(query, max_candidates=3)
        result = guarded.lookup(query, max_candidates=3)
        top = tuple(c.form for c in result.candidates)
        alternatives = {
            "exact": (tuple(c.form for c in exact_result.candidates), exact_result.trusted_form),
            "unsafe_first": (top, top[0] if top else None),
            "guarded": (top, result.trusted_form),
        }
        rows.append({
            "query": query, "cohort": cohort, "acceptable_candidates": targets,
            "expected_trusted": expected, "guarded_reason": result.reason,
            "guarded_total_candidates": result.total_candidates,
            "arms": {name: {"top3": candidates, "selected": chosen}
                     for name, (candidates, chosen) in alternatives.items()},
        })
    def summarize(cohorts: set[str], arm: str) -> dict:
        group = [r for r in rows if r["cohort"] in cohorts]
        positive = [r for r in group if r["acceptable_candidates"]]
        negative = [r for r in group if not r["acceptable_candidates"]]
        trusted = [r for r in group if r["expected_trusted"] is not None]
        def hits(r, k):
            return bool(set(r["arms"][arm]["top3"][:k]) & set(r["acceptable_candidates"]))
        return {
            "rows": len(group),
            "positive_rows": len(positive),
            "candidate_hit_at_1": sum(hits(r, 1) for r in positive),
            "candidate_hit_at_3": sum(hits(r, 3) for r in positive),
            "negative_rows": len(negative),
            "negative_candidate_rows": sum(bool(r["arms"][arm]["top3"]) for r in negative),
            "false_accepted_negative": sum(r["arms"][arm]["selected"] is not None for r in negative),
            "trusted_rows": len(trusted),
            "trusted_correct": sum(r["arms"][arm]["selected"] == r["expected_trusted"] for r in trusted),
            "accepted": sum(r["arms"][arm]["selected"] is not None for r in group),
            "policy_agreement": sum(r["arms"][arm]["selected"] == r["expected_trusted"] for r in group),
        }
    groups = {r["cohort"] for r in rows}
    return {
        "experiment": "EXP051", "scope": "authored_public_diagnostic_not_independent_gold",
        "vocabulary_size": len(VOCABULARY), "reviewed_alias_pairs": len(ALIASES),
        "groups": {
            name: {arm: summarize(cohorts, arm) for arm in ("exact", "unsafe_first", "guarded")}
            for name, cohorts in [
                ("all", groups), ("requested", {"requested"}), ("transfer", {"transfer"}),
                ("unsupported", {"unsupported"}), ("positive_variants", {"requested", "transfer", "unsupported"}),
                ("exact_identity", {"exact", "exact_collision", "identifier"}),
                ("homophone_collisions", {"exact_collision"}),
                ("negative_or_ambiguous", {"negative", "ambiguous"}),
                ("reviewed_alias", {"reviewed_alias"}),
            ]
        },
        "rows": rows,
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: benchmark.py OUTPUT.json")
    Path(sys.argv[1]).write_text(json.dumps(measure(), ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
