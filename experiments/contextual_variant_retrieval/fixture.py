"""Fresh first-party authored activity/parts probes, not SNI or supplier gold."""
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
    case("A-T01", "activity", "garden", "train", "växthuset", "plantor", "service", "företag"),
    case("A-T02", "activity", "garden", "train", "trädgård", "försäljning", "service", "odling", "företag"),
    case("A-T03", "activity", "mechanical", "train", "verkstad", "verk", "hjul", "service", "fordon", "företag"),
    case("A-T04", "activity", "mechanical", "train", "reparation", "värmeväxlare", "reservdel", "motor", "företag"),
    case("A-T05", "activity", "accounting", "train", "bokföring", "redovisning", "löner", "service", "företag"),
    case("A-T06", "activity", "accounting", "train", "revision", "bokslut", "redovisning", "löner", "företag"),
    case("A-T07", "activity", "transport", "train", "åkeri", "lastbil", "frakt", "service", "företag"),
    case("A-T08", "activity", "transport", "train", "godstransport", "station", "frakt", "leveranser", "företag"),
    case("A-T09", "activity", "health", "train", "värk", "behandling", "service", "klinik", "företag"),
    case("A-T10", "activity", "health", "train", "rehabilitering", "vård", "behandling", "företag"),
    case("A-T11", "activity", "events", "train", "jul", "fest", "service", "arrangemang", "företag"),
    case("A-T12", "activity", "events", "train", "konferens", "arrangemang", "biljetter", "företag"),
    case("P-T01", "parts", "bearing", "train", "däcklager", "kullager", "service", literal("BR-104")),
    case("P-T02", "parts", "bearing", "train", "rullager", "nav", "reservdel", literal("BR-105")),
    case("P-T03", "parts", "pump", "train", "värmepump", "vattenrör", "service", literal("P-200")),
    case("P-T04", "parts", "pump", "train", "hydraulpump", "ventil", "reservdel", literal("P-201")),
    case("P-T05", "parts", "capacitor", "train", "kondensator", "spänning", "service", literal("10mF")),
    case("P-T06", "parts", "capacitor", "train", "kondensator", "kretskort", "reservdel", literal("C-300")),
    case("P-T07", "parts", "motor", "train", "elmotor", "rotor", "service", literal("10MF")),
    case("P-T08", "parts", "motor", "train", "elmotor", "borste", "reservdel", literal("M-400")),
)

EVALUATION = (
    case("A-E01", "activity", "garden", "context_variant", "W3xthuset", "service"),
    case("A-E02", "activity", "garden", "context_variant", "tradgard", "service"),
    case("A-E03", "activity", "garden", "context_variant", "foersaeljning", "service"),
    case("A-E04", "activity", "mechanical", "context_variant", "werkstad", "service"),
    case("A-E05", "activity", "mechanical", "context_variant", "waermevaexlare", "reservdel"),
    case("A-E06", "activity", "accounting", "context_variant", "bokfoering", "service"),
    case("A-E07", "activity", "accounting", "context_variant", "loener", "service"),
    case("A-E08", "activity", "transport", "context_variant", "aakeri", "service"),
    case("A-E09", "activity", "health", "context_variant", "wärk", "behandling"),
    case("A-E10", "activity", "mechanical", "exact_homophone", "hjul", "service"),
    case("A-E11", "activity", "events", "exact_homophone", "jul", "service"),
    case("A-E12", "activity", "mechanical", "exact_homophone", "verk", "service"),
    case("A-E13", "activity", "health", "exact_homophone", "värk", "service"),
    case("A-E14", "activity", None, "ambiguous_sound", "gjul", "service"),
    case("A-E15", "activity", None, "ambiguous_sound", "wärk", "service"),
    case("A-E16", "activity", "garden", "no_context_variant", "W3xthuset"),
    case("A-E17", "activity", "transport", "unsupported_variant", "stasjon", "service"),
    case("A-E18", "activity", None, "conflicting_context", "W3xthuset", "reparation"),
    case("A-E19", "activity", None, "underspecified", "service"),
    case("A-E20", "activity", None, "common_anchor", "företag"),
    case("A-E21", "activity", None, "ambiguous_sound", "gjul", "företag"),
    case("A-E22", "activity", "accounting", "exact_context", "revision", "redovisning"),
    case("A-E23", "activity", "transport", "exact_context", "frakt", "leveranser"),
    case("A-E24", "activity", None, "unknown_word", "okändbransch", "företag"),
    case("P-E01", "parts", "bearing", "context_variant", "daecklager", "service"),
    case("P-E02", "parts", "pump", "context_variant", "vaermepump", "service"),
    case("P-E03", "parts", "pump", "context_variant", "wattenroer", "service"),
    case("P-E04", "parts", "capacitor", "context_variant", "spanning", "service"),
    case("P-E05", "parts", "capacitor", "exact_context", "kondensator", "service"),
    case("P-E06", "parts", "capacitor", "exact_identifier", "kondensator", literal("10mF")),
    case("P-E07", "parts", "motor", "exact_identifier", literal("10MF")),
    case("P-E08", "parts", None, "identifier_case_mismatch", literal("10mf")),
    case("P-E09", "parts", "bearing", "exact_identifier", literal("BR-104")),
    case("P-E10", "parts", None, "identifier_near_miss", literal("BR-106")),
    case("P-E11", "parts", None, "conflicting_identifier", "kondensator", literal("10MF")),
    case("P-E12", "parts", "bearing", "exact_context", "rullager", "reservdel"),
    case("P-E13", "parts", "pump", "no_context_variant", "vaermepump"),
    case("P-E14", "parts", "pump", "unsupported_variant", "pump", "service"),
    case("P-E15", "parts", "capacitor", "exact_context", "kretskort", "reservdel"),
    case("P-E16", "parts", "pump", "exact_identifier", literal("P-200")),
    case("P-E17", "parts", None, "identifier_near_miss", literal("P-202")),
    case("P-E18", "parts", None, "protected_wordlike_id", literal("vaermepump"), "service"),
    case("P-E19", "parts", None, "underspecified", "reservdel"),
    case("P-E20", "parts", "motor", "exact_context", "elmotor", "rotor"),
    case("P-E21", "parts", None, "conflicting_context", "vaermepump", "kondensator"),
    case("P-E22", "parts", None, "unknown_word", "xylosulfat"),
)
