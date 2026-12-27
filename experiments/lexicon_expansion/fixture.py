"""Frozen authored lexicon for D2/D3. Invented terms only."""

LEXICON_TSV = """\
# source, target, kind, context, sense_id
bil\tauto\tsynonym
bil\tsmåbil\tnarrower
bil\thjul\trelated
bil\tmotorcykel\tantonym
hus\thuset\tsynonym
hus\tbyggnad\tbroader
hus\tstuga\tsynonym\tland
hus\tstuga\tsynonym\tcity
hem\thome\tsynonym
hem\thus\trelated
bok\tskrift\tsynonym
bok\thäfte\tnarrower
dörr\tport\tsynonym\t\tsense_door1
dörr\tgrind\trelated
gata\tstreet\tsynonym
väg\tstreet\tsynonym\ttransport
väg\tstig\tnarrower
skola\tschool\tsynonym
skola\tgymnasium\tnarrower
man\tperson\tsynonym
man\tkvinna\tantonym
bil\tauto\tsynonym
"""

# (term, context, sense_id, gold full expanded tuple, original first)
QUERIES = (
    ("bil", None, None, ("bil", "auto")),
    ("hem", None, None, ("hem", "home")),
    ("hus", "land", None, ("hus", "huset", "stuga")),
    ("hus", "city", None, ("hus", "huset", "stuga")),
    ("hus", None, None, ("hus", "huset")),
    ("dörr", None, "sense_door1", ("dörr", "port")),
    ("dörr", None, None, ("dörr",)),
    ("väg", "transport", None, ("väg", "street")),
    ("man", None, None, ("man", "person")),
    ("okänd", None, None, ("okänd",)),
)

# Supplementary ingestion example, outside the original ten queries.
PAIR_TSV = LEXICON_TSV + "ex\texempel\tabbreviation\n"
# Source, target, context, expected direct *eligible* assertion.
PAIR_AUDIT = (
    ("ex", "exempel", None, True),
    ("bok", "skrift", None, True),
    ("skola", "school", None, True),
    ("gata", "street", None, True),
    ("väg", "street", "land", False),
    ("exempel", "ex", None, False),
    ("hem", "hus", None, False),
    ("skola", "elev", None, False),
)
