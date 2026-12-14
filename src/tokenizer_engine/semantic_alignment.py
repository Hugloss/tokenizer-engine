"""WSD011: source-bound, direct-only lexical meaning comparison.

A selected source-attested sense is a *caller-supplied hypothesis*, not a
trained-model guarantee. Comparison uses only reviewed WSD003 sense identities
and direct typed edges; it never infers transitive synonyms or edits source.
"""

from dataclasses import dataclass

from .sense_fusion import TextSpan
from .sense_lexicon import SenseLexicon, SenseRelation
from .sense_router import ContextDocument, RoutedDecision


@dataclass(frozen=True, slots=True)
class SenseAlignment:
    left_source_sha256: str
    right_source_sha256: str
    lexicon_sha256: str
    left_mention: TextSpan
    right_mention: TextSpan
    left_sense: str | None
    right_sense: str | None
    verdict: str  # equivalent | different | related_not_equivalent | abstain
    reason: str
    direct_edges: tuple[SenseRelation, ...]
    direction: str  # none | left_to_right | right_to_left | both

    @property
    def equivalent(self) -> bool:
        return self.verdict == "equivalent"

    @property
    def abstained(self) -> bool:
        return self.verdict == "abstain"


def compare_selected_senses(
    lexicon: SenseLexicon,
    left_document: ContextDocument,
    left_decision: RoutedDecision,
    right_document: ContextDocument,
    right_decision: RoutedDecision,
) -> SenseAlignment:
    """Compare two *already routed* word senses, without doing WSD inference.

    Only direct, reviewed synonym edges establish inter-lexeme equivalence.
    Distinct attested senses of a single lemma are different by identity.
    Non-synonym edges remain visible but are not interchangeable. Lack of
    lexical evidence is 'abstain', NOT proof of different meaning.
    """
    if not isinstance(lexicon, SenseLexicon):
        raise TypeError("expected an immutable WSD003 SenseLexicon")
    for doc, routed in ((left_document, left_decision),
                        (right_document, right_decision)):
        if not isinstance(doc, ContextDocument) or not isinstance(routed, RoutedDecision):
            raise TypeError("expected source document and routed sense decision")
        if routed.text_sha256 != doc.sha256:
            raise ValueError("routed decision belongs to a different source document")
        doc.require_mention(routed.decision.mention)

    left_mention = left_decision.decision.mention
    right_mention = right_decision.decision.mention
    first = left_decision.chosen_sense
    second = right_decision.chosen_sense
    edges: tuple[SenseRelation, ...] = ()
    direction = "none"

    def result(verdict: str, reason: str) -> SenseAlignment:
        return SenseAlignment(left_document.sha256, right_document.sha256,
                              lexicon.source_sha256, left_mention, right_mention,
                              first, second, verdict, reason, edges, direction)

    if first is None or second is None:
        return result("abstain", "unselected_sense")

    for sense_id, mention in ((first, left_mention), (second, right_mention)):
        if sense_id not in lexicon.sense_index or not any(
            x.sense_id == sense_id for x in lexicon.lookup(mention.surface)
        ):
            return result("abstain", "unattested_sense_or_surface")

    if first == second:
        return result("equivalent", "identical_attested_sense")

    forward = tuple(link for link in lexicon.relations(first)
                    if link.target_id == second)
    reverse = tuple(link for link in lexicon.relations(second)
                    if link.target_id == first)
    edges = tuple(sorted(forward + reverse, key=lambda x: (
        x.source_id, x.target_id, x.kind, x.provenance)))
    if forward and reverse:
        direction = "both"
    elif forward:
        direction = "left_to_right"
    elif reverse:
        direction = "right_to_left"

    kinds = {edge.kind for edge in edges}
    if "synonym" in kinds:
        if kinds != {"synonym"}:
            return result("abstain", "conflicting_direct_relation_kinds")
        return result("equivalent", "direct_reviewed_synonym")

    if edges:
        return result("related_not_equivalent", "direct_non_synonym_relation")

    if lexicon.sense_index[first].lemma == lexicon.sense_index[second].lemma:
        return result("different", "distinct_attested_senses_of_same_lemma")

    return result("abstain", "no_direct_reviewed_equivalence")
