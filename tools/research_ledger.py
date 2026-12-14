"""Read-only tokenizer research provenance navigator (not a dataset catalog).

Study identity is the *directory*, not a reused EXP number. No training,
network access, private corpus loading, or implicit import of model modules.
"""

from argparse import ArgumentParser
from dataclasses import asdict, dataclass
from collections import defaultdict
import json
from pathlib import Path
import re
from typing import Any

# Existing experiments may have their focused tests in the package-level suite.
# Explicit mapping, not a heuristic claim that similarly named tests cover an experiment.
PACKAGE_TEST_FALLBACK = {
    'compound_snapshots': 'tests/test_compound_snapshot.py',
}

PROTOCOL = re.compile(r'^PROTOCOL_(\d{3}|WSD\d{3})\.md
RESULT = re.compile(r'^RESULTS_(\d{3}|WSD\d{3})\.md
STUDY = re.compile(r'^experiments/[a-z][a-z0-9_]*$')
ASSESSMENTS = frozenset({
    'negative_synthetic', 'positive_component_synthetic', 'mixed_synthetic',
    'tradeoff_synthetic', 'mathematical_control', 'source_preflight_only',
    'provisional_synthetic',
})


@dataclass(frozen=True)
class StudyRecord:
    key: str                         # Canonical directory path; never just EXP number
    study_id: str  # EXP### or WSD###; directory remains the stable identity
    protocol: str | None
    result: str | None
    verification: tuple[str, ...]
    receipts: tuple[str, ...]
    tests: tuple[str, ...]
    auditors: tuple[str, ...]
    derived_status: str
    evidence_gaps: tuple[str, ...]


def _files_in(study_dir: Path, root: Path) -> tuple[str, ...]:
    if study_dir.is_symlink():
        raise ValueError(f'symlinked study directory forbidden: {study_dir.name}')
    output: list[str] = []
    for candidate in sorted(study_dir.rglob('*')):
        if candidate.is_symlink():
            raise ValueError(f'symlinked research path forbidden: {candidate.name}')
        if candidate.is_file():
            output.append(candidate.relative_to(root).as_posix())
    return tuple(output)


def scan_experiments(repo: Path) -> tuple[StudyRecord, ...]:
    """Derive local evidence locations; do not infer performance from filenames."""
    if not isinstance(repo, Path):
        raise TypeError('repository root must be a pathlib.Path')
    base = repo.resolve(strict=True)
    exp_root = base / 'experiments'
    if not exp_root.is_dir() or exp_root.is_symlink():
        raise ValueError('experiments directory must be an ordinary local directory')
    records = []
    for study_dir in sorted(exp_root.iterdir()):
        if study_dir.is_symlink():
            raise ValueError('symlinked experiment directory forbidden')
        if not study_dir.is_dir():
            continue
        key = study_dir.relative_to(base).as_posix()
        if not STUDY.fullmatch(key):
            raise ValueError('noncanonical experiment directory name')
        files = _files_in(study_dir, base)
        top_level = tuple(p for p in files if Path(p).parent.as_posix() == key)
        protocols = tuple(p for p in top_level if PROTOCOL.fullmatch(Path(p).name))
        if len(protocols) != 1:
            raise ValueError(f'{key}: expected one numbered frozen protocol')
        suffix = PROTOCOL.fullmatch(Path(protocols[0]).name).group(1)
        study_id = f'EXP{suffix}' if suffix.isdigit() else suffix
        results = tuple(p for p in top_level if RESULT.fullmatch(Path(p).name))
        if len(results) > 1 or (results and RESULT.fullmatch(Path(results[0]).name).group(1) != suffix):
            raise ValueError(f'{key}: mismatched or multiple result identities')
        verification = tuple(p for p in files if Path(p).name.lower().startswith('verification_')
                             and p.endswith('.json'))
        receipts = tuple(p for p in files if Path(p).name.startswith('receipt_')
                         and (p.endswith('.xz') or p.endswith('.json')))
        tests = tuple(p for p in files if Path(p).name.startswith('test_') and p.endswith('.py'))
        package_suite = PACKAGE_TEST_FALLBACK.get(study_dir.name)
        if package_suite:
            target = base / package_suite
            if target.is_symlink():
                raise ValueError(f'{key}: symlinked public package test')
            if target.is_file():
                tests += (package_suite,)
        auditors = tuple(p for p in files if Path(p).name in ('audit.py', 'summarize.py'))
        gaps = []
        status = 'documented_experiment' if results else 'protocol_preflight_only'
        if results and not receipts:
            gaps.append('original_receipt_not_committed')
        if results and not verification:
            gaps.append('verification_record_not_found')
        if not tests:
            gaps.append('no_experiment_tests_found')
        records.append(StudyRecord(key, study_id, protocols[0], results[0] if results else None,
                                   verification, receipts, tests, auditors, status, tuple(gaps)))
    return tuple(records)


def numeric_collisions(studies: tuple[StudyRecord, ...]) -> dict[str, tuple[str, ...]]:
    """Report historical EXP label collisions without rewriting immutable IDs."""
    groups: dict[str, list[str]] = defaultdict(list)
    for study in studies:
        if study.study_id.startswith('EXP'):
            groups[study.study_id[3:]].append(study.key)
    return {number: tuple(sorted(paths)) for number, paths in sorted(groups.items())
            if len(paths) > 1}


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate JSON key in research review')
        obj[key] = value
    return obj


def read_review(path: Path) -> dict[str, dict[str, Any]]:
    """Curated interpretation only: no dataset bytes and no duplicated metrics."""
    raw = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_no_duplicate_keys)
    if type(raw) is not dict or set(raw) != {'schema_version', 'studies'} or raw['schema_version'] != 1:
        raise ValueError('unsupported research-review schema')
    if type(raw['studies']) is not dict:
        raise ValueError('studies must be a mapping keyed by canonical directory')
    for key, value in raw['studies'].items():
        if not STUDY.fullmatch(key):
            raise ValueError('noncanonical research-review key')
        if type(value) is not dict or set(value) != {'assessment', 'evidence', 'takeaway', 'limitation', 'model_promoted'}:
            raise ValueError(f'{key}: incomplete review record')
        if type(value['assessment']) is not str or value['assessment'] not in ASSESSMENTS:
            raise ValueError(f'{key}: unsupported assessment')
        if value['model_promoted'] is not False:
            raise ValueError(f'{key}: cannot silently promote a model from research summaries')
        if type(value['takeaway']) is not str or not value['takeaway'].strip():
            raise ValueError(f'{key}: missing scientific takeaway')
        if type(value['limitation']) is not str or not value['limitation'].strip():
            raise ValueError(f'{key}: missing important limitation')
        evidence = value['evidence']
        if type(evidence) is not str or not evidence.startswith(key + '/'):
            raise ValueError(f'{key}: evidence must be contained in study directory')
        if any(part in ('', '.', '..') for part in Path(evidence).parts):
            raise ValueError(f'{key}: unsafe evidence path')
        if not evidence.endswith('.md'):
            raise ValueError(f'{key}: evidence must be a reviewable Markdown report')
    return raw['studies']


def inventory(repo: Path, review_file: Path | None = None) -> dict[str, Any]:
    """Stable JSON-ready source-derived inventory; missing review is visible."""
    studies = scan_experiments(repo)
    root = repo.resolve(strict=True)
    file = review_file if review_file is not None else root / 'docs' / 'RESEARCH_REVIEW.json'
    review = read_review(file)
    known = {study.key: study for study in studies}
    unknown = tuple(sorted(set(review) - set(known)))
    if unknown:
        raise ValueError(f'curated review references absent experiments: {unknown}')
    for key, judgment in review.items():
        if known[key].derived_status == 'protocol_preflight_only' and judgment['assessment'] != 'source_preflight_only':
            raise ValueError(f'{key}: cannot treat preregistration as a completed result')
        if known[key].derived_status == 'documented_experiment' and judgment['assessment'] == 'source_preflight_only':
            raise ValueError(f'{key}: completed result mislabelled as preflight')
        evidence = root / judgment['evidence']
        if (evidence.is_symlink() or not evidence.is_file() or
                not evidence.resolve(strict=True).is_relative_to(root)):
            raise ValueError(f'{key}: missing or symlinked curated evidence')
    return {'schema_version': 1, 'source': 'local_git_checkout_files_only',
            'study_count': len(studies), 'numeric_collisions': numeric_collisions(studies),
            'unreviewed': tuple(sorted(set(known) - set(review))),
            'records': tuple({**asdict(s), 'review': review.get(s.key)} for s in studies)}


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, default=Path(__file__).parents[1])
    cli.add_argument('--review', type=Path, default=None)
    cli.add_argument('--json', action='store_true')
    cli.add_argument('--require-reviewed', action='store_true')
    args = cli.parse_args(argv)
    result = inventory(args.repo, args.review)
    if args.json:
        print(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False))
    else:
        print(f"Research directories: {result['study_count']}")
        for number, paths in result['numeric_collisions'].items():
            print(f"EXP{number} collides: {', '.join(paths)}")
        for item in result['records']:
            gaps = ', '.join(item['evidence_gaps']) if item['evidence_gaps'] else 'none'
            print(f"{item['key']}: {item['derived_status']}; evidence gaps: {gaps}")
        if result['unreviewed']:
            print('UNREVIEWED:', ', '.join(result['unreviewed']))
    if args.require_reviewed and result['unreviewed']:
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
)
RESULT = re.compile(r'^RESULTS_(\d{3})\.md$')
STUDY = re.compile(r'^experiments/[a-z][a-z0-9_]*$')
ASSESSMENTS = frozenset({
    'negative_synthetic', 'positive_component_synthetic', 'mixed_synthetic',
    'tradeoff_synthetic', 'mathematical_control', 'source_preflight_only',
    'provisional_synthetic',
})


@dataclass(frozen=True)
class StudyRecord:
    key: str                         # Canonical directory path; never just EXP number
    experiment_number: str | None
    protocol: str | None
    result: str | None
    verification: tuple[str, ...]
    receipts: tuple[str, ...]
    tests: tuple[str, ...]
    auditors: tuple[str, ...]
    derived_status: str
    evidence_gaps: tuple[str, ...]


def _files_in(study_dir: Path, root: Path) -> tuple[str, ...]:
    if study_dir.is_symlink():
        raise ValueError(f'symlinked study directory forbidden: {study_dir.name}')
    output: list[str] = []
    for candidate in sorted(study_dir.rglob('*')):
        if candidate.is_symlink():
            raise ValueError(f'symlinked research path forbidden: {candidate.name}')
        if candidate.is_file():
            output.append(candidate.relative_to(root).as_posix())
    return tuple(output)


def scan_experiments(repo: Path) -> tuple[StudyRecord, ...]:
    """Derive local evidence locations; do not infer performance from filenames."""
    if not isinstance(repo, Path):
        raise TypeError('repository root must be a pathlib.Path')
    base = repo.resolve(strict=True)
    exp_root = base / 'experiments'
    if not exp_root.is_dir() or exp_root.is_symlink():
        raise ValueError('experiments directory must be an ordinary local directory')
    records = []
    for study_dir in sorted(exp_root.iterdir()):
        if study_dir.is_symlink():
            raise ValueError('symlinked experiment directory forbidden')
        if not study_dir.is_dir():
            continue
        key = study_dir.relative_to(base).as_posix()
        if not STUDY.fullmatch(key):
            raise ValueError('noncanonical experiment directory name')
        files = _files_in(study_dir, base)
        top_level = tuple(p for p in files if Path(p).parent.as_posix() == key)
        protocols = tuple(p for p in top_level if PROTOCOL.fullmatch(Path(p).name))
        if len(protocols) != 1:
            raise ValueError(f'{key}: expected one numbered frozen protocol')
        number = PROTOCOL.fullmatch(Path(protocols[0]).name).group(1)
        results = tuple(p for p in top_level if RESULT.fullmatch(Path(p).name))
        if len(results) > 1 or (results and RESULT.fullmatch(Path(results[0]).name).group(1) != number):
            raise ValueError(f'{key}: mismatched or multiple result identities')
        verification = tuple(p for p in files if Path(p).name.lower().startswith('verification_')
                             and p.endswith('.json'))
        receipts = tuple(p for p in files if Path(p).name.startswith('receipt_')
                         and (p.endswith('.xz') or p.endswith('.json')))
        tests = tuple(p for p in files if Path(p).name.startswith('test_') and p.endswith('.py'))
        package_suite = PACKAGE_TEST_FALLBACK.get(study_dir.name)
        if package_suite:
            target = base / package_suite
            if target.is_symlink():
                raise ValueError(f'{key}: symlinked public package test')
            if target.is_file():
                tests += (package_suite,)
        auditors = tuple(p for p in files if Path(p).name in ('audit.py', 'summarize.py'))
        gaps = []
        status = 'documented_experiment' if results else 'protocol_preflight_only'
        if results and not receipts:
            gaps.append('original_receipt_not_committed')
        if results and not verification:
            gaps.append('verification_record_not_found')
        if not tests:
            gaps.append('no_experiment_tests_found')
        records.append(StudyRecord(key, number, protocols[0], results[0] if results else None,
                                   verification, receipts, tests, auditors, status, tuple(gaps)))
    return tuple(records)


def numeric_collisions(studies: tuple[StudyRecord, ...]) -> dict[str, tuple[str, ...]]:
    """Report historical EXP label collisions without rewriting immutable IDs."""
    groups: dict[str, list[str]] = defaultdict(list)
    for study in studies:
        if study.experiment_number:
            groups[study.experiment_number].append(study.key)
    return {number: tuple(sorted(paths)) for number, paths in sorted(groups.items())
            if len(paths) > 1}


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate JSON key in research review')
        obj[key] = value
    return obj


def read_review(path: Path) -> dict[str, dict[str, Any]]:
    """Curated interpretation only: no dataset bytes and no duplicated metrics."""
    raw = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_no_duplicate_keys)
    if type(raw) is not dict or set(raw) != {'schema_version', 'studies'} or raw['schema_version'] != 1:
        raise ValueError('unsupported research-review schema')
    if type(raw['studies']) is not dict:
        raise ValueError('studies must be a mapping keyed by canonical directory')
    for key, value in raw['studies'].items():
        if not STUDY.fullmatch(key):
            raise ValueError('noncanonical research-review key')
        if type(value) is not dict or set(value) != {'assessment', 'evidence', 'takeaway', 'limitation', 'model_promoted'}:
            raise ValueError(f'{key}: incomplete review record')
        if type(value['assessment']) is not str or value['assessment'] not in ASSESSMENTS:
            raise ValueError(f'{key}: unsupported assessment')
        if value['model_promoted'] is not False:
            raise ValueError(f'{key}: cannot silently promote a model from research summaries')
        if type(value['takeaway']) is not str or not value['takeaway'].strip():
            raise ValueError(f'{key}: missing scientific takeaway')
        if type(value['limitation']) is not str or not value['limitation'].strip():
            raise ValueError(f'{key}: missing important limitation')
        evidence = value['evidence']
        if type(evidence) is not str or not evidence.startswith(key + '/'):
            raise ValueError(f'{key}: evidence must be contained in study directory')
        if any(part in ('', '.', '..') for part in Path(evidence).parts):
            raise ValueError(f'{key}: unsafe evidence path')
        if not evidence.endswith('.md'):
            raise ValueError(f'{key}: evidence must be a reviewable Markdown report')
    return raw['studies']


def inventory(repo: Path, review_file: Path | None = None) -> dict[str, Any]:
    """Stable JSON-ready source-derived inventory; missing review is visible."""
    studies = scan_experiments(repo)
    root = repo.resolve(strict=True)
    file = review_file if review_file is not None else root / 'docs' / 'RESEARCH_REVIEW.json'
    review = read_review(file)
    known = {study.key: study for study in studies}
    unknown = tuple(sorted(set(review) - set(known)))
    if unknown:
        raise ValueError(f'curated review references absent experiments: {unknown}')
    for key, judgment in review.items():
        if known[key].derived_status == 'protocol_preflight_only' and judgment['assessment'] != 'source_preflight_only':
            raise ValueError(f'{key}: cannot treat preregistration as a completed result')
        if known[key].derived_status == 'documented_experiment' and judgment['assessment'] == 'source_preflight_only':
            raise ValueError(f'{key}: completed result mislabelled as preflight')
        evidence = root / judgment['evidence']
        if (evidence.is_symlink() or not evidence.is_file() or
                not evidence.resolve(strict=True).is_relative_to(root)):
            raise ValueError(f'{key}: missing or symlinked curated evidence')
    return {'schema_version': 1, 'source': 'local_git_checkout_files_only',
            'study_count': len(studies), 'numeric_collisions': numeric_collisions(studies),
            'unreviewed': tuple(sorted(set(known) - set(review))),
            'records': tuple({**asdict(s), 'review': review.get(s.key)} for s in studies)}


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, default=Path(__file__).parents[1])
    cli.add_argument('--review', type=Path, default=None)
    cli.add_argument('--json', action='store_true')
    cli.add_argument('--require-reviewed', action='store_true')
    args = cli.parse_args(argv)
    result = inventory(args.repo, args.review)
    if args.json:
        print(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False))
    else:
        print(f"Research directories: {result['study_count']}")
        for number, paths in result['numeric_collisions'].items():
            print(f"EXP{number} collides: {', '.join(paths)}")
        for item in result['records']:
            gaps = ', '.join(item['evidence_gaps']) if item['evidence_gaps'] else 'none'
            print(f"{item['key']}: {item['derived_status']}; evidence gaps: {gaps}")
        if result['unreviewed']:
            print('UNREVIEWED:', ', '.join(result['unreviewed']))
    if args.require_reviewed and result['unreviewed']:
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
)
STUDY = re.compile(r'^experiments/[a-z][a-z0-9_]*$')
ASSESSMENTS = frozenset({
    'negative_synthetic', 'positive_component_synthetic', 'mixed_synthetic',
    'tradeoff_synthetic', 'mathematical_control', 'source_preflight_only',
    'provisional_synthetic',
})


@dataclass(frozen=True)
class StudyRecord:
    key: str                         # Canonical directory path; never just EXP number
    experiment_number: str | None
    protocol: str | None
    result: str | None
    verification: tuple[str, ...]
    receipts: tuple[str, ...]
    tests: tuple[str, ...]
    auditors: tuple[str, ...]
    derived_status: str
    evidence_gaps: tuple[str, ...]


def _files_in(study_dir: Path, root: Path) -> tuple[str, ...]:
    if study_dir.is_symlink():
        raise ValueError(f'symlinked study directory forbidden: {study_dir.name}')
    output: list[str] = []
    for candidate in sorted(study_dir.rglob('*')):
        if candidate.is_symlink():
            raise ValueError(f'symlinked research path forbidden: {candidate.name}')
        if candidate.is_file():
            output.append(candidate.relative_to(root).as_posix())
    return tuple(output)


def scan_experiments(repo: Path) -> tuple[StudyRecord, ...]:
    """Derive local evidence locations; do not infer performance from filenames."""
    if not isinstance(repo, Path):
        raise TypeError('repository root must be a pathlib.Path')
    base = repo.resolve(strict=True)
    exp_root = base / 'experiments'
    if not exp_root.is_dir() or exp_root.is_symlink():
        raise ValueError('experiments directory must be an ordinary local directory')
    records = []
    for study_dir in sorted(exp_root.iterdir()):
        if study_dir.is_symlink():
            raise ValueError('symlinked experiment directory forbidden')
        if not study_dir.is_dir():
            continue
        key = study_dir.relative_to(base).as_posix()
        if not STUDY.fullmatch(key):
            raise ValueError('noncanonical experiment directory name')
        files = _files_in(study_dir, base)
        top_level = tuple(p for p in files if Path(p).parent.as_posix() == key)
        protocols = tuple(p for p in top_level if PROTOCOL.fullmatch(Path(p).name))
        if len(protocols) != 1:
            raise ValueError(f'{key}: expected one numbered frozen protocol')
        number = PROTOCOL.fullmatch(Path(protocols[0]).name).group(1)
        results = tuple(p for p in top_level if RESULT.fullmatch(Path(p).name))
        if len(results) > 1 or (results and RESULT.fullmatch(Path(results[0]).name).group(1) != number):
            raise ValueError(f'{key}: mismatched or multiple result identities')
        verification = tuple(p for p in files if Path(p).name.lower().startswith('verification_')
                             and p.endswith('.json'))
        receipts = tuple(p for p in files if Path(p).name.startswith('receipt_')
                         and (p.endswith('.xz') or p.endswith('.json')))
        tests = tuple(p for p in files if Path(p).name.startswith('test_') and p.endswith('.py'))
        package_suite = PACKAGE_TEST_FALLBACK.get(study_dir.name)
        if package_suite:
            target = base / package_suite
            if target.is_symlink():
                raise ValueError(f'{key}: symlinked public package test')
            if target.is_file():
                tests += (package_suite,)
        auditors = tuple(p for p in files if Path(p).name in ('audit.py', 'summarize.py'))
        gaps = []
        status = 'documented_experiment' if results else 'protocol_preflight_only'
        if results and not receipts:
            gaps.append('original_receipt_not_committed')
        if results and not verification:
            gaps.append('verification_record_not_found')
        if not tests:
            gaps.append('no_experiment_tests_found')
        records.append(StudyRecord(key, number, protocols[0], results[0] if results else None,
                                   verification, receipts, tests, auditors, status, tuple(gaps)))
    return tuple(records)


def numeric_collisions(studies: tuple[StudyRecord, ...]) -> dict[str, tuple[str, ...]]:
    """Report historical EXP label collisions without rewriting immutable IDs."""
    groups: dict[str, list[str]] = defaultdict(list)
    for study in studies:
        if study.experiment_number:
            groups[study.experiment_number].append(study.key)
    return {number: tuple(sorted(paths)) for number, paths in sorted(groups.items())
            if len(paths) > 1}


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate JSON key in research review')
        obj[key] = value
    return obj


def read_review(path: Path) -> dict[str, dict[str, Any]]:
    """Curated interpretation only: no dataset bytes and no duplicated metrics."""
    raw = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_no_duplicate_keys)
    if type(raw) is not dict or set(raw) != {'schema_version', 'studies'} or raw['schema_version'] != 1:
        raise ValueError('unsupported research-review schema')
    if type(raw['studies']) is not dict:
        raise ValueError('studies must be a mapping keyed by canonical directory')
    for key, value in raw['studies'].items():
        if not STUDY.fullmatch(key):
            raise ValueError('noncanonical research-review key')
        if type(value) is not dict or set(value) != {'assessment', 'evidence', 'takeaway', 'limitation', 'model_promoted'}:
            raise ValueError(f'{key}: incomplete review record')
        if type(value['assessment']) is not str or value['assessment'] not in ASSESSMENTS:
            raise ValueError(f'{key}: unsupported assessment')
        if value['model_promoted'] is not False:
            raise ValueError(f'{key}: cannot silently promote a model from research summaries')
        if type(value['takeaway']) is not str or not value['takeaway'].strip():
            raise ValueError(f'{key}: missing scientific takeaway')
        if type(value['limitation']) is not str or not value['limitation'].strip():
            raise ValueError(f'{key}: missing important limitation')
        evidence = value['evidence']
        if type(evidence) is not str or not evidence.startswith(key + '/'):
            raise ValueError(f'{key}: evidence must be contained in study directory')
        if any(part in ('', '.', '..') for part in Path(evidence).parts):
            raise ValueError(f'{key}: unsafe evidence path')
        if not evidence.endswith('.md'):
            raise ValueError(f'{key}: evidence must be a reviewable Markdown report')
    return raw['studies']


def inventory(repo: Path, review_file: Path | None = None) -> dict[str, Any]:
    """Stable JSON-ready source-derived inventory; missing review is visible."""
    studies = scan_experiments(repo)
    root = repo.resolve(strict=True)
    file = review_file if review_file is not None else root / 'docs' / 'RESEARCH_REVIEW.json'
    review = read_review(file)
    known = {study.key: study for study in studies}
    unknown = tuple(sorted(set(review) - set(known)))
    if unknown:
        raise ValueError(f'curated review references absent experiments: {unknown}')
    for key, judgment in review.items():
        if known[key].derived_status == 'protocol_preflight_only' and judgment['assessment'] != 'source_preflight_only':
            raise ValueError(f'{key}: cannot treat preregistration as a completed result')
        if known[key].derived_status == 'documented_experiment' and judgment['assessment'] == 'source_preflight_only':
            raise ValueError(f'{key}: completed result mislabelled as preflight')
        evidence = root / judgment['evidence']
        if (evidence.is_symlink() or not evidence.is_file() or
                not evidence.resolve(strict=True).is_relative_to(root)):
            raise ValueError(f'{key}: missing or symlinked curated evidence')
    return {'schema_version': 1, 'source': 'local_git_checkout_files_only',
            'study_count': len(studies), 'numeric_collisions': numeric_collisions(studies),
            'unreviewed': tuple(sorted(set(known) - set(review))),
            'records': tuple({**asdict(s), 'review': review.get(s.key)} for s in studies)}


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, default=Path(__file__).parents[1])
    cli.add_argument('--review', type=Path, default=None)
    cli.add_argument('--json', action='store_true')
    cli.add_argument('--require-reviewed', action='store_true')
    args = cli.parse_args(argv)
    result = inventory(args.repo, args.review)
    if args.json:
        print(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False))
    else:
        print(f"Research directories: {result['study_count']}")
        for number, paths in result['numeric_collisions'].items():
            print(f"EXP{number} collides: {', '.join(paths)}")
        for item in result['records']:
            gaps = ', '.join(item['evidence_gaps']) if item['evidence_gaps'] else 'none'
            print(f"{item['key']}: {item['derived_status']}; evidence gaps: {gaps}")
        if result['unreviewed']:
            print('UNREVIEWED:', ', '.join(result['unreviewed']))
    if args.require_reviewed and result['unreviewed']:
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
)
RESULT = re.compile(r'^RESULTS_(\d{3})\.md$')
STUDY = re.compile(r'^experiments/[a-z][a-z0-9_]*$')
ASSESSMENTS = frozenset({
    'negative_synthetic', 'positive_component_synthetic', 'mixed_synthetic',
    'tradeoff_synthetic', 'mathematical_control', 'source_preflight_only',
    'provisional_synthetic',
})


@dataclass(frozen=True)
class StudyRecord:
    key: str                         # Canonical directory path; never just EXP number
    experiment_number: str | None
    protocol: str | None
    result: str | None
    verification: tuple[str, ...]
    receipts: tuple[str, ...]
    tests: tuple[str, ...]
    auditors: tuple[str, ...]
    derived_status: str
    evidence_gaps: tuple[str, ...]


def _files_in(study_dir: Path, root: Path) -> tuple[str, ...]:
    if study_dir.is_symlink():
        raise ValueError(f'symlinked study directory forbidden: {study_dir.name}')
    output: list[str] = []
    for candidate in sorted(study_dir.rglob('*')):
        if candidate.is_symlink():
            raise ValueError(f'symlinked research path forbidden: {candidate.name}')
        if candidate.is_file():
            output.append(candidate.relative_to(root).as_posix())
    return tuple(output)


def scan_experiments(repo: Path) -> tuple[StudyRecord, ...]:
    """Derive local evidence locations; do not infer performance from filenames."""
    if not isinstance(repo, Path):
        raise TypeError('repository root must be a pathlib.Path')
    base = repo.resolve(strict=True)
    exp_root = base / 'experiments'
    if not exp_root.is_dir() or exp_root.is_symlink():
        raise ValueError('experiments directory must be an ordinary local directory')
    records = []
    for study_dir in sorted(exp_root.iterdir()):
        if study_dir.is_symlink():
            raise ValueError('symlinked experiment directory forbidden')
        if not study_dir.is_dir():
            continue
        key = study_dir.relative_to(base).as_posix()
        if not STUDY.fullmatch(key):
            raise ValueError('noncanonical experiment directory name')
        files = _files_in(study_dir, base)
        top_level = tuple(p for p in files if Path(p).parent.as_posix() == key)
        protocols = tuple(p for p in top_level if PROTOCOL.fullmatch(Path(p).name))
        if len(protocols) != 1:
            raise ValueError(f'{key}: expected one numbered frozen protocol')
        number = PROTOCOL.fullmatch(Path(protocols[0]).name).group(1)
        results = tuple(p for p in top_level if RESULT.fullmatch(Path(p).name))
        if len(results) > 1 or (results and RESULT.fullmatch(Path(results[0]).name).group(1) != number):
            raise ValueError(f'{key}: mismatched or multiple result identities')
        verification = tuple(p for p in files if Path(p).name.lower().startswith('verification_')
                             and p.endswith('.json'))
        receipts = tuple(p for p in files if Path(p).name.startswith('receipt_')
                         and (p.endswith('.xz') or p.endswith('.json')))
        tests = tuple(p for p in files if Path(p).name.startswith('test_') and p.endswith('.py'))
        package_suite = PACKAGE_TEST_FALLBACK.get(study_dir.name)
        if package_suite:
            target = base / package_suite
            if target.is_symlink():
                raise ValueError(f'{key}: symlinked public package test')
            if target.is_file():
                tests += (package_suite,)
        auditors = tuple(p for p in files if Path(p).name in ('audit.py', 'summarize.py'))
        gaps = []
        status = 'documented_experiment' if results else 'protocol_preflight_only'
        if results and not receipts:
            gaps.append('original_receipt_not_committed')
        if results and not verification:
            gaps.append('verification_record_not_found')
        if not tests:
            gaps.append('no_experiment_tests_found')
        records.append(StudyRecord(key, number, protocols[0], results[0] if results else None,
                                   verification, receipts, tests, auditors, status, tuple(gaps)))
    return tuple(records)


def numeric_collisions(studies: tuple[StudyRecord, ...]) -> dict[str, tuple[str, ...]]:
    """Report historical EXP label collisions without rewriting immutable IDs."""
    groups: dict[str, list[str]] = defaultdict(list)
    for study in studies:
        if study.experiment_number:
            groups[study.experiment_number].append(study.key)
    return {number: tuple(sorted(paths)) for number, paths in sorted(groups.items())
            if len(paths) > 1}


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate JSON key in research review')
        obj[key] = value
    return obj


def read_review(path: Path) -> dict[str, dict[str, Any]]:
    """Curated interpretation only: no dataset bytes and no duplicated metrics."""
    raw = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_no_duplicate_keys)
    if type(raw) is not dict or set(raw) != {'schema_version', 'studies'} or raw['schema_version'] != 1:
        raise ValueError('unsupported research-review schema')
    if type(raw['studies']) is not dict:
        raise ValueError('studies must be a mapping keyed by canonical directory')
    for key, value in raw['studies'].items():
        if not STUDY.fullmatch(key):
            raise ValueError('noncanonical research-review key')
        if type(value) is not dict or set(value) != {'assessment', 'evidence', 'takeaway', 'limitation', 'model_promoted'}:
            raise ValueError(f'{key}: incomplete review record')
        if type(value['assessment']) is not str or value['assessment'] not in ASSESSMENTS:
            raise ValueError(f'{key}: unsupported assessment')
        if value['model_promoted'] is not False:
            raise ValueError(f'{key}: cannot silently promote a model from research summaries')
        if type(value['takeaway']) is not str or not value['takeaway'].strip():
            raise ValueError(f'{key}: missing scientific takeaway')
        if type(value['limitation']) is not str or not value['limitation'].strip():
            raise ValueError(f'{key}: missing important limitation')
        evidence = value['evidence']
        if type(evidence) is not str or not evidence.startswith(key + '/'):
            raise ValueError(f'{key}: evidence must be contained in study directory')
        if any(part in ('', '.', '..') for part in Path(evidence).parts):
            raise ValueError(f'{key}: unsafe evidence path')
        if not evidence.endswith('.md'):
            raise ValueError(f'{key}: evidence must be a reviewable Markdown report')
    return raw['studies']


def inventory(repo: Path, review_file: Path | None = None) -> dict[str, Any]:
    """Stable JSON-ready source-derived inventory; missing review is visible."""
    studies = scan_experiments(repo)
    root = repo.resolve(strict=True)
    file = review_file if review_file is not None else root / 'docs' / 'RESEARCH_REVIEW.json'
    review = read_review(file)
    known = {study.key: study for study in studies}
    unknown = tuple(sorted(set(review) - set(known)))
    if unknown:
        raise ValueError(f'curated review references absent experiments: {unknown}')
    for key, judgment in review.items():
        if known[key].derived_status == 'protocol_preflight_only' and judgment['assessment'] != 'source_preflight_only':
            raise ValueError(f'{key}: cannot treat preregistration as a completed result')
        if known[key].derived_status == 'documented_experiment' and judgment['assessment'] == 'source_preflight_only':
            raise ValueError(f'{key}: completed result mislabelled as preflight')
        evidence = root / judgment['evidence']
        if (evidence.is_symlink() or not evidence.is_file() or
                not evidence.resolve(strict=True).is_relative_to(root)):
            raise ValueError(f'{key}: missing or symlinked curated evidence')
    return {'schema_version': 1, 'source': 'local_git_checkout_files_only',
            'study_count': len(studies), 'numeric_collisions': numeric_collisions(studies),
            'unreviewed': tuple(sorted(set(known) - set(review))),
            'records': tuple({**asdict(s), 'review': review.get(s.key)} for s in studies)}


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, default=Path(__file__).parents[1])
    cli.add_argument('--review', type=Path, default=None)
    cli.add_argument('--json', action='store_true')
    cli.add_argument('--require-reviewed', action='store_true')
    args = cli.parse_args(argv)
    result = inventory(args.repo, args.review)
    if args.json:
        print(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False))
    else:
        print(f"Research directories: {result['study_count']}")
        for number, paths in result['numeric_collisions'].items():
            print(f"EXP{number} collides: {', '.join(paths)}")
        for item in result['records']:
            gaps = ', '.join(item['evidence_gaps']) if item['evidence_gaps'] else 'none'
            print(f"{item['key']}: {item['derived_status']}; evidence gaps: {gaps}")
        if result['unreviewed']:
            print('UNREVIEWED:', ', '.join(result['unreviewed']))
    if args.require_reviewed and result['unreviewed']:
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
