"""Offline authored controls for the G1 sense-ID receipt, without a data loader."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import platform

from tokenizer_engine.contract import fingerprint_config
from tokenizer_engine.sense_id_eval import evaluate_sense_ids, same_different_agreement

if __package__:
    from .receipt import FORMAT, validate_receipt
else:
    from receipt import FORMAT, validate_receipt

PROTOCOL = "docs/SENSE_ID_RECEIPT_V1.md"


def _digest(obj):
    return sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def authored_receipt(cases, inventory, predict, *, configuration, commit, created_utc):
    """Emit a non-promotable diagnostic. Keep even pseudonymous outputs private by default."""
    cases = tuple(cases)
    if any(isinstance(v, (str, bytes)) for v in inventory.values()):
        raise ValueError("sense inventory must contain ID collections")
    allowed = {surface: sorted(set(values)) for surface, values in inventory.items()}
    config = fingerprint_config(configuration)
    cohort = _digest([[c.text, c.surface, c.gold] for c in cases])
    labels = sorted({sense for values in allowed.values() for sense in values})
    codes = {label: n for n, label in enumerate(labels)}
    report = evaluate_sense_ids(cases, predict, inventory=allowed)
    rows, pairs = [], []
    for out in report.outcomes:
        case, m = cases[out.case_index], out.occurrence
        pred = out.prediction
        if not out.abstained and pred.score is None:
            raise ValueError("a complete curve requires scores on answered rows")
        if m.index % 2:
            prev = report.outcomes[len(rows) - 1]
            pairs.append(((prev.gold, prev.prediction.sense_id), (out.gold, pred.sense_id)))
        rows.append(dict(case=out.case_index, index=m.index, surface=_digest(case.surface),
                         span=_digest([case.text, m.start, m.end]), gold=codes[out.gold],
                         prediction=codes.get(pred.sense_id), score=pred.score))
    if len({r["span"] for r in rows}) != len(rows):
        raise ValueError("repeated occurrence")
    metrics = dict(total=report.total, answered=report.answered, accuracy=report.accuracy,
                   interval=list(report.accuracy_interval), coverage=report.coverage,
                   covered_accuracy=report.covered_accuracy,
                   curve=[asdict(p) for p in report.curve or ()],
                   per_sense={str(codes[k]): v for k, v in report.per_sense_accuracy.items()},
                   top_pair={_digest(k): {f"{codes[a]}/{codes[b]}": n
                                         for (a, b), n in v.items()}
                             for k, v in report.top_pair_confusion.items()},
                   pairs=asdict(same_different_agreement(pairs)) if pairs else None)
    root = Path(__file__).resolve().parents[1]
    return validate_receipt(dict(
        format=FORMAT, experiment="sense-id-v1", status="scored", evidence_class="authored",
        promotion_eligible=False, created_utc=created_utc,
        protocol=dict(ref=PROTOCOL, sha256=sha256((root / PROTOCOL).read_bytes()).hexdigest()),
        code=dict(commit=commit, python=platform.python_version()),
        budget=dict(cores=2, threads=2, seeds=[], fitting=False),
        data=dict(cohort_sha256=cohort, inventory_sha256=_digest(allowed),
                  inventory={_digest(k): [codes[v] for v in vs] for k, vs in allowed.items()}),
        arms=dict(producer=dict(config_sha256=config, scoring="exact-sense-id", rows=rows,
                                metrics=metrics)),
        guard_metrics=dict(abstentions=report.total-report.answered, inventory_checked=True)))
