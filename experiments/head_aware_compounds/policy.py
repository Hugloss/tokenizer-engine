"""Experimental, head-aware exception to an ending-only compound veto."""
from dataclasses import dataclass

from experiments.compound_editorial_qualification import GuardedCompound, _SUFFIX_OUTPUT
from experiments.compoundpiece_qualification import CONFIGS
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer


@dataclass(frozen=True)
class HeadAwareGuard:
    guard: GuardedCompound
    min_head_stem: int = 3

    def analyze(self, word, *, top_k=1):
        if top_k != 1:
            raise ValueError("experimental top-1 policy only")
        original = self.guard.compound.analyze(word)[0]
        if not original.is_compound:
            return (original,)
        head = original.pieces[-1]
        entries = self.guard.entries
        whole_pos, head_pos = entries.get(word), entries.get(head.surface)
        # Exact lexical heads only; never excuse a suffix across a boundary,
        # an altered head, an unknown head, or a head with incompatible POS.
        endings = tuple(s for s, outputs in _SUFFIX_OUTPUT.items()
                        if len(s) >= self.guard.min_suffix and len(word) > len(s)
                        and word.endswith(s) and (whole_pos is None or whole_pos in outputs))
        if (endings and head.surface == head.lexeme and not head.edit and not head.linker
                and head_pos is not None
                and (whole_pos is None or whole_pos == head_pos)
                and all(head.surface.endswith(s) and len(head.surface) - len(s) >= self.min_head_stem
                        and head_pos in _SUFFIX_OUTPUT[s] for s in endings)
                and self.guard.morphology.analyze_derivation(word).unknown
                and not any(r.kind == "inflection" for r in
                            self.guard.morphology.analyze_inflection(word).relations)):
            return (original,)
        return self.guard.analyze(word)


# Fixed variants, including a partition-only ablation. No heldout measurements.
ARMS = {
    "guarded_conservative": ("conservative", 3, 0),
    "guarded_two_part": ("conservative", 2, 0),
    "head_aware_three_part": ("conservative", 3, 3),
    "head_aware_two_part": ("conservative", 2, 3),
    "head_aware_cautious": ("cautious_edits", 3, 3),
}


def candidate(entries, name):
    profile, max_parts, stem = ARMS[name]
    config = {**CONFIGS[profile], "max_parts": max_parts}
    minimum = config["min_lexeme_length"]
    compound = CompoundTokenizer({w: 10.0 for w in entries if minimum <= len(w) <= 128},
                                 **config)
    morph = MorphologyAnalyzer(entries, rule_profile="productive")
    guard = GuardedCompound(compound, morph, entries, 3, True)
    return (HeadAwareGuard(guard, stem) if stem else guard), morph
