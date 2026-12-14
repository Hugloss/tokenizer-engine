"""EXP012 authored contextual-sense baselines. No training or downloads.

This scorer intentionally lives in experiments/, not the reusable library:
its Swedish toy cue rules are not licensed gold semantics or production WSD.
"""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

from fixture import CASES
from tokenizer_engine.sense_fusion import (
    SenseCandidate, SenseEvidence, find_mentions, render_expansions,
    resolve_sense, word_spans,
)


# Replacement is a grammatical inflected verb, not the fixture's semantic gloss.
# See AMENDMENT_012_01.md for why `bröt upp` cannot replace `bilade` alone.
CANDIDATES = (SenseCandidate("travel", "körde bil"),
              SenseCandidate("demolition", "mejslade"))
STOPS = {"och", "men", "där", "när", "innan", "för", "eftersom", "att", "tills"}
SKIP_OBJECT_PREFIX = {"upp", "bort", "sönder", "ner", "först", "sedan", "därefter",
                      "vi", "jag", "hon", "han", "de", "den", "det", "gamla",
                      "ett", "en", "hela", "fram"}
MATERIAL_HEADS = ("golv", "betong", "vägg", "platt")


def local_clause(text, mention, words):
    """Exportable local word span, bounded before a second verb or clause."""
    target = next(i for i, t in enumerate(words)
                  if t.start == mention.start and t.end == mention.end)
    after = []
    previous_end = mention.end
    for token in words[target + 1:]:
        if any(c in text[previous_end:token.start] for c in ",.;:!?()"):
            break
        value = token.surface.casefold()
        if value in STOPS or value == mention.surface.casefold():
            break
        after.append(token)
        previous_end = token.end
        if len(after) == 7:
            break
    return tuple(after)


def hybrid_evidence(text, mention, words):
    """Two named *correlated* heuristic signals, per mention, not sentence-wide.

    This is illustrative feature engineering: syntax requires `till` after
    the target or an adjacent object whose lemma-like surface resembles a
    material; lexical support corroborates these same observed clues.
    """
    clause = local_clause(text, mention, words)
    lowered = [token.surface.casefold() for token in clause]
    result = []
    if "till" in lowered:
        i = lowered.index("till")
        if i + 1 < len(lowered):
            result.extend((SenseEvidence("travel", "local_relation", 2.2,
                                         "destination preposition after target"),
                           SenseEvidence("travel", "lexical_support", 1.0,
                                         "nonempty destination phrase")))
    first_content = next((value for value in lowered if value not in SKIP_OBJECT_PREFIX), None)
    if first_content and any(root in first_content for root in MATERIAL_HEADS):
        result.extend((SenseEvidence("demolition", "local_relation", 2.2,
                                     "nearby post-verbal material object"),
                       SenseEvidence("demolition", "lexical_support", 1.0,
                                     "material head in object surface")))
    return tuple(result)


def global_keyword(text):
    """Intentionally leaky bag-of-words: one decision for all mentions."""
    lower = text.casefold()
    if any(x in lower for x in ("golv", "betong", "vägg", "källare", "renover")):
        return "demolition"
    if any(x in lower for x in ("till", "europa", "danmark", "norrland")):
        return "travel"
    return None


def _metrics(rows):
    count = len(rows)
    resolved = [r for r in rows if r["prediction"] is not None]
    correct = sum(r["prediction"] == (None if r["gold"] == "ambiguous"
                                         else r["gold"]) for r in rows)
    correct_decided = sum(r["prediction"] == r["gold"] for r in resolved)
    unsafe = sum(r["prediction"] is not None and r["prediction"] != r["gold"]
                 for r in rows)
    return {"mentions": count, "correct_decisions": correct,
            "overall_decision_accuracy": round(correct / count, 6) if count else None,
            "resolved": len(resolved), "abstained": count - len(resolved),
            "coverage": round(len(resolved) / count, 6) if count else None,
            "correct_resolved": correct_decided, "unsafe_expansions": unsafe,
            "selective_accuracy": round(correct_decided / len(resolved), 6)
            if resolved else None,
            "unknown_abstained": sum(r["gold"] == "ambiguous" and
                                     r["prediction"] is None for r in rows)}


def _source_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    root = Path(__file__).resolve().parents[2]
    sources = ("src/tokenizer_engine/sense_fusion.py",
               "experiments/contextual_senses/PROTOCOL_012.md",
               "experiments/contextual_senses/fixture.py",
               "experiments/contextual_senses/AMENDMENT_012_01.md",
               "experiments/contextual_senses/benchmark.py")
    arms = ("majority", "global_keyword", "hybrid_selective")
    rows = []
    for case in CASES:
        mentions = find_mentions(case.text, "bilade")
        if len(mentions) != len(case.expected):
            raise AssertionError(f"fixture occurrence count mismatch: {case.case_id}")
        words = word_spans(case.text)  # expensive derived spans computed ONCE
        decisions = [resolve_sense(case.text, mention, CANDIDATES,
                                   hybrid_evidence(case.text, mention, words))
                     for mention in mentions]
        _ = render_expansions(case.text, decisions)  # validate all offsets jointly
        for i, (mention, gold, decision) in enumerate(zip(mentions, case.expected, decisions)):
            for arm in arms:
                prediction = ("travel" if arm == "majority" else
                              global_keyword(case.text) if arm == "global_keyword" else
                              decision.chosen_sense)
                candidate = next((c for c in CANDIDATES
                                  if c.sense_id == prediction), None)
                derived = (case.text[:mention.start] + candidate.paraphrase +
                           case.text[mention.end:]) if candidate else case.text
                rows.append({"case_id": case.case_id, "split": case.split,
                             "occurrence": i, "text": case.text,
                             "start": mention.start, "end": mention.end,
                             "surface": mention.surface, "gold": gold,
                             "arm": arm, "prediction": prediction,
                             "reason": decision.reason if arm == "hybrid_selective"
                             else ("selected" if prediction else "no_evidence"),
                             "rendered_single": derived,
                             "scores": [asdict(score) for score in decision.scores]
                             if arm == "hybrid_selective" else [],
                             "evidence": [asdict(item) for item in decision.evidence]
                             if arm == "hybrid_selective" else []})
    summaries = {split: {arm: _metrics([r for r in rows
                                        if r["split"] == split and r["arm"] == arm])
                         for arm in arms}
                 for split in ("dev", "validation", "test")}
    return {"experiment": "EXP012", "fixture_type": "authored_synthetic",
            "claim": "diagnostic only: no fitted semantic model, no real Swedish evaluation",
            "source_sha256": {src: _source_sha(root / src) for src in sources},
            "summaries": summaries, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write new receipt; never overwrite")
    args = parser.parse_args()
    content = json.dumps(run(), ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as out:
            out.write(content)
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
