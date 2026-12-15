"""Compare frozen EXP052 with EXP053 on identical fresh probes."""
import json
from pathlib import Path
import sys

from tokenizer_engine.spelling_variants import SpellingVariantIndex
from tokenizer_engine.swedish_initial_sound import swedish_initial_sound_keys
from tokenizer_engine.swedish_ascii_variants import swedish_ascii_variant_keys
from fixture import VOCABULARY, CASES


def measure():
    old = SpellingVariantIndex(VOCABULARY, key_builder=swedish_initial_sound_keys)
    new = SpellingVariantIndex(VOCABULARY, key_builder=swedish_ascii_variant_keys)
    if len({c[0] for c in CASES}) != len(CASES):
        raise ValueError("duplicate query")
    rows = []
    for query, category, targets in CASES:
        a, b = old.lookup(query, max_candidates=3), new.lookup(query, max_candidates=3)
        arms = {}
        for name, result in (("prior", a), ("extended", b), ("unsafe", b)):
            top = tuple(c.form for c in result.candidates)
            selected = (top[0] if top else None) if name == "unsafe" else result.trusted_form
            arms[name] = dict(top3=top, selected=selected, total=result.total_candidates,
                              reason=result.reason)
        rows.append(dict(query=query, cohort=category, targets=targets, arms=arms))
    def summarize(cohorts, arm):
        group = [r for r in rows if r["cohort"] in cohorts]
        positive = [r for r in group if r["targets"]]
        negative = [r for r in group if not r["targets"]]
        exact = [r for r in group if r["cohort"] in ("exact", "identifier")]
        def hit(r, k):
            return bool(set(r["targets"]) & set(r["arms"][arm]["top3"][:k]))
        return dict(rows=len(group), positive_rows=len(positive),
                    hit_at_1=sum(hit(r, 1) for r in positive),
                    hit_at_3=sum(hit(r, 3) for r in positive),
                    exact_rows=len(exact),
                    exact_preserved=sum(r["arms"][arm]["selected"] == r["query"] for r in exact),
                    negative_rows=len(negative),
                    negative_candidates=sum(bool(r["arms"][arm]["top3"]) for r in negative),
                    negative_accepted=sum(r["arms"][arm]["selected"] is not None for r in negative),
                    selected=sum(r["arms"][arm]["selected"] is not None for r in group))
    groups = {
        "all": {r["cohort"] for r in rows},
        "variants": {"digraph", "mark_loss", "composed", "variant_control", "unsupported"},
        "digraph": {"digraph"}, "mark_loss": {"mark_loss"}, "composed": {"composed"},
        "unsupported_pattern": {"unsupported"},
        "exact_and_identifiers": {"exact", "identifier"},
        "negative_and_ambiguous": {"negative", "ambiguous"},
    }
    return dict(experiment="EXP053", scope="authored_rule_coverage_not_independent_gold",
                vocabulary_size=len(VOCABULARY), groups={
        name: {arm: summarize(cohorts, arm) for arm in ("prior", "extended", "unsafe")}
        for name, cohorts in groups.items()
    }, rows=rows)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: benchmark.py OUTPUT.json")
    Path(sys.argv[1]).write_text(json.dumps(measure(), ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
