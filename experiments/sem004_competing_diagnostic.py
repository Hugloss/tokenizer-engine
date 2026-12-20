"""WORD010/SEM004-F6: freeze competing-domain negative controls."""
from sem004_context_diagnostic import TRAIN
from sem004_semantic_diagnostic import fit, predict

CHALLENGE = (
    ("warehouse", "företaget har ett lager med färg"),
    ("warehouse", "reservdelar för maskiner finns i lager"),
    ("layer", "ett lager färg skyddar kullagret"),
    ("beer", "mekanikern dricker en lager"),
)


def main():
    assert not {t for _, t in TRAIN} & {t for _, t in CHALLENGE}
    for expand, expected in (
        (False, ("warehouse", None, "layer", "beer")),
        (True, ("layer", None, "layer", "bearing")),
    ):
        model = fit(TRAIN, expand)
        predictions = tuple(predict(t, model, expand) for _, t in CHALLENGE)
        assert predictions == expected
        correct = sum(p == label for p, (label, _) in zip(predictions, CHALLENGE))
        print(expand, predictions, correct, len(CHALLENGE))


if __name__ == "__main__":
    main()
