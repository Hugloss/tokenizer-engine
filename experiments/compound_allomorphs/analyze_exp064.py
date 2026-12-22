"""Summarize the EXP064 receipt into RESULTS_064.md tables."""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))
from harness import mcnemar_power_n  # noqa: E402

RECEIPT = os.path.join(os.path.dirname(__file__), "receipt_064_v2.jsonl")


def mean_sd(values):
    if len(values) < 2:
        return f"{values[0]:.3f}"
    return f"{statistics.mean(values):.3f}±{statistics.stdev(values):.3f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", default=RECEIPT)
    args = parser.parse_args()
    with open(args.receipt) as handle:
        records = [json.loads(line) for line in handle if line.strip()]
    versions = {r.get("version", 1) for r in records}
    if len(versions) != 1 or len({(r["n_stems"], r["seed"]) for r in records}) != len(records):
        raise ValueError("expected one version and unique replicates")
    print(f"EXP064 generator version {versions.pop()}")

    by_size = defaultdict(list)
    for rec in records:
        by_size[rec["n_stems"]].append(rec)
    out = [f"Replicates: {len(records)} "
           f"({', '.join(f'{n} stems × {len(rs)} seeds' for n, rs in sorted(by_size.items()))})",
           ""]
    for n_stems, recs in sorted(by_size.items()):
        out.append(f"## Lexicon {n_stems} stems ({len(recs)} seeds)")
        out.append("")
        out.append("| arm | exact | oracle | unknown | simplex FS | "
                   "derivation split | abstain |")
        out.append("|---|---|---|---|---|---|---|")
        for arm in sorted(recs[0]["arms"]):
            def col(key, arm=arm):
                return mean_sd([r["arms"][arm][key] for r in recs])
            out.append(f"| {arm} | {col('exact_boundary')} | "
                       f"{col('oracle_top8')} | {col('unknown_rate')} | "
                       f"{col('simplex_false_split')} | "
                       f"{col('derivation_split')} | "
                       f"{col('abstention_rate')} |")
        out.append("")
        for arm in ("A5", "A6", "A7"):
            gains = [r["paired_vs_a0"][arm]["gain"] for r in recs]
            losses = [r["paired_vs_a0"][arm]["loss"] for r in recs]
            n = recs[0]["arms"]["A0"]["n_compound"]
            discordant = (statistics.mean(gains) + statistics.mean(losses)) / n
            power = {f"{d}pp": mcnemar_power_n(discordant, d / 100)
                     for d in (1, 2, 3)}
            out.append(f"- {arm} vs A0 paired per {n} compounds: "
                       f"gain {statistics.mean(gains):.1f}, "
                       f"loss {statistics.mean(losses):.1f}, "
                       f"discordant rate {discordant:.3f}; "
                       f"McNemar n for 80% power: {power}")
        out.append("")
        out.append("Coverage ceiling (unknown_score removed), exact:")
        for arm in ("A0", "A5", "A7"):
            base = statistics.mean(r["arms"][arm]["exact_boundary"]
                                   for r in recs)
            ceiling = statistics.mean(
                r["coverage_ceiling"][arm]["exact_boundary"] for r in recs)
            out.append(f"- {arm}: {base:.3f} -> {ceiling:.3f} "
                       f"(threshold loss {ceiling - base:+.3f})")
        out.append("")
        strata = defaultdict(lambda: defaultdict(list))
        for rec in recs:
            for arm in ("A0", "A5", "A7"):
                for name, vals in rec["arms"][arm]["strata"].items():
                    strata[name][arm].append(vals["exact"])
                    if arm == "A0":
                        strata[name]["n"].append(vals["n"])
        out.append("| stratum | n/replicate | A0 | A5 | A7 |")
        out.append("|---|---|---|---|---|")
        for name in sorted(strata, key=lambda s: -sum(strata[s]["n"])):
            vals = strata[name]
            support = sum(vals["n"]) / len(recs)
            if support < 20:
                continue
            out.append(f"| {name} | {support:.0f} | "
                       f"{statistics.mean(vals['A0']):.3f} | "
                       f"{statistics.mean(vals['A5']):.3f} | "
                       f"{statistics.mean(vals['A7']):.3f} |")
        out.append("")
    sensitivity = [r["penalty_sensitivity_a5"] for r in records
                   if "penalty_sensitivity_a5" in r]
    if sensitivity:
        out.append(f"## Penalty sensitivity, A5 at 2000 stems "
                   f"({len(sensitivity)} seeds)")
        out.append("")
        out.append("| edit,split | exact | simplex FS | derivation split |")
        out.append("|---|---|---|---|")
        for key in sensitivity[0]:
            out.append(
                f"| {key} | "
                f"{mean_sd([s[key]['exact_boundary'] for s in sensitivity])} | "
                f"{mean_sd([s[key]['simplex_false_split'] for s in sensitivity])} | "
                f"{mean_sd([s[key]['derivation_split'] for s in sensitivity])} |")
        out.append("")
    print("\n".join(out))


if __name__ == "__main__":
    main()
