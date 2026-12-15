"""Frozen first-party artificial lexical probes; not real SNI, supplier or WSD gold."""
from dataclasses import dataclass

from tokenizer_engine.variant_retrieval import LexicalToken
from tokenizer_engine.sense_lexicon import SenseLexicon, SenseRecord, SurfaceForm, SenseRelation


@dataclass(frozen=True)
class Row:
    id: str
    task: str
    split: str
    label: str
    phenomenon: str
    focus: int
    tokens: tuple[LexicalToken, ...]


def word(t):
    return LexicalToken(t, "word")


def literal(t):
    return LexicalToken(t, "literal")


def record(uid, task, split, label, phenomenon, focus, before=(), after=()):
    def tok(x):
        return word(x) if type(x) is str else x
    return Row(uid, task, split, label, phenomenon, len(before),
               tuple(tok(t) for t in (*before, focus, *after)))


# Caller-authored candidate relations, NOT classification labels or an official
# lexicon. Bidirectional direct links only; co-designed with the probes.
LEXICAL_LINKS = (
    ("växthus", "drivhus", "synonym"),
    ("fordon", "åkdon", "synonym"),
    ("renovering", "upprustning", "related"),
    ("rivning", "demolering", "synonym"),
    ("resa", "färd", "synonym"),
    ("löner", "avlöningar", "synonym"),
    ("fest", "kalas", "synonym"),
    ("evenemang", "tillställning", "synonym"),
    ("kullager", "ballbearing", "synonym"),
    ("hydraulpump", "hydraulicpump", "synonym"),
    ("kondensator", "capacitor", "synonym"),
    ("elmotor", "electricmotor", "synonym"),
    ("oljefilter", "oilfilter", "synonym"),
    ("tryckventil", "pressurevalve", "synonym"),
)
# Ambiguous source forms retain ALL candidates; no selected sense is supplied.
# The separate gold labels used by the task are absent from this graph.
AMBIGUOUS_LINKS = (
    ("bilade", "körde", "v"), ("bilade", "mejslade", "v"),
    ("laddade", "uppladdade", "v"), ("laddade", "strömförsörjde", "v"),
    ("fil", "dokument", "n"), ("fil", "verktyg", "n"),
    ("lager", "reserv", "n"), ("lager", "kullager", "n"),
)


def make_lexicon():
    entries, forms, edges = [], [], []
    def add(lemma, pos):
        sid = "authored:" + str(len(entries))
        entries.append(SenseRecord(sid, lemma, pos, "authored lexical hypothesis", "EXP056 fixture"))
        forms.append(SurfaceForm(lemma, sid))
        return sid
    for a, b, kind in LEXICAL_LINKS:
        left, right = add(a, "n"), add(b, "n")
        edges.extend((SenseRelation(left, right, kind, "authored"),
                      SenseRelation(right, left, kind, "authored")))
    for a, b, pos in AMBIGUOUS_LINKS:
        left, right = add(a, pos), add(b, pos)
        edges.extend((SenseRelation(left, right, "related", "authored"),
                      SenseRelation(right, left, "related", "authored")))
    return SenseLexicon(entries, forms, edges)


# Root training focus terms, distinct context signals, DEV focus probes,
# TEST focus+context probes. Each natural root appears with neutral and
# several training contexts; the entire held-out rows are new.
# DEV/TEST entries: (phenomenon, focus, left tuple, right tuple).
ACTIVITY = {
    "garden": (
        ("växthus", "trädgård", "plantor", "odling", "bevattning", "service"),
        ("odling", "plantor", "växt", "jord"),
        (("spelling", "wexthus", ("verksamhet",), ("pågår",)),
         ("compound", "trädgårdsodling", ("beskrivning",), ("uppdrag",)),
         ("context", "service", ("odling",), ("företag",))),
        (("exact", "bevattning", ("utför",), ("arbete",)),
         ("spelling", "traedgaard", ("erbjuder",), ("tjänster",)),
         ("spelling", "W3xthus", ("utför",), ("tjänster",)),
         ("compound", "växthusodling", ("utför",), ("arbete",)),
         ("variant_compound", "wexthusservice", ("erbjuder",), ("arbete",)),
         ("semantic", "drivhus", ("erbjuder",), ("tjänster",)),
         ("context", "service", ("plantor",), ("arbete",))),
    ),
    "mechanical": (
        ("verkstad", "fordon", "hjul", "motor", "däck", "reparation"),
        ("fordon", "motor", "service", "reparation"),
        (("spelling", "werkstad", ("verksamhet",), ("pågår",)),
         ("compound", "motorreparation", ("beskrivning",), ("uppdrag",)),
         ("context", "hjul", ("fordon",), ("företag",))),
        (("exact", "reparation", ("utför",), ("arbete",)),
         ("spelling", "daeck", ("erbjuder",), ("tjänster",)),
         ("sound", "gjul", ("motor",), ("arbete",)),
         ("compound", "fordonsverkstad", ("utför",), ("arbete",)),
         ("variant_compound", "werkstadreparation", ("erbjuder",), ("arbete",)),
         ("semantic", "åkdon", ("erbjuder",), ("tjänster",)),
         ("context", "service", ("fordon",), ("arbete",))),
    ),
    "construction": (
        ("renovering", "betong", "golv", "bygg", "rivning", "mejslade"),
        ("betong", "golv", "bygg", "rivning"),
        (("exact", "renovering", ("verksamhet",), ("pågår",)),
         ("compound", "betonggolv", ("beskrivning",), ("uppdrag",)),
         ("context", "mejslade", ("golv",), ("företag",))),
        (("exact", "betong", ("utför",), ("arbete",)),
         ("exact", "bygg", ("erbjuder",), ("tjänster",)),
         ("compound", "golvrenovering", ("utför",), ("arbete",)),
         ("compound", "betongrivning", ("erbjuder",), ("arbete",)),
         ("semantic", "demolering", ("erbjuder",), ("tjänster",)),
         ("semantic", "upprustning", ("utför",), ("tjänster",)),
         ("context", "bilade", ("betong",), ("golv",))),
    ),
    "travel": (
        ("bilresa", "resa", "körde", "europa", "semester", "transport"),
        ("resa", "europa", "semester", "transport"),
        (("spelling", "korde", ("verksamhet",), ("pågår",)),
         ("compound", "semesterresa", ("beskrivning",), ("uppdrag",)),
         ("context", "körde", ("europa",), ("företag",))),
        (("exact", "bilresa", ("utför",), ("arbete",)),
         ("spelling", "koerde", ("erbjuder",), ("tjänster",)),
         ("sound", "tjörde", ("erbjuder",), ("tjänster",)),
         ("compound", "bilresasemester", ("utför",), ("arbete",)),
         ("semantic", "färd", ("erbjuder",), ("tjänster",)),
         ("context", "bilade", ("semester",), ("europa",)),
         ("context", "service", ("transport",), ("arbete",))),
    ),
    "finance": (
        ("bokföring", "redovisning", "revision", "löner", "bokslut", "giro"),
        ("bokslut", "redovisning", "löner", "revision"),
        (("spelling", "bokforing", ("verksamhet",), ("pågår",)),
         ("compound", "lönerevision", ("beskrivning",), ("uppdrag",)),
         ("context", "giro", ("bokslut",), ("företag",))),
        (("exact", "redovisning", ("utför",), ("arbete",)),
         ("spelling", "bokfoering", ("erbjuder",), ("tjänster",)),
         ("spelling", "loener", ("utför",), ("tjänster",)),
         ("sound", "jiro", ("erbjuder",), ("tjänster",)),
         ("compound", "bokslutsrevision", ("utför",), ("arbete",)),
         ("semantic", "avlöningar", ("erbjuder",), ("tjänster",)),
         ("context", "service", ("bokslut",), ("arbete",))),
    ),
    "events": (
        ("jul", "fest", "evenemang", "konferens", "arrangemang", "stjärna"),
        ("fest", "konferens", "evenemang", "arrangemang"),
        (("sound", "sjärna", ("verksamhet",), ("pågår",)),
         ("compound", "julkonferens", ("beskrivning",), ("uppdrag",)),
         ("context", "jul", ("fest",), ("företag",))),
        (("exact", "evenemang", ("utför",), ("arbete",)),
         ("sound", "schärna", ("erbjuder",), ("tjänster",)),
         ("sound", "gjul", ("fest",), ("arbete",)),
         ("compound", "jularrangemang", ("utför",), ("arbete",)),
         ("semantic", "kalas", ("erbjuder",), ("tjänster",)),
         ("semantic", "tillställning", ("utför",), ("tjänster",)),
         ("context", "service", ("konferens",), ("arbete",))),
    ),
}

PARTS = {
    "bearing": (
        ("kullager", "rullager", "nav", "däck", "lager", literal("BR-A7")),
        ("axel", "nav", "lager", "däck"),
        (("spelling", "dack", ("sortiment",), ("finns",)),
         ("compound", "navlager", ("beskrivning",), ("del",)),
         ("identifier", literal("BR-A7"), ("artikel",), ("kontroll",))),
        (("exact", "rullager", ("säljer",), ("reservdel",)),
         ("spelling", "daeck", ("säljer",), ("reservdel",)),
         ("compound", "däcklager", ("säljer",), ("reservdel",)),
         ("variant_compound", "dacklager", ("säljer",), ("reservdel",)),
         ("semantic", "ballbearing", ("säljer",), ("reservdel",)),
         ("identifier", literal("BR-A7"), ("säljer",), ("reservdel",)),
         ("context", "lager", ("nav",), ("reservdel",))),
    ),
    "pump": (
        ("hydraulpump", "pump", "vatten", "rör", "flöde", literal("P-200")),
        ("vatten", "flöde", "hydraulik", "pump"),
        (("spelling", "floede", ("sortiment",), ("finns",)),
         ("compound", "vattenpump", ("beskrivning",), ("del",)),
         ("identifier", literal("P-200"), ("artikel",), ("kontroll",))),
        (("exact", "hydraulpump", ("säljer",), ("reservdel",)),
         ("spelling", "flode", ("säljer",), ("reservdel",)),
         ("compound", "rörpump", ("säljer",), ("reservdel",)),
         ("variant_compound", "vattenroer", ("säljer",), ("reservdel",)),
         ("semantic", "hydraulicpump", ("säljer",), ("reservdel",)),
         ("identifier", literal("P-200"), ("säljer",), ("reservdel",)),
         ("context", "flöde", ("hydraulik",), ("reservdel",))),
    ),
    "capacitor": (
        ("kondensator", "kapacitans", "spänning", "kretskort", "farad", literal("22mF")),
        ("spänning", "kretskort", "farad", "kapacitans"),
        (("spelling", "spaenning", ("sortiment",), ("finns",)),
         ("compound", "kretskortskondensator", ("beskrivning",), ("del",)),
         ("identifier", literal("22mF"), ("artikel",), ("kontroll",))),
        (("exact", "kretskort", ("säljer",), ("reservdel",)),
         ("spelling", "spanning", ("säljer",), ("reservdel",)),
         ("compound", "kondensatorkapacitans", ("säljer",), ("reservdel",)),
         ("variant_compound", "spaenningskondensator", ("säljer",), ("reservdel",)),
         ("semantic", "capacitor", ("säljer",), ("reservdel",)),
         ("identifier", literal("22mF"), ("säljer",), ("reservdel",)),
         ("context", "artikel", ("farad",), ("reservdel",))),
    ),
    "motor": (
        ("elmotor", "rotor", "kolborste", "lindning", "drivning", literal("BR-a7")),
        ("rotor", "lindning", "ström", "motor"),
        (("exact", "kolborste", ("sortiment",), ("finns",)),
         ("compound", "motorlindning", ("beskrivning",), ("del",)),
         ("identifier", literal("BR-a7"), ("artikel",), ("kontroll",))),
        (("exact", "rotor", ("säljer",), ("reservdel",)),
         ("spelling", "stroem", ("säljer",), ("reservdel",)),
         ("compound", "elmotorlindning", ("säljer",), ("reservdel",)),
         ("variant_compound", "wrotorlindning", ("säljer",), ("reservdel",)),
         ("semantic", "electricmotor", ("säljer",), ("reservdel",)),
         ("identifier", literal("BR-a7"), ("säljer",), ("reservdel",)),
         ("context", "artikel", ("lindning",), ("reservdel",))),
    ),
    "filter": (
        ("oljefilter", "filter", "olja", "luft", "kassett", literal("OF-80")),
        ("filter", "olja", "luft", "kassett"),
        (("exact", "oljefilter", ("sortiment",), ("finns",)),
         ("compound", "luftfilter", ("beskrivning",), ("del",)),
         ("identifier", literal("OF-80"), ("artikel",), ("kontroll",))),
        (("exact", "kassett", ("säljer",), ("reservdel",)),
         ("exact", "oljefilter", ("säljer",), ("reservdel",)),
         ("compound", "filterkassett", ("säljer",), ("reservdel",)),
         ("compound", "oljefilterkassett", ("säljer",), ("reservdel",)),
         ("semantic", "oilfilter", ("säljer",), ("reservdel",)),
         ("identifier", literal("OF-80"), ("säljer",), ("reservdel",)),
         ("context", "artikel", ("olja",), ("reservdel",))),
    ),
    "valve": (
        ("tryckventil", "ventil", "tryck", "säkerhet", "spjäll", literal("TV-20")),
        ("tryck", "säkerhet", "reglering", "spjäll"),
        (("spelling", "saekerhet", ("sortiment",), ("finns",)),
         ("compound", "säkerhetsventil", ("beskrivning",), ("del",)),
         ("identifier", literal("TV-20"), ("artikel",), ("kontroll",))),
        (("exact", "tryckventil", ("säljer",), ("reservdel",)),
         ("spelling", "sakerhet", ("säljer",), ("reservdel",)),
         ("spelling", "wentil", ("säljer",), ("reservdel",)),
         ("compound", "tryckspjäll", ("säljer",), ("reservdel",)),
         ("semantic", "pressurevalve", ("säljer",), ("reservdel",)),
         ("identifier", literal("TV-20"), ("säljer",), ("reservdel",)),
         ("context", "artikel", ("reglering",), ("reservdel",))),
    ),
}


def domain_rows(task, spec):
    rows = []
    neutral = ("beskrivning",) if task == "activity" else ("artikel",)
    tail = ("uppdrag",) if task == "activity" else ("del",)
    for label, (roots, cues, dev, test) in spec.items():
        for i, root in enumerate(roots):
            rows.append(record(f"{task}:{label}:train:{i}:neutral", task, "train", label,
                               "train", root, neutral, tail))
            for j, cue in enumerate(cues):
                # Alternating directional patterns, no labels in source text.
                before, after = ((cue, "gäller"), tail) if j % 2 == 0 else (neutral, (cue, "idag"))
                rows.append(record(f"{task}:{label}:train:{i}:{j}", task, "train", label,
                                   "train", root, before, after))
        for split, cases in (("dev", dev), ("test", test)):
            for i, (phen, focus, before, after) in enumerate(cases):
                rows.append(record(f"{task}:{label}:{split}:{i}", task, split, label,
                                   phen, focus, before, after))
    return rows


# Same-focus, differently labeled contexts. Each item lists real lexical cues
# chosen by the author plus a paired order contrast for fil/lager.
SENSES = {
    "bilade_travel": ("bilade", ("familjen", "semester", "europa", "vägen"),
                      ("till", "europa"), ("familjen", "semester")),
    "bilade_chisel": ("bilade", ("betong", "golvet", "renovering", "källaren"),
                      ("upp", "golvet"), ("betong", "renovering")),
    "laddade_upload": ("laddade", ("filen", "servern", "dokument", "nätet"),
                       ("upp", "filen"), ("dokument", "servern")),
    "laddade_charge": ("laddade", ("batteriet", "ström", "bilen", "laddaren"),
                       ("batteriet", "hemma"), ("ström", "laddaren")),
    "fil_document": ("fil", ("datorn", "dokument", "mappen", "skärmen"),
                     ("vid", "datorn", "inte", "verktyget"), ("dokument", "mappen")),
    "fil_tool": ("fil", ("verktyget", "metall", "slipning", "verkstaden"),
                 ("vid", "verktyget", "inte", "datorn"), ("metall", "slipning")),
    "lager_stock": ("lager", ("butiken", "varor", "inventering", "hyllan"),
                    ("vid", "butiken", "inte", "axeln"), ("varor", "inventering")),
    "lager_bearing": ("lager", ("axeln", "hjul", "rotation", "kullager"),
                      ("vid", "axeln", "inte", "butiken"), ("hjul", "rotation")),
}


def sense_rows():
    rows = []
    for label, (focus, cues, ordered, pair) in SENSES.items():
        for i, cue in enumerate(cues):
            rows.append(record(f"sense:{label}:train:l{i}", "sense", "train", label, "train",
                               focus, (cue, "och"), ("idag",)))
            rows.append(record(f"sense:{label}:train:r{i}", "sense", "train", label, "train",
                               focus, ("vi",), ("vid", cue)))
        rows.append(record(f"sense:{label}:train:order", "sense", "train", label, "train",
                           focus, ("nu",), ordered))
        rows.append(record(f"sense:{label}:dev:0", "sense", "dev", label, "context",
                           focus, ("nyss", cues[0]), ("här",)))
        rows.append(record(f"sense:{label}:dev:1", "sense", "dev", label, "context",
                           focus, ("den",), ("vid", cues[1], "idag")))
        rows.append(record(f"sense:{label}:test:0", "sense", "test", label, "context",
                           focus, ("observera", pair[0]), (pair[1],)))
        rows.append(record(f"sense:{label}:test:1", "sense", "test", label, "context",
                           focus, ("igår",), ("vid", cues[2], "här")))
        rows.append(record(f"sense:{label}:test:2", "sense", "test", label, "ordered_context",
                           focus, ("den", "gamla"), ordered))
        rows.append(record(f"sense:{label}:test:3", "sense", "test", label, "context",
                           focus, (cues[3],), ("senare",)))
    return rows


def make_rows():
    return tuple(domain_rows("activity", ACTIVITY) + domain_rows("parts", PARTS) + sense_rows())
