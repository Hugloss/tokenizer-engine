"""Non-promotable authored C7/C8 diagnostics using the shared receipt format."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import platform

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer

if __package__:
    from .morphology_eval import evaluate
    from .receipt import FORMAT, validate_receipt
else:
    from morphology_eval import evaluate
    from receipt import FORMAT, validate_receipt

PROTOCOL = "docs/MORPHOLOGY_EVALUATION_V1.md"


def _check_keys(value):
    # JSON serialization would silently turn numeric lexemes into strings.
    if isinstance(value, dict):
        for key, child in value.items():
            if type(key) is not str:
                raise TypeError("configuration keys must be strings")
            _check_keys(child)
    elif isinstance(value, (tuple, list)):
        for child in value:
            _check_keys(child)


def _encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def authored_receipt(cases, distinct_pairs, *, analyzer, baseline, candidate,
                     max_split_increase, commit, created_utc):
    """Build all three analyzers from the exact constructor settings hashed here."""
    if type(max_split_increase) not in (int, float) or not 0 <= max_split_increase <= 1:
        raise ValueError("expected a split increase limit between zero and one")
    cases = tuple(cases)
    pairs = tuple(distinct_pairs)
    cohort = _encode(dict(cases=[asdict(c) for c in cases], distinct_pairs=pairs))
    configs = {}
    for name, settings in (("analyzer", analyzer), ("baseline", baseline), ("candidate", candidate)):
        _check_keys(settings)
        configs[name] = _encode(settings)
    report = evaluate(cases, pairs,
                      analyzer=MorphologyAnalyzer(**json.loads(configs["analyzer"])),
                      baseline=CompoundTokenizer(**json.loads(configs["baseline"])),
                      candidate=CompoundTokenizer(**json.loads(configs["candidate"])))
    splits = report.pop("derivation_splits")
    delta = splits["delta"]
    passed = None if delta is None else delta <= max_split_increase
    status = "inconclusive" if passed is None else "scored" if passed else "negative_result"
    arms = {name: dict(config_sha256=sha256(raw).hexdigest(),
                       metrics=report if name == "analyzer" else splits[name])
            for name, raw in configs.items()}
    protocol = Path(__file__).resolve().parents[1] / PROTOCOL
    return validate_receipt(dict(
        format=FORMAT, experiment="morphology-v1", status=status,
        evidence_class="authored", promotion_eligible=False, created_utc=created_utc,
        protocol=dict(ref=PROTOCOL, sha256=sha256(protocol.read_bytes()).hexdigest()),
        code=dict(commit=commit, python=platform.python_version()),
        budget=dict(cores=2, threads=2, seeds=[], fitting=False),
        data=dict(cohort_sha256=sha256(cohort).hexdigest()), arms=arms,
        guard_metrics=dict(total=splits["total"], introduced=splits["introduced"],
                           removed=splits["removed"], delta=delta,
                           max_split_increase=max_split_increase, passed=passed)))
