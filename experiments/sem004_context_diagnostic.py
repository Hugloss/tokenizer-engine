"""WORD010/SEM004-F: authored Swedish context contrasts, not independent evaluation."""
import re
from collections import Counter

TRAIN = (
    ("bearing", "mekanikern byter lager i axeln"),
    ("bearing", "maskinen behöver nytt lager"),
    ("warehouse", "varor förvaras i lager"),
    ("warehouse", "företaget har ett lager med varor"),
    ("layer", "målaren lägger ett lager färg"),
    ("layer", "ett tunt lager lack"),
    ("beer", "bryggeriet brygger ljus lager"),
    ("beer", "gästen dricker en kall lager"),
)
TEST = (
    ("bearing", "teknikern byter lager i motorn"),
    ("warehouse", "butiken förvarar varor i sitt lager"),
    ("layer", "applicera ett tunt lager färg"),
    ("beer", "restaurangen serverar kall lager"),
    ("bearing", "kullagret ersätts med ett nytt lager"),
    ("warehouse", "godset placeras i en terminal med lager"),
    ("layer", "ytan täcks med ett skikt av lager"),
    ("beer", "beställ en pilsner eller lager"),
)


def tokens(text):
    return set(re.findall(r"[^\W\d_]+", text.casefold())) - {"lager"}


def fit(rows):
    counts = {}
    for label, text in rows:
        counts.setdefault(label, Counter()).update(tokens(text))
    return counts


def predict(text, counts, *, exclusive=False):
    words = tokens(text)
    if exclusive:
        words = {w for w in words if sum(w in c for c in counts.values()) == 1}
    scores = {label: sum(c[w] for w in words) for label,c in counts.items()}
    best = max(scores.values(), default=0)
    winners = [label for label, score in scores.items() if score == best]
    return winners[0] if best and len(winners) == 1 else None


def main():
    counts = fit(TRAIN)
    assert not {t for _,t in TRAIN} & {t for _,t in TEST}
    predictions = [(label, predict(text, counts), text) for label,text in TEST]
    for row in predictions:
        print(row)
    print("correct", sum(a == b for a,b,_ in predictions), "total", len(TEST))
    print("coverage", sum(b is not None for _,b,_ in predictions))
    assert sum(a == b for a,b,_ in predictions) == 6
    exclusive = [(label, predict(text, counts, exclusive=True)) for label,text in TEST]
    # Negative ablation: removing shared words hurts this authored set.
    assert sum(a == b for a,b in exclusive) == 5
    assert sum(b is not None for _,b in exclusive) == 6
    print("exclusive accuracy", 5, len(TEST))


if __name__ == "__main__":
    main()
