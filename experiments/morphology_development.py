"""Nonconfirmatory C7/C8 diagnostic of authorized development proposals only."""
from dataclasses import dataclass
from .morphology_eval import evaluate
from .morphology_partition import Partition, propose_family_partition
from .morphology_source_cases import SourceCaseProposal, propose_source_cases
from .saol_citation_lexicon import CitationLexicon
from tokenizer_engine.compounds import CompoundTokenizer, CompoundAnalysis, CompoundPiece
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer

# Fixed before any authentic predictions. These are uniform relative
# weights, not corpus frequencies. No rules or parameters are fitted.
SEED = 20261230
HELDOUT_PERCENT = 20
UNIFORM_RELATIVE_WEIGHT = 10.0


@dataclass(frozen=True)
class DerivationVeto:
    """Experimental abstention only: no production change or gold-directed veto."""
    baseline: CompoundTokenizer
    analyzer: MorphologyAnalyzer

    def analyze(self, word, *, top_k=1):
        if top_k != 1:
            raise ValueError("development veto supports top-1 only")
        original = self.baseline.analyze(word, top_k=1)
        top = original[0]
        if top.word != word or not top.verify_round_trip():
            raise ValueError("baseline round trip failed")
        if len(top.pieces) > 1 and top.status in ("recognized", "partial"):
            evidence = self.analyzer.analyze(word)
            if (not evidence.ambiguous and not evidence.unknown
                    and evidence.relations[0].kind == "derivation"):
                return (CompoundAnalysis(
                    word, (CompoundPiece(word, None, 0, len(word), 0,
                                         len(word.encode("utf-8"))),),
                    self.baseline.unknown_score, "unknown"),)
        return original


def prepare_development(*, inflections, derivations, exposure_words):
    """Freeze a provisional partition before predictions; never score reserved families."""
    if not exposure_words:
        raise ValueError("explicit partial prior-exposure inventory required")
    partition = propose_family_partition(inflections=inflections, derivations=derivations,
                                        supplemental=None, exposure_words=exposure_words,
                                        seed=SEED, heldout_percent=HELDOUT_PERCENT)
    proposal = propose_source_cases(inflections=inflections, derivations=derivations)
    return partition, proposal


def development_report(*, partition, proposal, citation):
    if (type(citation) is not CitationLexicon or type(partition) is not Partition
            or type(proposal) is not SourceCaseProposal):
        raise ValueError("verified citation-only projection and source proposals required")
    frozen = partition.report()
    if (frozen["seed"] != SEED or frozen["heldout_percent"] != HELDOUT_PERCENT
            or frozen["source_pins"]["supplemental"] is not None
            or frozen["exposure_normalized_words"] == 0):
        raise ValueError("development partition differs from frozen protocol")
    analyzer = MorphologyAnalyzer(citation.entries)
    baseline = CompoundTokenizer({word: UNIFORM_RELATIVE_WEIGHT for word in citation.entries
                                  if 2 <= len(word) <= 128})
    candidate = DerivationVeto(baseline, analyzer)
    inf = proposal.proposed_cases(partition, arm="development", kind="inflection")
    der = proposal.proposed_cases(partition, arm="development", kind="derivation")
    # Separate calls avoid shared cross-task surfaces. Independent reviewed
    # distinct-lexeme pairs are still missing: never invent a zero-error rate.
    scores_c7 = evaluate(inf, (), analyzer=analyzer, baseline=baseline, candidate=candidate)
    scores_c8 = evaluate(der, (), analyzer=analyzer, baseline=baseline, candidate=candidate)
    return {
        "evidence_class": "source-development-diagnostic-v1",
        "heldout_scored": False, "holdout_verified": False, "exposure_inventory_complete": False,
        "distinct_pairs_reviewed": False, "training_performed": False, "promotion_authorized": False,
        "partition": frozen, "proposal_sha256": proposal.report()["proposal_sha256"],
        "citation": citation.report(),
        "protocol": {"seed": SEED, "reserved_percent": HELDOUT_PERCENT,
                     "compound_uniform_relative_weight": UNIFORM_RELATIVE_WEIGHT,
                     "compound_configuration": "defaults; unique-derivation veto on candidate only",
                     "explicit_paradigms": False, "scope": "development proposals only"},
        "c7": scores_c7["inflection"], "distinct_pairs": scores_c7["distinct_pairs"],
        "c8": scores_c8["derivation"], "derivation_splits": scores_c8["derivation_splits"],
        "known_base": {"c7": sum(c.base in citation.entries for c in inf),
                       "c8": sum(c.base in citation.entries for c in der)},
        "known_surface": {"c7": sum(c.surface in citation.entries for c in inf),
                          "c8": sum(c.surface in citation.entries for c in der)}
    }
