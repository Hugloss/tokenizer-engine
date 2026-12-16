"""Small hand-authored lexical baseline; development-only, not a trained model."""
import json
import re
from pathlib import Path
from word010_score import score

VERBS = {"säljer": "sälja", "sälja": "sälja", "tillverkar": "tillverka",
         "hyr": "hyra", "reparerar": "reparera", "erbjuder": "erbjuda",
         "målar": "måla"}
HEADS = ("packning", "tätning", "lager", "skydd")


def predict(text):
    words = re.findall(r"[^\W\d_]+", text.casefold())
    predicates = []
    for i, word in enumerate(words):
        if word not in VERBS:
            continue
        activity = VERBS[word]
        tail = []
        for token in words[i+1:]:
            if token in VERBS or token in {"men", "och"}:
                break
            tail.append(token)
        if activity == "hyra" and tail[:1] == ["ut"]:
            activity += " ut"
            tail = tail[1:]
        polarity = "negated" if "inte" in tail else (
            "planned" if words[max(0, i-2):i] == ["planerar", "att"] else "affirmed")
        obj = " ".join(t for t in tail if t != "inte") or None
        predicates.append([activity, obj, polarity])
    head = next((h for h in HEADS if len(words) == 1 and words[0].endswith(h)), None)
    return {"predicates": predicates, "head": head,
            "insufficient_family_evidence": head is None and not any(
                p[1] and p[2] == "affirmed" for p in predicates)}


def main():
    data = json.loads(Path(__file__).with_name("word010_contrasts.json").read_text(encoding="utf-8"))
    cases = data["cases"]
    print(json.dumps(score(cases, {c["id"]: predict(c["text"]) for c in cases}), indent=2))


if __name__ == "__main__":
    main()
