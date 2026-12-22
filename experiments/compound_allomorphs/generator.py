"""EXP064 synthetic Swedish-like compound generator.

Stems are generated pseudo-words with controlled ending classes, not Swedish
vocabulary. Compounds are built with the same transition families the
lattice implements, so exact-boundary rates here measure mechanism
interaction, ambiguity and scoring behaviour under controlled conditions --
never Swedish accuracy. What transfers to EXP063 is the shape of the
tradeoffs (false-split risk vs lexicon size, ranking vs coverage, penalty
sensitivity, discordant-pair rates for power analysis), not the levels.
"""
from __future__ import annotations

import random
from collections import Counter

ONSETS = ["b", "d", "f", "g", "h", "j", "k", "l", "m", "n", "p", "r", "s",
          "t", "v", "br", "dr", "fl", "gr", "kl", "kr", "pl", "sk", "sl",
          "sm", "sn", "sp", "st", "sv", "tr", "bj", "fj", "hj", "lj", "sj",
          "tj", ""]
VOWELS = ["a", "e", "i", "o", "u", "y", "å", "ä", "ö"]
CODAS = ["l", "m", "n", "r", "s", "t", "k", "p", "nd", "ng", "rk", "st",
         "lt", "mp", "nt", "ld", "rd", "g", "v", "b", "d"]
DOUBLE_CODAS = ["gg", "ss", "ll", "mm", "nn", "pp", "tt", "kk", "bb", "dd"]
DERIVATION_SUFFIXES = ["het", "ning", "skap", "dom", "lig", "ig", "bar",
                       "sam", "else", "eri"]

# Ending-class mix of the generated stem inventory.
CLASS_WEIGHTS = {"a": 0.22, "e": 0.18, "consonant": 0.42, "double": 0.10,
                 "s": 0.08}

# Mechanism mix for a nonfinal constituent, before applicability filtering.
MECHANISM_WEIGHTS = {"direct": 0.42, "s": 0.24, "drop_final_vowel": 0.10,
                     "replace_final_a": 0.05, "a": 0.03, "e": 0.03,
                     "drop_e_s": 0.05, "degemination": 0.08}

HEAD_INFLECTION_RATE = 0.30
UNKNOWN_CONSTITUENT_RATE = 0.10
PART_COUNT_WEIGHTS = {2: 0.72, 3: 0.22, 4: 0.06}


def _syllable(rng):
    return rng.choice(ONSETS) + rng.choice(VOWELS) + rng.choice(CODAS)


def make_stem(rng, ending_class):
    stem = _syllable(rng)
    if rng.random() < 0.35:
        stem += _syllable(rng)
    # Strip to a consonant-final base, then force the ending class.
    while stem and stem[-1] in "aeiouyåäö":
        stem = stem[:-1]
    if len(stem) < 3:
        stem += rng.choice(CODAS)
    if ending_class == "a":
        return stem + "a"
    if ending_class == "e":
        return stem + "e"
    if ending_class == "double":
        return stem[:-1] + rng.choice(DOUBLE_CODAS) if stem[-1] not in "aeiouyåäö" else stem + rng.choice(DOUBLE_CODAS)
    if ending_class == "s":
        return stem if stem.endswith("s") else stem + "s"
    return stem


def make_inventory(rng, n_stems):
    classes = list(CLASS_WEIGHTS)
    weights = list(CLASS_WEIGHTS.values())
    stems, seen = [], set()
    while len(stems) < n_stems:
        cls = rng.choices(classes, weights)[0]
        if stems and rng.random() < 0.25:
            # Stem family: derive from an existing stem so substring and
            # prefix relations create genuine parse ambiguity.
            base, _ = rng.choice(stems)
            stem = base.rstrip("ae") + rng.choice(
                ["a", "e", "en", "et", "ar", "or", "s", "t", "n", "lig", "ig"])
            cls = ("a" if stem.endswith("a") else
                   "e" if stem.endswith("e") else
                   "s" if stem.endswith("s") else "consonant")
        else:
            stem = make_stem(rng, cls)
        if stem in seen or len(stem) < 3:
            continue
        seen.add(stem)
        stems.append((stem, cls))
    return stems


def _applicable(mechanism, stem, cls, next_stem):
    if mechanism == "direct":
        return True
    if mechanism == "s":
        return cls != "s"
    if mechanism in ("a", "e"):
        return cls in ("consonant", "double")
    if mechanism == "drop_final_vowel":
        return cls in ("a", "e") and len(stem) >= 4
    if mechanism == "replace_final_a":
        return cls == "a" and len(stem) >= 4
    if mechanism == "drop_e_s":
        return cls == "e" and len(stem) >= 4
    if mechanism == "degemination":
        return cls == "double" and next_stem[0] == stem[-1]
    return False


def _piece_surface(mechanism, stem, rng):
    """Surface of a nonfinal piece, linker attached to the left."""
    if mechanism == "direct":
        return stem
    if mechanism == "s":
        return stem + "s"
    if mechanism == "a":
        return stem + "a"
    if mechanism == "e":
        return stem + "e"
    if mechanism == "drop_final_vowel":
        return stem[:-1]
    if mechanism == "replace_final_a":
        return stem[:-1] + rng.choice("ou")
    if mechanism == "drop_e_s":
        return stem[:-1] + "s"
    if mechanism == "degemination":
        return stem  # next piece loses its initial duplicate consonant
    raise ValueError(mechanism)


def _inflect_head(head, cls, rng):
    if cls == "a":
        return head[:-1] + rng.choice(["or", "orna"])
    if cls == "e":
        return head[:-1] + rng.choice(["ar", "arna"])
    return head + rng.choice(["en", "et", "ar", "er", "arna", "erna", "na"])


def build_compound(rng, constituents):
    """constituents: list of (stem, class). Returns a harness row."""
    mechanisms = []
    pieces = []
    for i, (stem, cls) in enumerate(constituents[:-1]):
        nxt = constituents[i + 1][0]
        options = [m for m in MECHANISM_WEIGHTS
                   if _applicable(m, stem, cls, nxt)]
        weights = [MECHANISM_WEIGHTS[m] for m in options]
        mechanism = rng.choices(options, weights)[0]
        mechanisms.append(mechanism)
        surface = _piece_surface(mechanism, stem, rng)
        if i and mechanisms[i - 1] == "degemination":
            surface = surface[1:]
        pieces.append(surface)
    head, head_cls = constituents[-1]
    head_surface = head
    if mechanisms and mechanisms[-1] == "degemination":
        head_surface = head[1:]
    inflected = rng.random() < HEAD_INFLECTION_RATE
    if inflected:
        head_surface = _inflect_head(head_surface, head_cls, rng)
    pieces.append(head_surface)
    boundaries, pos = [], 0
    for piece in pieces[:-1]:
        pos += len(piece)
        boundaries.append(pos)
    rare = [m for m in mechanisms if m not in ("direct", "s")]
    stratum = rare[0] if rare else (mechanisms[0] if mechanisms else "direct")
    if inflected:
        stratum += "+head_inflection"
    return {"surface": "".join(pieces), "boundaries": tuple(boundaries),
            "lexemes": tuple(s for s, _ in constituents),
            "cohort": "compound", "stratum": stratum,
            "mechanisms": tuple(mechanisms), "parts": len(constituents)}


def generate(seed, n_stems, n_train_compounds=4000, n_test_compounds=3000,
             n_simplex=1000, n_derivations=500, *, version=2):
    """One replicate: (lexicon, rows). Test surfaces are disjoint from the
    training compounds. Known simplex negatives reuse inventory stems.
    Version 1 preserves the original EXP064-066 sampling for replay.
    """
    if version not in (1, 2) or n_stems <= 20:
        raise ValueError("expected version 1 or 2 and more than 20 stems")

    def draws(count):
        # Bound rejection sampling for impossible cohort sizes.
        for _ in range(max(1000, 100 * count)):
            yield
        raise ValueError("cannot draw enough distinct surfaces")

    rng = random.Random(seed)
    inventory = make_inventory(rng, n_stems)
    # A withheld pool never enters the lexicon or training compounds; test
    # compounds forced to use it form the unknown-constituent stratum.
    n_withheld = max(20, n_stems // 20)
    withheld, inventory = inventory[:n_withheld], inventory[n_withheld:]
    withheld_forms = {s for s, _ in withheld}
    n_lexicon_stems = len(inventory)
    stems = [s for s, _ in inventory]
    # Zipf-like constituent popularity.
    popularity = [1.0 / (i + 10) ** 0.8 for i in range(n_lexicon_stems)]
    rng.shuffle(popularity)

    def draw(k):
        return [inventory[rng.choices(range(n_lexicon_stems), popularity)[0]]
                for _ in range(k)]

    counts = Counter()
    train_surfaces = set()
    trained = 0
    for _ in draws(n_train_compounds):
        if trained == n_train_compounds:
            break
        k = rng.choices(list(PART_COUNT_WEIGHTS),
                        list(PART_COUNT_WEIGHTS.values()))[0]
        row = build_compound(rng, draw(k))
        if version == 2 and row["surface"] in withheld_forms:
            continue
        trained += 1
        train_surfaces.add(row["surface"])
        counts[row["surface"]] += 1
        for lexeme in row["lexemes"]:
            counts[lexeme] += 1
    lexicon = {stem: 1.0 + counts.get(stem, 0) for stem in stems}
    for surface in train_surfaces:
        lexicon[surface] = 1.0 + counts[surface]

    rows, seen_surfaces = [], set()
    excluded = lexicon if version == 2 else train_surfaces
    for _ in draws(n_test_compounds):
        if len(rows) == n_test_compounds:
            break
        k = rng.choices(list(PART_COUNT_WEIGHTS),
                        list(PART_COUNT_WEIGHTS.values()))[0]
        constituents = draw(k)
        unknown = rng.random() < UNKNOWN_CONSTITUENT_RATE
        if unknown:
            constituents[rng.randrange(k)] = rng.choice(withheld)
        row = build_compound(rng, constituents)
        if row["surface"] in excluded or row["surface"] in seen_surfaces:
            continue
        seen_surfaces.add(row["surface"])
        if unknown:
            row = dict(row, stratum=row["stratum"] + "+unknown_constituent")
        rows.append(row)

    target = len(rows) + n_simplex
    for attempt, _ in enumerate(draws(n_simplex)):
        if len(rows) == target or (version == 1 and attempt == n_simplex):
            break
        roll = rng.random()
        if roll < 0.25:
            # Inflected known simplex: the false-split risk case for
            # head-inflection and allomorph arms.
            stem, cls = inventory[rng.randrange(n_lexicon_stems)]
            surface = _inflect_head(stem, cls, rng)
            if surface in lexicon or (version == 2 and surface in seen_surfaces):
                continue
            rows.append({"surface": surface, "boundaries": (),
                         "lexemes": (stem,), "cohort": "simplex",
                         "stratum": "inflected_simplex"})
        elif roll < 0.75:
            stem = rng.choice(stems)  # known whole word
            if version == 2 and (stem in seen_surfaces or stem in train_surfaces):
                continue
            rows.append({"surface": stem, "boundaries": (),
                         "lexemes": (stem,), "cohort": "simplex",
                         "stratum": "known_simplex"})
        else:
            cls = rng.choices(list(CLASS_WEIGHTS),
                              list(CLASS_WEIGHTS.values()))[0]
            stem = make_stem(rng, cls)
            if stem in lexicon or (version == 2 and stem in seen_surfaces):
                continue
            rows.append({"surface": stem, "boundaries": (),
                         "lexemes": (stem,), "cohort": "simplex",
                         "stratum": "novel_simplex"})
        seen_surfaces.add(rows[-1]["surface"])
    target = len(rows) + n_derivations
    for attempt, _ in enumerate(draws(n_derivations)):
        if len(rows) == target or (version == 1 and attempt == n_derivations):
            break
        stem, cls = inventory[rng.randrange(n_lexicon_stems)]
        base = stem[:-1] if cls in ("a", "e") and rng.random() < 0.5 else stem
        surface = base + rng.choice(DERIVATION_SUFFIXES)
        if surface in lexicon or (version == 2 and surface in seen_surfaces):
            continue
        seen_surfaces.add(surface)
        rows.append({"surface": surface, "boundaries": (),
                     "lexemes": (stem,), "cohort": "derivation",
                     "stratum": "derivation"})
    return lexicon, rows
