"""Conservative private lookup projection of an independently admitted SALDO LMF.

This is a dictionary lookup, not a trained lexicon, sense inventory or gold
benchmark. Caller owns the release pin, original receipt, purpose and query
normalization policy. The returned native analyzer MUST be queried only at
accepted_surfaces; its general fallback rules are not publisher evidence.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import re
import unicodedata
import xml.etree.ElementTree as ET

from .morphology_analysis import MorphologyAnalyzer

MAX_QUERIES = 250_000
MAX_FORM_LENGTH = 256
POS = {"nn": "noun", "vb": "verb", "av": "adjective", "ab": "adverb"}
NONSTANDALONE = frozenset({"ci", "cm", "sms", "c"})
COMPONENT = re.compile(r"(?:^|\s)\d+:\d+-\d+(?:\s|$)")
# Keep exact grammatical evidence without interpreting s-form as passive.
TAGS = {
    "sg": ("number", "singular"), "pl": ("number", "plural"),
    "def": ("definiteness", "definite"), "indef": ("definiteness", "indefinite"),
    "nom": ("case", "nominative"), "gen": ("case", "genitive"),
    "u": ("gender", "common"), "n": ("gender", "neuter"),
    "masc": ("gender", "masculine"), "no_masc": ("gender", "nonmasculine"),
    "pos": ("degree", "positive"), "komp": ("degree", "comparative"),
    "super": ("degree", "superlative"),
    "inf": ("mood", "infinitive"), "sup": ("mood", "supine"),
    "imper": ("mood", "imperative"), "ind": ("mood", "indicative"),
    "subj": ("mood", "subjunctive"), "pres": ("tense", "present"),
    "pret": ("tense", "past"), "aktiv": ("voice", "active"),
    "s-form": ("voice", "s-form"),
}


def _key(value):
    if type(value) is not str:
        raise ValueError("SALDO written form missing")
    value = unicodedata.normalize("NFKC", value).casefold()
    return value if value.isalpha() and len(value) <= MAX_FORM_LENGTH else None


def _feats(node, *, ignore_inherent=False):
    if node is None:
        raise ValueError("SALDO lexical representation missing")
    result = {}
    for feat in node.findall("feat"):
        att, val = feat.get("att"), feat.get("val")
        # SALDO FormRepresentation may repeat the optional inherent
        # attribute (e.g. multiple grammatical properties). It does not
        # participate in citation/POS/lemgram identity or WordForm msd.
        if ignore_inherent and att == "inherent":
            if val is None:
                raise ValueError("SALDO optional inherent value missing")
            continue
        if not att or val is None or att in result:
            raise ValueError("SALDO lexical features must be unique nonempty values")
        result[att] = val
    return result


def _grammatical_features(msd):
    if msd in NONSTANDALONE or COMPONENT.search(msd):
        return None
    # Participle tags do not establish that the isolated word is not a
    # lexicalized adjective; leave them unsupported in this strict projection.
    features = {}
    for tag in msd.split():
        mapped = TAGS.get(tag)
        if mapped is None or mapped[0] in features:
            return None
        features[mapped[0]] = mapped[1]
    return tuple(sorted(features.items())) if features else None


@dataclass(frozen=True, repr=False)
class SaldoLookup:
    analyzer: MorphologyAnalyzer = field(repr=False)
    accepted_surfaces: frozenset[str] = field(repr=False)
    excluded_surfaces: frozenset[str] = field(repr=False)
    diagnostics: dict = field(repr=False)


def project_saldo_c7(stream, targets: frozenset[str], *, expected_entries=128036,
                     source_attested=False):
    """Scan all lexical identities, retaining only queried standalone readings.

    Globally ambiguous citation forms (even same POS) cannot be represented by
    the current citation->POS analyzer. Multiple grammatical readings within
    one exact entry do not imply a competing lexeme; keep one deterministic
    mapped feature tuple only for the identity comparison. Compound-only
    variants and multiword component slots are never standalone readings.
    Unsupported POS/tag/lemma readings cannot silently make another entry unique.
    No lookup of semantic senses is implied; retain only aggregate diagnostics.
    """
    if source_attested is not True:
        raise ValueError("reviewed private LMF source attestation required")
    if (type(targets) is not frozenset or not 0 < len(targets) <= MAX_QUERIES
            or any(type(w) is not str or _key(w) != w for w in targets)):
        raise ValueError("bounded normalized alphabetic lookup words required")
    if type(expected_entries) is not int or not 0 < expected_entries <= 128036:
        raise ValueError("invalid bounded SALDO entry count")
    # First enumerate every normalized citation and identity. Second scan
    # every standalone reading of every citation plus requested surfaces.
    # This makes base ambiguity independent of whether a caller happened to
    # query that base in another split (no validation-fitted lexicon).
    entries = 0
    lemgrams = set()
    lemma_counts = Counter()
    stream.seek(0)
    for _, entry in ET.iterparse(stream, events=("end",)):
        if entry.tag != "LexicalEntry":
            continue
        entries += 1
        if entries > expected_entries:
            raise ValueError("SALDO entry count exceeds reviewed release")
        lemma_feat = _feats(entry.find("Lemma/FormRepresentation"), ignore_inherent=True)
        if not {"lemgram", "writtenForm", "partOfSpeech"} <= lemma_feat.keys():
            raise ValueError("SALDO lemma fields absent")
        identity = lemma_feat["lemgram"]
        if not identity or identity in lemgrams:
            raise ValueError("SALDO lexical identity repeated or absent")
        lemgrams.add(identity)
        lemma = _key(lemma_feat["writtenForm"])
        if lemma is not None:
            lemma_counts[lemma] += 1
        entry.clear()
    if entries != expected_entries:
        raise ValueError("SALDO entry count differs from reviewed release")
    observed = targets | lemma_counts.keys()
    stream.seek(0)
    readings = defaultdict(list)
    nonstandalone = set()
    second_ids = set()
    for _, entry in ET.iterparse(stream, events=("end",)):
        if entry.tag != "LexicalEntry":
            continue
        lemma_feat = _feats(entry.find("Lemma/FormRepresentation"), ignore_inherent=True)
        identity = lemma_feat["lemgram"]
        if identity not in lemgrams or identity in second_ids:
            raise ValueError("SALDO identity differs between passes")
        second_ids.add(identity)
        lemma = _key(lemma_feat["writtenForm"])
        pos = POS.get(lemma_feat["partOfSpeech"])
        candidates = {}
        if lemma in observed:
            candidates[lemma] = {()}
        for wf in entry.findall("WordForm"):
            feat = _feats(wf)
            if set(feat) != {"writtenForm", "msd"}:
                raise ValueError("SALDO word form schema differs")
            surface = _key(feat["writtenForm"])
            if surface not in observed:
                continue
            msd = feat["msd"]
            if msd in NONSTANDALONE or COMPONENT.search(msd):
                nonstandalone.add(surface)
                continue
            variants = candidates.setdefault(surface, set())
            if surface == lemma:
                variants.add(())
            else:
                mapped = _grammatical_features(msd)
                if mapped is not None:
                    variants.add(mapped)
        for surface, variants in candidates.items():
            readings[surface].append((lemma, pos, min(variants) if variants else None))
        entry.clear()
    if second_ids != lemgrams:
        raise ValueError("SALDO identity differs between passes")
    lexicon = {}
    paradigms = defaultdict(dict)
    accepted = set()
    excluded = set()
    counts = Counter()
    for surface in sorted(targets):
        candidates = readings.get(surface, ())
        if not candidates:
            reason = "nonstandalone_only" if surface in nonstandalone else "unattested"
        elif len(candidates) != 1:
            reason = "competing_entries"
        else:
            lemma, pos, features = candidates[0]
            if (lemma is None or lemma_counts[lemma] != 1 or pos is None
                    or len(readings[lemma]) != 1):
                reason = "ambiguous_or_unsupported_base"
            elif features is None:
                reason = "unsupported_grammatical_tag"
            else:
                reason = "accepted_citation" if surface == lemma else "accepted_inflection"
                accepted.add(surface)
                lexicon[lemma] = pos
                if surface != lemma:
                    paradigms[lemma][surface] = features
        counts[reason] += 1
        if reason not in ("unattested", "accepted_citation", "accepted_inflection"):
            excluded.add(surface)
    if not lexicon:
        raise ValueError("SALDO projection has no admitted lexical identity")
    analyzer = MorphologyAnalyzer(lexicon, dict(paradigms))
    return SaldoLookup(analyzer, frozenset(accepted), frozenset(excluded),
        {"expected_entries": expected_entries, "entries": entries,
         "query_surface_n": len(targets), "query_dispositions": dict(counts),
         "accepted_unique_base_n": len(lexicon), "semantic_senses_reviewed": False})
