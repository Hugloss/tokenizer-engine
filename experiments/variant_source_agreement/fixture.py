"""Fresh fictitious classes and source-typed tokens, not independent gold."""
from dataclasses import dataclass
from tokenizer_engine.variant_retrieval import LexicalToken


@dataclass(frozen=True)
class Case:
    id: str
    domain: str
    label: str | None
    phenomenon: str
    tokens: tuple[LexicalToken, ...]


def literal(value):
    return LexicalToken(value, "literal")


def case(uid, domain, label, phenomenon, *tokens):
    return Case(uid, domain, label, phenomenon,
                tuple(LexicalToken(t, "word") if type(t) is str else t for t in tokens))


TRAIN = (
    case("A-T01", "activity", "horticulture", "train", "trädplantering", "växthusservice", "odling", "rådgivning"),
    case("A-T02", "activity", "horticulture", "train", "plantskola", "bevattning", "service", "rådgivning"),
    case("A-T03", "activity", "auto", "train", "bilverkstad", "hjul", "service", "reparation"),
    case("A-T04", "activity", "auto", "train", "motorservice", "däckbyte", "service", "rådgivning"),
    case("A-T05", "activity", "events", "train", "jul", "stjärnbild", "fest", "service"),
    case("A-T06", "activity", "events", "train", "scen", "evenemang", "service", "rådgivning"),
    case("A-T07", "activity", "health", "train", "sjukgymnastik", "värk", "behandling", "rådgivning"),
    case("A-T08", "activity", "health", "train", "rehabilitering", "klinik", "service", "rådgivning"),
    case("A-T09", "activity", "finance", "train", "börsmäklare", "redovisning", "service", "rådgivning"),
    case("A-T10", "activity", "finance", "train", "bokslut", "revision", "redovisning", "rådgivning"),
    case("P-T01", "parts", "valve", "train", "säkerhetsventil", "flöde", "service", literal("SV-17")),
    case("P-T02", "parts", "valve", "train", "tryckventil", "rör", "reservdel", literal("TV-20")),
    case("P-T03", "parts", "filter", "train", "oljefilter", "filterhus", "service", literal("OF-80")),
    case("P-T04", "parts", "filter", "train", "luftfilter", "kassett", "reservdel", literal("LF-81")),
    case("P-T05", "parts", "motor", "train", "elmotor", "rotor", "service", literal("EM-21")),
    case("P-T06", "parts", "motor", "train", "rotor", "kolborste", "reservdel", literal("EM-22")),
    case("P-T07", "parts", "capacitor", "train", "kondensator", "spänning", "service", literal("22mF")),
    case("P-T08", "parts", "capacitor", "train", "kondensator", "kretskort", "reservdel", literal("C-900")),
    case("P-T09", "parts", "bearing", "train", "däcklager", "kullager", "service", literal("DL-60")),
    case("P-T10", "parts", "bearing", "train", "nav", "rullager", "reservdel", literal("DL-61")),
)

EVALUATION = (
    case("A-E01", "activity", "horticulture", "context_variant", "waexthusservice", "rådgivning"),
    case("A-E02", "activity", "horticulture", "no_context_variant", "traedplantering"),
    case("A-E03", "activity", "auto", "context_variant", "daeckbyte", "service"),
    case("A-E04", "activity", "finance", "context_variant", "boersmaeklare", "rådgivning"),
    case("A-E05", "activity", "events", "context_variant", "sjärnbild", "fest"),
    case("A-E06", "activity", "health", "context_variant", "schukgymnastik", "behandling"),
    case("A-E07", "activity", "events", "ambiguous_alternative", "gjul", "fest"),
    case("A-E08", "activity", "auto", "ambiguous_alternative", "gjul", "reparation"),
    case("A-E09", "activity", None, "ambiguous_sound", "gjul", "rådgivning"),
    case("A-E10", "activity", "auto", "exact_homophone", "hjul", "service"),
    case("A-E11", "activity", "events", "exact_homophone", "jul", "service"),
    case("A-E12", "activity", None, "exact_conflict", "redovisning", "fest", "service"),
    case("A-E13", "activity", None, "weak_exact_conflict", "waexthusservice", "reparation"),
    case("A-E14", "activity", None, "weak_exact_conflict", "boersmaeklare", "odling"),
    case("A-E15", "activity", None, "weak_weak_conflict", "traedplantering", "daeckbyte", "service"),
    case("A-E16", "activity", "events", "answerable_noisy", "fest", "evenemang", "inte", "redovisning"),
    case("A-E17", "activity", "auto", "answerable_noisy", "bilverkstad", "reparation", "inte", "boersmaeklare"),
    case("A-E18", "activity", "health", "exact_context", "klinik", "behandling"),
    case("A-E19", "activity", None, "underspecified", "rådgivning"),
    case("A-E20", "activity", None, "unknown_word", "okändaktivitet"),
    case("P-E01", "parts", "valve", "context_variant", "saekerhetsventil", "service"),
    case("P-E02", "parts", "bearing", "context_variant", "daecklager", "service"),
    case("P-E03", "parts", "valve", "no_context_variant", "saekerhetsventil"),
    case("P-E04", "parts", "capacitor", "context_variant", "spanning", "service"),
    case("P-E05", "parts", "motor", "exact_context", "kolborste", "reservdel"),
    case("P-E06", "parts", "filter", "exact_context", "luftfilter", "reservdel"),
    case("P-E07", "parts", "valve", "exact_identifier", literal("SV-17")),
    case("P-E08", "parts", "capacitor", "exact_identifier", literal("22mF")),
    case("P-E09", "parts", None, "identifier_case_mismatch", literal("22MF")),
    case("P-E10", "parts", None, "unknown_identifier", literal("SV-18")),
    case("P-E11", "parts", None, "exact_conflict", "kondensator", literal("EM-21")),
    case("P-E12", "parts", None, "weak_exact_conflict", "saekerhetsventil", "oljefilter"),
    case("P-E13", "parts", None, "weak_exact_conflict", "daecklager", literal("SV-17")),
    case("P-E14", "parts", None, "weak_weak_conflict", "saekerhetsventil", "daecklager", "service"),
    case("P-E15", "parts", "filter", "answerable_noisy", "oljefilter", "filterhus", "inte", "saekerhetsventil"),
    case("P-E16", "parts", "capacitor", "answerable_noisy", "kondensator", "kretskort", "inte", "rotor"),
    case("P-E17", "parts", "bearing", "exact_identifier", literal("DL-61"), "nav"),
    case("P-E18", "parts", None, "protected_wordlike_id", literal("saekerhetsventil"), "service"),
    case("P-E19", "parts", None, "underspecified", "reservdel"),
    case("P-E20", "parts", None, "unknown_word", "okäntmaterial"),
)
