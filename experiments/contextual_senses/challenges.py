"""Post-freeze exploratory coverage probes, NOT original EXP012 held-out test.

These cases are deliberately non-preregistered and must NEVER be pooled into
original test metrics. They identify missing evidence types for future work.
"""

from benchmark import CANDIDATES, hybrid_evidence
from tokenizer_engine.sense_fusion import find_mentions, resolve_sense, word_spans


# Manually authored, illustrative intent judgments only.
CHALLENGES = (
    ("E01", "Jag bilade runt hela Öland.", "travel"),
    ("E02", "Vi bilade genom Tyskland.", "travel"),
    ("E03", "Jag bilade med bilmaskinen i källaren.", "demolition"),
    ("E04", "Jag bilade upp ett spår i betongen.", "demolition"),
    ("E05", "Vi bilade längs kusten.", "travel"),
    ("E06", "Jag bilade upp en gammal platta.", "demolition"),
    ("E07", "Jag bilade upp utan att säga vart.", "ambiguous"),
)


def run_challenges():
    rows = []
    for id_, text, label in CHALLENGES:
        mention, = find_mentions(text, "bilade")
        output = resolve_sense(text, mention, CANDIDATES,
                               hybrid_evidence(text, mention, word_spans(text)))
        rows.append((id_, label, output.chosen_sense, output.reason))
    return rows


if __name__ == "__main__":
    for row in run_challenges():
        print(*row, sep="\t")
