"""Independent EXP006 receipt auditor; does not import fitted model or sklearn."""

from collections import Counter
from dataclasses import asdict
import hashlib
import json
import lzma
import math
from pathlib import Path

from fixture import make_splits

ROOT = Path(__file__).parent
SOURCE_COMMIT = '3190708ba22062102f8b258a4784ee5f54c12419'
ARCHIVE_SHA256 = 'a68fa68f8166492eeaf6fb09834a87869182b3989adf7b1ecb5fae3ba191b0fc'
RECEIPT_SHA256 = '44b3887877750b577d9c78ecf8577353a0b09e07e9e9d6d72d1ecb47da8e70c0'
SOURCE_SHA256 = {
    'benchmark.py': '4f6506886814f1099c37629ccd9f7e227510672d254fbccb3fc317a3bfd7dfac',
    'fixture.py': '433354eb9f0921bc0d01d07ab8868c0afd80391509d275d5d42765ca630ba5b4',
}
ARMS = {'ends', 'all', 'global', 'char_tfidf', 'all_shuffled'}
SIZES = {'train': 432, 'validation': 144, 'test': 144}


def verify_document(receipt: dict) -> dict:
    """Check claim consistency; archive integrity is handled separately."""
    if (receipt.get('experiment') != '006' or receipt.get('synthetic_only') is not True
            or receipt.get('source_commit') != SOURCE_COMMIT):
        raise ValueError('wrong source identity')
    if receipt.get('source_sha256') != SOURCE_SHA256 or receipt.get('sizes') != SIZES:
        raise ValueError('source hashes or split sizes differ')
    if len(receipt.get('cpu_affinity', [])) != 2 or receipt.get('blas_thread_limit') != 2:
        raise ValueError('two-core policy mismatch')
    if abs(receipt.get('chance_accuracy', -1) - 1/3) > 1e-14:
        raise ValueError('chance claim incorrect')
    if abs(receipt.get('uniform_log_loss', -1) - math.log(3)) > 1e-14:
        raise ValueError('uniform-loss claim incorrect')
    runs = receipt.get('runs', [])
    if not isinstance(runs, list) or len(runs) != 5:
        raise ValueError('incomplete fit grid')
    if Counter(r.get('arm') for r in runs) != Counter({arm: 1 for arm in ARMS}):
        raise ValueError('duplicate or missing arm')
    for r in runs:
        if r['converged'] is not True or not math.isfinite(r['fit_seconds']) or r['fit_seconds'] < 0:
            raise ValueError('fit status invalid')
        if r['training_labels_shuffled'] != (r['arm'] == 'all_shuffled'):
            raise ValueError('negative-control identity inconsistent')
        if r['arm'] != 'char_tfidf' and (r['feature_dimension'] != 1024 or r['logistic_coefficients'] != 3075):
            raise ValueError('shared-head capacity mismatch')
        required = set(SIZES) | ({'test_shift_one', 'test_shift_cue'} if r['arm'] == 'all' else set())
        if set(r['metrics']) != required:
            raise ValueError('missing or unexpected holdout cohort')
        for cohort, scored in r['metrics'].items():
            expected_n = SIZES['test'] if cohort.startswith('test_shift') else SIZES[cohort]
            total, cells = scored['total'], scored['by_count']
            if set(cells) != {'3', '4'}:
                raise ValueError('missing component-count metric')
            for k, cell in [('all', total), *cells.items()]:
                n = expected_n if k == 'all' else expected_n // 2
                correct = cell['correct']
                if cell['n'] != n or type(correct) is not int or not 0 <= correct <= n:
                    raise ValueError('invalid metric denominator')
                if (not math.isfinite(cell['accuracy']) or not math.isfinite(cell['log_loss'])
                        or cell['log_loss'] < 0 or abs(cell['accuracy'] - correct/n) > 1e-12):
                    raise ValueError('accuracy/loss inconsistency')
            if total['correct'] != sum(c['correct'] for c in cells.values()):
                raise ValueError('component counts do not reconcile')
            if abs(total['log_loss'] - sum(c['n']*c['log_loss'] for c in cells.values())/expected_n) > 1e-10:
                raise ValueError('component losses do not reconcile')
    return {r['arm']: r['metrics']['test']['total'] for r in runs}


def audit(archive: Path = ROOT / 'receipt_006.json.xz') -> dict:
    archive_bytes = archive.read_bytes()
    if hashlib.sha256(archive_bytes).hexdigest() != ARCHIVE_SHA256:
        raise ValueError('archive SHA-256 mismatch')
    raw = lzma.decompress(archive_bytes)
    if hashlib.sha256(raw).hexdigest() != RECEIPT_SHA256:
        raise ValueError('raw receipt SHA-256 mismatch')
    doc = json.loads(raw, parse_constant=lambda value: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
    for name, fingerprint in SOURCE_SHA256.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != fingerprint:
            raise ValueError('frozen source has changed')
    splits = make_splits()
    fixture_hash = hashlib.sha256(json.dumps(
        {k: [asdict(r) for r in v] for k, v in splits.items()},
        sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    if fixture_hash != doc['fixture_sha256']:
        raise ValueError('fixture regeneration mismatch')
    return verify_document(doc)


if __name__ == '__main__':
    print(json.dumps(audit(), sort_keys=True, indent=2))
