"""WSD003: authored toy lexical senses, NOT a Swedish synonym database.

Every source label is synthetic for testing only; these strings are not
retrieved from SALDO, Swesaurus, WordNet or a third-party private resource.
"""

from tokenizer_engine.sense_lexicon import (
    ReviewedExpansion, SenseLexicon, SenseRecord, SenseRelation, SurfaceForm,
)

PROVENANCE = "WSD003:author-reviewed-toy-only"

RECORDS = (
    SenseRecord("bila.travel", "bila", "VERB", "travel by car", PROVENANCE),
    SenseRecord("bila.demolition", "bila", "VERB", "demolish material", PROVENANCE),
    SenseRecord("kora_bil.travel", "köra bil", "VERB", "travel in a car", PROVENANCE),
    SenseRecord("mejsla.demolition", "mejsla", "VERB", "break with chisel", PROVENANCE),
    SenseRecord("mus.animal", "mus", "NOUN", "small animal", PROVENANCE),
    SenseRecord("mus.device", "mus", "NOUN", "computer pointing device", PROVENANCE),
    SenseRecord("datormus.device", "datormus", "NOUN", "computer mouse", PROVENANCE),
    SenseRecord("gnagare.animal", "gnagare", "NOUN", "rodent class", PROVENANCE),
    SenseRecord("doktor.physician", "doktor", "NOUN", "medical doctor", PROVENANCE),
    SenseRecord("doktor.academic", "doktor", "NOUN", "academic title", PROVENANCE),
    SenseRecord("lakare.physician", "läkare", "NOUN", "medical practitioner", PROVENANCE),
    SenseRecord("forskare.academic", "forskare", "NOUN", "scientific researcher", PROVENANCE),
    SenseRecord("Tornet.proper", "Tornet", "PROPN", "proper entity name", PROVENANCE),
    SenseRecord("torn.common", "torn", "NOUN", "tower structure", PROVENANCE),
    SenseRecord("plockning.noun", "plockning", "NOUN", "process of picking", PROVENANCE),
    SenseRecord("plocka.verb", "plocka", "VERB", "to pick", PROVENANCE),
    SenseRecord("chain.a", "alfa", "NOUN", "fabricated A", PROVENANCE),
    SenseRecord("chain.b", "beta", "NOUN", "fabricated B", PROVENANCE),
    SenseRecord("chain.c", "gamma", "NOUN", "fabricated C", PROVENANCE),
)

FORMS = (
    SurfaceForm("bila", "bila.travel"),
    SurfaceForm("bilade", "bila.travel"),
    SurfaceForm("bila", "bila.demolition"),
    SurfaceForm("bilade", "bila.demolition"),
    SurfaceForm("köra bil", "kora_bil.travel"),
    SurfaceForm("körde bil", "kora_bil.travel"),
    SurfaceForm("mejsla", "mejsla.demolition"),
    SurfaceForm("mejslade", "mejsla.demolition"),
    SurfaceForm("mus", "mus.animal"),
    SurfaceForm("mus", "mus.device"),
    SurfaceForm("datormus", "datormus.device"),
    SurfaceForm("gnagare", "gnagare.animal"),
    SurfaceForm("doktor", "doktor.physician"),
    SurfaceForm("doktor", "doktor.academic"),
    SurfaceForm("läkare", "lakare.physician"),
    SurfaceForm("forskare", "forskare.academic"),
    SurfaceForm("Tornet", "Tornet.proper"),
    SurfaceForm("tornet", "torn.common"),
    SurfaceForm("plockning", "plockning.noun"),
    SurfaceForm("plocka", "plocka.verb"),
    SurfaceForm("alfa", "chain.a"),
    SurfaceForm("beta", "chain.b"),
    SurfaceForm("gamma", "chain.c"),
)

LINKS = (
    SenseRelation("bila.travel", "kora_bil.travel", "synonym", PROVENANCE),
    SenseRelation("bila.demolition", "mejsla.demolition", "synonym", PROVENANCE),
    SenseRelation("mus.device", "datormus.device", "synonym", PROVENANCE),
    SenseRelation("mus.animal", "gnagare.animal", "broader", PROVENANCE),
    SenseRelation("doktor.physician", "lakare.physician", "synonym", PROVENANCE),
    SenseRelation("doktor.academic", "forskare.academic", "related", PROVENANCE),
    SenseRelation("plockning.noun", "plocka.verb", "derivational", PROVENANCE),
    SenseRelation("chain.a", "chain.b", "synonym", PROVENANCE),
    SenseRelation("chain.b", "chain.c", "synonym", PROVENANCE),
)

EXPANSIONS = (
    ReviewedExpansion("bila.demolition", "mejsla.demolition", "bilade", "mejslade",
                      ("upp",), PROVENANCE),
    ReviewedExpansion("bila.travel", "kora_bil.travel", "bilade", "körde bil",
                      ("ner", "till"), PROVENANCE),
    ReviewedExpansion("bila.travel", "kora_bil.travel", "bilade", "körde bil",
                      ("upp", "till"), PROVENANCE),
    ReviewedExpansion("mus.device", "datormus.device", "mus", "datormus", (), PROVENANCE),
    ReviewedExpansion("doktor.physician", "lakare.physician", "doktor", "läkare",
                      (), PROVENANCE),
)


def build_toy() -> SenseLexicon:
    """Reusable authored fixture, not a normative Swedish lexical resource."""
    return SenseLexicon(RECORDS, FORMS, LINKS, EXPANSIONS)
