"""EXP012 fixed authored Swedish sentence-context contrast fixture.

Examples are authored for engineering diagnostics, not representative Swedish
or independently licensed lexicographic gold. No hidden model training labels.
The test cases must not be changed after protocol freeze.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    case_id: str
    split: str
    text: str
    expected: tuple[str, ...]   # per `bilade` occurrence: travel/demolition/ambiguous


CASES = (
    Case("D01", "dev", "Jag bilade ner till Europa.", ("travel",)),
    Case("D02", "dev", "Jag bilade upp källargolvet.", ("demolition",)),
    Case("D03", "dev", "Vi bilade upp till Norrland.", ("travel",)),
    Case("D04", "dev", "Vi bilade upp betongen.", ("demolition",)),
    Case("D05", "dev", "Jag bilade hela dagen.", ("ambiguous",)),
    Case("D06", "dev", "Jag bilade upp.", ("ambiguous",)),
    Case("D07", "dev", "Jag bilade till bygget för att renovera källaren.", ("travel",)),
    Case("D08", "dev", "Jag bilade golvet tills det sprack.", ("demolition",)),
    Case("V01", "validation", "Vi bilade ner till Danmark och skulle renovera huset.", ("travel",)),
    Case("V02", "validation", "Vi bilade upp betongplattan innan semestern.", ("demolition",)),
    Case("V03", "validation", "Jag bilade vid huset.", ("ambiguous",)),
    Case("V04", "validation", "Jag bilade först till byggvaruhuset.", ("travel",)),
    Case("V05", "validation", "Vi bilade sönder källargolvet.", ("demolition",)),
    Case("V06", "validation", "Hon bilade till fabriken för att bila golvet.", ("travel",)),
    Case("V07", "validation", "Han bilade bort betongen och åkte sedan till Europa.", ("demolition",)),
    Case("V08", "validation", "Bilade jag upp?", ("ambiguous",)),
    Case("T01", "test", "Jag bilade ner till Europa för att renovera ett golv.", ("travel",)),
    Case("T02", "test", "Jag bilade upp källargolvet innan vi reste till Europa.", ("demolition",)),
    Case("T03", "test", "Jag bilade upp till huset där vi skulle renovera källaren.", ("travel",)),
    Case("T04", "test", "Vi bilade upp golvet i garaget.", ("demolition",)),
    Case("T05", "test", "Jag bilade upp till Norrland och rev golvet.", ("travel",)),
    Case("T06", "test", "Jag bilade bort betongen på vägen.", ("demolition",)),
    Case("T07", "test", "Vi bilade utan att säga vart.", ("ambiguous",)),
    Case("T08", "test", "Jag bilade sedan upp.", ("ambiguous",)),
    Case("T09", "test", "Vi bilade till huset och bilade sedan upp källargolvet.", ("travel", "demolition")),
    Case("T10", "test", "Jag bilade upp golvet och bilade ner till Europa.", ("demolition", "travel")),
    Case("T11", "test", "De bilade upp till renoveringen av källargolvet.", ("travel",)),
    Case("T12", "test", "Vi bilade där hela kvällen.", ("ambiguous",)),
    Case("T13", "test", "Jag bilade upp den gamla betongen.", ("demolition",)),
    Case("T14", "test", "Efter renoveringen bilade vi till Danmark.", ("travel",)),
    Case("T15", "test", "Trots resplanerna bilade vi upp källargolvet.", ("demolition",)),
    Case("T16", "test", "Jag bilade med familjen till Danmark.", ("travel",)),
    Case("T17", "test", "Jag bilade hela vägen ner till Europa.", ("travel",)),
    Case("T18", "test", "Jag bilade när vi renoverade huset.", ("ambiguous",)),
    Case("T19", "test", "Jag bilade fram till byggnaden.", ("travel",)),
    Case("T20", "test", "Jag bilade upp väggen när vi byggde om.", ("demolition",)),
    Case("T21", "test", "Jag bilade först upp till fabriken och bilade därefter upp golvet.", ("travel", "demolition")),
    Case("T22", "test", "Jag bilade vid renoveringen.", ("ambiguous",)),
)

SENSES = ("travel", "demolition")
EXPANSIONS = {"travel": "körde bil", "demolition": "bröt upp"}
