"""Optional immutable EXP050 cohort snapshot, without historical source changes.

RootComponentPlan is frozen but contains an EXP008 SplitAudit whose cohort and
formation-count dictionaries can still be mutated. This companion factory
creates an independent nested immutable *copy* after certifying once.
The returned audit remains compatible with original EXP008 training gates.

FrozenEvidenceMap prevents ordinary accidental mutation, not adversarial
direct dict base-method calls or provenance forgery by hostile Python code.
"""
from dataclasses import dataclass, replace

from experiments.real_swedish.preflight import (
    AuditedWord, BUCKETS, ReviewedAlias, ReviewedWord, SplitAudit,
)
from experiments.root_component_split.component_split import (
    RootComponentEvidence, certify_connected_components,
)


class FrozenEvidenceMap(dict):
    """JSON-, dataclasses.asdict- and pickle-friendly immutable mapping.

    A dict subclass preserves existing EXP008's dictionary contract and
    equality. Immutable source tuples and nested maps are constructed by
    the factory. This is accidental-mutation resistance, NOT an
    authenticated or cryptographically sealed Python object.
    """
    __slots__ = ()

    def __init__(self, *args, **kwargs):
        # The base dict constructor copies the supplied items directly;
        # ordinary external writes are rejected by the methods below.
        dict.__init__(self, *args, **kwargs)

    def _deny_mutation(self, *args, **kwargs):
        raise TypeError("certified cohort evidence is frozen")

    __setitem__ = _deny_mutation
    __delitem__ = _deny_mutation
    clear = _deny_mutation
    pop = _deny_mutation
    popitem = _deny_mutation
    setdefault = _deny_mutation
    update = _deny_mutation

    def __ior__(self, other):
        self._deny_mutation()

    def __reduce__(self):
        # Reconstruct through the base dictionary constructor so pickle
        # never attempts to populate a frozen object with item writes.
        return (type(self), (dict(self),))


@dataclass(frozen=True)
class FrozenRootComponentPlan:
    """Immutable original EXP050 evidence with a frozen compatible SplitAudit."""

    audit: SplitAudit
    components: tuple[RootComponentEvidence, ...]
    eligible_surfaces: int
    excluded_original_rows: int
    largest_component_words: int
    largest_component_fraction: float
    giant_component_warning: bool
    cohort_root_counts: tuple[tuple[str, int], ...]

    def __post_init__(self):
        if (type(self.audit) is not SplitAudit
                or type(self.audit.cohorts) is not FrozenEvidenceMap
                or type(self.audit.cohort_formation_counts) is not FrozenEvidenceMap):
            raise TypeError("a frozen root plan requires a frozen SplitAudit")
        if set(self.audit.cohorts) != set(BUCKETS):
            raise ValueError("incomplete frozen cohort inventory")
        if set(self.audit.cohort_formation_counts) != set(BUCKETS):
            raise ValueError("incomplete frozen formation counts")
        for cohort in BUCKETS:
            if type(self.audit.cohorts[cohort]) is not tuple:
                raise TypeError("frozen cohort words must remain tuples")
            if type(self.audit.cohort_formation_counts[cohort]) is not FrozenEvidenceMap:
                raise TypeError("nested formation counts must be frozen")

    @property
    def retained_surfaces(self) -> int:
        return sum(len(rows) for rows in self.audit.cohorts.values())

    @property
    def component_count(self) -> int:
        return len(self.components)


def prepare_frozen_root_component_plan(
    words: tuple[ReviewedWord, ...],
    aliases: tuple[ReviewedAlias, ...] = (),
    *,
    min_compounds: int = 50,
    min_controls: int = 50,
) -> FrozenRootComponentPlan:
    """Certify once and expose a safely reusable immutable cohort snapshot.

    Exactly one call to the original source-neutral EXP050 certifier.
    The original RootComponentPlan and SplitAudit implementation and
    measured source bytes remain unchanged; this method returns a new
    immutable view rather than modifying the caller's dictionaries.
    """
    plan = certify_connected_components(
        words, aliases, min_compounds=min_compounds,
        min_controls=min_controls,
    )
    audit = replace(
        plan.audit,
        cohorts=FrozenEvidenceMap({
            cohort: tuple(plan.audit.cohorts[cohort]) for cohort in BUCKETS
        }),
        cohort_formation_counts=FrozenEvidenceMap({
            cohort: FrozenEvidenceMap(
                dict(plan.audit.cohort_formation_counts[cohort])
            ) for cohort in BUCKETS
        }),
    )
    return FrozenRootComponentPlan(
        audit=audit,
        components=plan.components,
        eligible_surfaces=plan.eligible_surfaces,
        excluded_original_rows=plan.excluded_original_rows,
        largest_component_words=plan.largest_component_words,
        largest_component_fraction=plan.largest_component_fraction,
        giant_component_warning=plan.giant_component_warning,
        cohort_root_counts=plan.cohort_root_counts,
    )
