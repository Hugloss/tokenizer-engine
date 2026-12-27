"""Read-only tokenizer research provenance navigator (not a dataset catalog).

Study identity is the *directory*, not a reused EXP number. No training,
network access, private corpus loading, or implicit import of model modules.
"""

from argparse import ArgumentParser
from dataclasses import asdict, dataclass
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
from typing import Any

# Existing experiments may have their focused tests in the package-level suite.
# Explicit mapping, not a heuristic claim that similarly named tests cover an experiment.
PACKAGE_TEST_FALLBACK = {
    'compound_allomorphs': 'tests/test_compound_allomorphs.py',
    'compound_snapshots': 'tests/test_compound_snapshot.py',
    'compound_workflow': 'tests/test_compound_workflow.py',
    'sense_lexicon': 'tests/test_sense_lexicon.py',
    'route_session': 'tests/test_route_session.py',
    'context_reuse': 'tests/test_context_reuse.py',
    'context_set_reuse': 'tests/test_context_sets.py',
    'anchored_cue_evidence': 'tests/test_contextual_cues.py',
    'source_disjoint_cues': 'tests/test_source_disjoint_cues.py',
    'contextual_frames': 'tests/test_contextual_frames.py',
    'semantic_alignment': 'tests/test_semantic_alignment.py',
    'compact_source_pair': 'tests/test_compact_source_pair.py',
    'indexed_char_evidence': 'tests/test_indexed_char_evidence.py',
    'compact_context': 'tests/test_compact_context.py',
    'mention_source_index': 'tests/test_context_document_index.py',
    'source_only_lexical': 'tests/test_lexical_source.py',
    'compiled_route_depths': 'tests/test_compiled_route_depths.py',
    'reliability_guard': 'tests/test_reliability_guard.py',
    'swewic_evaluation': 'tests/test_context_pair.py',
    'swewic_context_baselines': 'tests/test_context_features.py',
    'swewic_paired_comparison': 'tests/test_paired_binary_eval.py',
    'binary_gold_reuse': 'tests/test_binary_gold_reuse.py',
    'spelling_variant_evidence': 'tests/test_spelling_variants.py',
    'swedish_initial_sound': 'tests/test_swedish_initial_sound.py',
    'swedish_ascii_variants': 'tests/test_swedish_ascii_variants.py',
    'contextual_variant_retrieval': 'tests/test_variant_retrieval.py',
    'variant_source_agreement': 'tests/test_variant_source_support.py',
}

PROTOCOL = re.compile(r'^PROTOCOL_(\d{3}|WSD\d{3}|CHARREF\d{3})\.md$')
RESULT = re.compile(r'^RESULTS_(\d{3}|WSD\d{3}|CHARREF\d{3})\.md$')
# WSD003 froze the inverse WSD-prefixed naming convention before merging.
# Neither naming convention may be silently renamed after its experiment.
PROTOCOL_WSD_FIRST = re.compile(r'^(WSD\d{3})_PROTOCOL\.md$')
RESULT_WSD_FIRST = re.compile(r'^(WSD\d{3})_RESULTS\.md$')
COMPONENT_PROTOCOL = re.compile(r'^([A-Z][A-Z0-9_]*)_PROTOCOL_(\d{3}|WSD\d{3})\.md$')
COMPONENT_RESULT = re.compile(r'^([A-Z][A-Z0-9_]*)_RESULTS_(\d{3}|WSD\d{3})\.md$')
STUDY = re.compile(r'^experiments/[a-z][a-z0-9_]*$')

# These layouts are exceptions only at the named directory and exact paths.
# In particular, never accept an arbitrary PROTOCOL.md or invent an EXP ID.
@dataclass(frozen=True)
class ScopedPrimary:
    identity: str
    protocol: str
    result: str
    receipt: str | None = None


SCOPED_PRIMARY = {
    'experiments/context_reuse': ScopedPrimary(
        'context_reuse', 'PROTOCOL.md', 'RESULTS.md', 'receipt.json'),
    'experiments/cross_layer_noisy_recovery': ScopedPrimary(
        'cross_layer_noisy_recovery', 'PROTOCOL.md', 'BASELINE_RESULTS.md', 'baseline_receipt.json'),
    'experiments/historical_orthography': ScopedPrimary(
        'HISTORTH001', 'PROTOCOL.md', 'RESULTS_RULES.md'),
    'experiments/semantic_inference': ScopedPrimary(
        'SEM001', 'PROTOCOL_SEM001.md', 'RESULTS_SEM001.md'),
    'experiments/indexed_char_evidence': ScopedPrimary(
        'CHAREVID002', 'docs/CHAREVID002_INDEXED_COMPARISON_PROTOCOL.md',
        'docs/CHAREVID002_PRELIMINARY_RESULTS.md'),
    'experiments/correction_guard': ScopedPrimary(
        'E2', 'PROTOCOL_E2.md', 'RESULTS_E2.md'),
    'experiments/downstream_thin_slice': ScopedPrimary(
        'G2', 'PROTOCOL_G2.md', 'RESULTS_G2.md'),
    'experiments/lexicon_expansion': ScopedPrimary(
        'D2D3', 'PROTOCOL_D2D3.md', 'RESULTS_D2D3.md'),
}
# Some historical studies put unittest cases in the auditor itself.
EMBEDDED_TESTS = {
    name: ('audit.py',) for name in (
        'compact_context', 'compact_source_pair', 'context_intersection',
        'context_set_reuse', 'mention_source_index', 'projected_source_pair',
        'source_pair_crossover', 'utf8_offset_reuse')
}
EMBEDDED_TESTS['historical_orthography'] = ('benchmark_rules.py', 'postreview_rules.py')

# Frozen original WSD019 exposure study, with its WSD020 administrative alias.
# This administrative alias applies only to the exact WSD pair.
ADMINISTRATIVE_SECONDARY = {
    'experiments/swewic_lexical_exposure': ('WSD019', 'WSD020'),
}
ASSESSMENTS = frozenset({
    'negative_synthetic', 'positive_component_synthetic', 'mixed_synthetic',
    'tradeoff_synthetic', 'mathematical_control', 'source_preflight_only',
    'provisional_synthetic', 'real_pairwise_provisional', 'negative_gold', 'historical_unverified',
})


def primary_identity(filename: str, kind: str) -> str | None:
    """Recognize a possible primary evidence filename under either convention.

    The scanner prioritizes the older convention when two independent source
    families coexist in one directory (EXP012 plus WSD001). This helper never
    classifies component-specific LOOKUP_PROTOCOL_WSD003.md as primary.
    """
    if kind not in ('protocol', 'result'):
        raise ValueError('kind must be protocol or result')
    patterns = ((PROTOCOL, PROTOCOL_WSD_FIRST) if kind == 'protocol'
                else (RESULT, RESULT_WSD_FIRST))
    for pattern in patterns:
        match = pattern.fullmatch(filename)
        if match:
            return match.group(1)
    return None


@dataclass(frozen=True)
class EvidenceFamily:
    """One frozen, explicitly named source family derived from a single file walk.

    A directory may carry its original EXP study, a later WSD study, and an
    independently measured component benchmark. These are not interchangeable
    results. Frozen source references are paths, not rights attestations.
    """

    identity: str             # EXP012, WSD001, WSD003 or WSD003:LOOKUP
    role: str                 # primary, secondary_study or component_benchmark
    protocol: str
    result: str | None
    receipts: tuple[str, ...]
    verification: tuple[str, ...]
    auditors: tuple[str, ...]
    evidence_gaps: tuple[str, ...]


_RECEIPT_EXTENSIONS = ('.json', '.json.xz', '.xz', '.packed.json', '.packed.json.xz')


def _receipt_belongs_to_family(filename: str, stem: str) -> bool:
    """Match original family-specific receipts without opening source files.

    Historical exact packed originals (receipt_009.packed.json.xz),
    a primary seed receipt (receipt_043_seed0.json) and a frozen plural
    archive (RECEIPTS_042.json) belong to that primary EXP/WSD family.
    Arbitrary suffixes, other IDs, incidental replays and independently
    named component receipts must NOT make an unrelated family appear
    qualified. Every accepted path is still visible to downstream callers.
    """
    if any(filename == stem + ext for ext in _RECEIPT_EXTENSIONS):
        return True
    if stem.startswith('receipt_') and filename == ('RECEIPT_' + stem[len('receipt_'):] + '.json'):
        return True
    if stem.startswith('receipt_'):
        plural = 'RECEIPTS_' + stem[len('receipt_'):]
        if any(filename == plural + ext for ext in _RECEIPT_EXTENSIONS):
            return True
    seed_prefix = stem + '_seed'
    if filename.startswith(seed_prefix):
        tail = filename[len(seed_prefix):]
        return any(
            tail.endswith(ext) and tail[:-len(ext)].isascii()
            and tail[:-len(ext)].isdigit() and bool(tail[:-len(ext)])
            for ext in _RECEIPT_EXTENSIONS
        )
    return False


def derive_evidence_families(primary_protocol: str,
                             files: tuple[str, ...]) -> tuple[EvidenceFamily, ...]:
    """Group already-discovered paths; NEVER rescan/reopen source-file contents.

    Unknown receipts and verifications remain in StudyRecord's unassigned
    fields. A named component receipt cannot qualify its parent study.
    """
    if type(primary_protocol) is not str or type(files) is not tuple:
        raise TypeError('expected canonical primary protocol and immutable file paths')
    directory = Path(primary_protocol).parent.as_posix()
    scoped = SCOPED_PRIMARY.get(directory)
    suffix = primary_identity(Path(primary_protocol).name, 'protocol')
    if scoped and Path(primary_protocol).name == scoped.protocol:
        suffix = scoped.identity
    if suffix is None or primary_protocol not in files:
        raise ValueError('primary protocol must be present in discovered paths')
    if not STUDY.fullmatch(directory):
        raise ValueError('noncanonical evidence family directory')
    protocols: dict[str, list[str]] = defaultdict(list)
    results: dict[str, list[str]] = defaultdict(list)
    components: dict[tuple[str, str], list[str]] = defaultdict(list)
    component_results: dict[tuple[str, str], list[str]] = defaultdict(list)
    for path in files:
        if (type(path) is not str or not path.startswith(directory + '/')
                or Path(path).is_absolute() or '..' in Path(path).parts
                or path != Path(path).as_posix()):
            raise ValueError('unsafe or cross-study evidence path')
        if Path(path).parent.as_posix() != directory:
            continue
        name = Path(path).name
        p_id = primary_identity(name, 'protocol')
        r_id = primary_identity(name, 'result')
        if scoped:
            if name == scoped.protocol:
                p_id = suffix
            if name == scoped.result:
                r_id = suffix
        if directory == 'experiments/real_swedish':
            if name == 'PROTOCOL_008_FRESH_HELDOUT.md':
                p_id = '068'
            if name == 'RESULTS_008_BASELINES.md':
                r_id = '008'
            for arm in ('SUPERVISED', 'SUPERVISED_V2', 'NEURAL'):
                if name == f'RESULTS_008_{arm}.md':
                    components[(arm, '008')].append(primary_protocol)
                    component_results[(arm, '008')].append(path)
        if p_id is not None:
            protocols[p_id].append(path)
        if r_id is not None:
            results[r_id].append(path)
        component = COMPONENT_PROTOCOL.fullmatch(name)
        if component:
            components[(component.group(1), component.group(2))].append(path)
        component = COMPONENT_RESULT.fullmatch(name)
        if component:
            component_results[(component.group(1), component.group(2))].append(path)
    if set(results) - set(protocols):
        raise ValueError('research results without matching frozen protocol')
    if set(component_results) - set(components):
        raise ValueError('component results without matching frozen protocol')
    if any(len(v) != 1 for v in protocols.values()) or any(len(v) > 1 for v in results.values()):
        raise ValueError('ambiguous duplicate frozen study identity')
    if any(len(v) != 1 for v in components.values()) or any(len(v) > 1 for v in component_results.values()):
        raise ValueError('ambiguous duplicate component evidence identity')
    if protocols.get(suffix) != [primary_protocol]:
        raise ValueError('primary evidence identity mismatch')

    def make(identity: str, role: str, protocol: str, result: str | None,
             receipt_stem: str, verify_stem: str, auditor_names: tuple[str, ...]) -> EvidenceFamily:
        own_receipts = tuple(p for p in files
                             if _receipt_belongs_to_family(Path(p).name, receipt_stem))
        own_verification = tuple(p for p in files
                                 if Path(p).name.lower().startswith(verify_stem.lower() + '.')
                                 and p.endswith('.json'))
        own_auditors = tuple(p for p in files if Path(p).name in auditor_names)
        gaps = []
        if result is not None and not own_receipts:
            gaps.append('original_receipt_not_committed')
        if result is not None and not own_verification:
            gaps.append('verification_record_not_found')
        return EvidenceFamily(identity, role, protocol, result, own_receipts,
                              own_verification, own_auditors, tuple(gaps))

    groups = []
    order = [suffix, *sorted(x for x in protocols if x != suffix)]
    for key in order:
        ident = f'EXP{key}' if key.isdigit() else key
        role = 'primary' if key == suffix else 'secondary_study'
        receipt_stem = (Path(scoped.receipt).stem if scoped and scoped.receipt and role == 'primary'
                        else f'receipt_{key}')
        verify_stem = ('verification' if scoped and scoped.receipt and role == 'primary'
                       else f'verification_{key}')
        groups.append(make(
            ident, role, protocols[key][0], results[key][0] if results[key] else None,
            receipt_stem, verify_stem,
            ('audit.py', 'summarize.py') if role == 'primary' else (),
        ))
    for (tag, id_suffix), paths in sorted(components.items()):
        parent_identity = f'EXP{id_suffix}' if id_suffix.isdigit() else id_suffix
        if id_suffix not in protocols:
            raise ValueError('component benchmark references absent study family')
        result_paths = component_results.get((tag, id_suffix), ())
        groups.append(make(
            f'{parent_identity}:{tag}', 'component_benchmark',
            paths[0], result_paths[0] if result_paths else None,
            f'receipt_{tag.lower()}_{id_suffix}',
            f'verification_{tag.lower()}_{id_suffix}',
            (f'audit_{tag.lower()}.py',),
        ))
    return tuple(groups)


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
    evidence_families: tuple[EvidenceFamily, ...] = ()
    unassigned_receipts: tuple[str, ...] = ()
    unassigned_verification: tuple[str, ...] = ()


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
        if study_dir.name == "__pycache__" or not study_dir.is_dir():
            continue
        key = study_dir.relative_to(base).as_posix()
        if not STUDY.fullmatch(key):
            raise ValueError('noncanonical experiment directory name')
        files = _files_in(study_dir, base)
        top_level = tuple(p for p in files if Path(p).parent.as_posix() == key)
        scoped = SCOPED_PRIMARY.get(key)
        classic_protocols = tuple(p for p in top_level if PROTOCOL.fullmatch(Path(p).name))
        inverted_protocols = tuple(p for p in top_level if PROTOCOL_WSD_FIRST.fullmatch(Path(p).name))
        classic_results = tuple(p for p in top_level if RESULT.fullmatch(Path(p).name))
        inverted_results = tuple(p for p in top_level if RESULT_WSD_FIRST.fullmatch(Path(p).name))
        if scoped:
            if classic_protocols or inverted_protocols or classic_results or inverted_results:
                raise ValueError(f'{key}: mixed numbered and unnumbered study evidence')
            suffix = scoped.identity
            if scoped.protocol.startswith('docs/'):
                # CHAREVID002 froze its protocol and preliminary findings outside
                # experiments/. Only these two ordinary files can cross that boundary.
                for path in (scoped.protocol, scoped.result):
                    target = base / path
                    if (target.parent.is_symlink() or target.is_symlink()
                            or not target.is_file() or not target.resolve().is_relative_to(base)):
                        raise ValueError(f'{key}: missing or linked evidence document')
                if any(Path(p).name.startswith('PROTOCOL') for p in top_level):
                    raise ValueError(f'{key}: conflicting local protocol')
                protocols, results = (scoped.protocol,), (scoped.result,)
            else:
                frozen_protocol = f'{key}/{scoped.protocol}'
                frozen_result = f'{key}/{scoped.result}'
                if frozen_protocol not in top_level:
                    raise ValueError(f'{key}: missing original unnumbered protocol')
                protocols = (frozen_protocol,)
                results = (frozen_result,) if frozen_result in top_level else ()
        else:
            alias = ADMINISTRATIVE_SECONDARY.get(key)
            if key == 'experiments/compound_allomorphs':
                # EXP064 is a separate synthetic study and EXP067 the
                # unknown-span gold arm; neither establishes completion
                # of the frozen EXP063 gold protocol.
                primary = f'{key}/PROTOCOL_063.md'
                secondaries = {f'{key}/PROTOCOL_064.md',
                               f'{key}/PROTOCOL_067.md'}
                if (primary not in classic_protocols or
                        set(classic_protocols) - {primary, *secondaries} or
                        inverted_protocols or inverted_results):
                    raise ValueError(f'{key}: expected EXP063 and optional EXP064/EXP067')
                suffix = '063'
                protocols = (primary,)
                results = tuple(p for p in classic_results
                                if p == f'{key}/RESULTS_063.md')
                # derive_evidence_families rejects results without a protocol.
            elif key == 'experiments/real_swedish':
                # Only the baseline report is the historical landing page.
                # Other arms and the later confirmation have their own evidence.
                primary = f'{key}/PROTOCOL_008.md'
                if (classic_protocols != (primary,) or inverted_protocols
                        or inverted_results or classic_results):
                    raise ValueError(f'{key}: expected single PROTOCOL_008')
                suffix = '008'
                protocols = (primary,)
                results = tuple(p for p in top_level if p == f'{key}/RESULTS_008_BASELINES.md')
            elif alias is not None:
                expected_protocols = tuple(f'{key}/PROTOCOL_{x}.md' for x in alias)
                expected_results = tuple(f'{key}/RESULTS_{x}.md' for x in alias)
                if (set(classic_protocols) != set(expected_protocols)
                        or len(classic_protocols) != len(expected_protocols)
                        or inverted_protocols
                        or set(classic_results) != set(expected_results)
                        or len(classic_results) != len(expected_results)
                        or inverted_results):
                    raise ValueError(f'{key}: immutable WSD019/WSD020 identity pair changed')
                protocols = (expected_protocols[0],)
                results = (expected_results[0],)
                suffix = alias[0]
            else:
                # EXP012 contextual_senses carries a later WSD001 family.
                # Keep its original EXP012 primary; secondary identities still
                # belong to derive_evidence_families.
                protocols = classic_protocols or inverted_protocols
                if (len(protocols) != 1 or
                        (classic_protocols and any(
                            primary_identity(Path(p).name, 'protocol') ==
                            primary_identity(Path(protocols[0]).name, 'protocol')
                            for p in inverted_protocols))):
                    raise ValueError(f'{key}: expected one numbered frozen protocol')
                suffix = primary_identity(Path(protocols[0]).name, 'protocol')
                results = classic_results if classic_protocols else inverted_results
                other_results = inverted_results if classic_protocols else classic_results
                if (len(results) > 1 or
                        (results and primary_identity(Path(results[0]).name, 'result') != suffix) or
                        any(primary_identity(Path(p).name, 'result') == suffix
                            for p in other_results)):
                    raise ValueError(f'{key}: mismatched or multiple result identities')
        study_id = f'EXP{suffix}' if suffix.isdigit() else suffix
        verification = tuple(p for p in files if Path(p).name.lower().startswith('verification_')
                             and p.endswith('.json'))
        receipts = tuple(p for p in files
                         if (Path(p).name.startswith(('receipt_', 'RECEIPTS_', 'RECEIPT_')) or
                             (scoped and Path(p).name == scoped.receipt))
                         and (p.endswith('.xz') or p.endswith('.json')))
        tests = tuple(p for p in files if Path(p).name.startswith('test_') and p.endswith('.py'))
        for name in EMBEDDED_TESTS.get(study_dir.name, ()):
            if f'{key}/{name}' in top_level:
                tests += (f'{key}/{name}',)
        package_suite = PACKAGE_TEST_FALLBACK.get(study_dir.name)
        if package_suite:
            target = base / package_suite
            if target.is_symlink():
                raise ValueError(f'{key}: symlinked public package test')
            if target.is_file():
                tests += (package_suite,)
        if scoped and scoped.protocol.startswith('docs/'):
            # Reconstructed preliminary timings do not qualify a native run.
            families = (EvidenceFamily(suffix, 'primary', protocols[0], results[0],
                                       (), (), (), ('original_receipt_not_committed',
                                                    'verification_record_not_found')),)
        else:
            families = derive_evidence_families(protocols[0], files)
        # Keep the original aggregate paths for backward compatibility, but
        # qualify gaps against the PRIMARY family only. A WSD003 LOOKUP receipt
        # must not satisfy the primary study's receipt requirement.
        owned_receipts = {p for f in families for p in f.receipts}
        owned_verifications = {p for f in families for p in f.verification}
        unassigned_receipts = tuple(p for p in receipts if p not in owned_receipts)
        unassigned_verification = tuple(p for p in verification if p not in owned_verifications)
        auditors = tuple(p for p in files if Path(p).name in ('audit.py', 'audit_receipt.py', 'summarize.py')
                         or re.fullmatch(r'audit_[a-z0-9_]+\.py', Path(p).name))
        gaps = list(families[0].evidence_gaps)
        status = 'documented_experiment' if results else 'protocol_preflight_only'
        if not tests:
            gaps.append('no_experiment_tests_found')
        records.append(StudyRecord(key, study_id, protocols[0], results[0] if results else None,
                                   verification, receipts, tests, auditors, status, tuple(gaps),
                                   families, unassigned_receipts, unassigned_verification))
    return tuple(records)


def study_id_collisions(studies: tuple[StudyRecord, ...]) -> dict[str, tuple[str, ...]]:
    """Expose *all* source-derived EXP/WSD ID collisions without a second scan.

    A repeated study label does not equate original protocols, licensing,
    results, model quality, or evidence families; the directory is the ID.
    Takes caller-owned immutable StudyRecord objects, not a path/second walk.
    """
    if type(studies) is not tuple:
        raise TypeError("expected an immutable tuple of already-scanned study records")
    groups: dict[str, list[str]] = defaultdict(list)
    paths = set()
    for study in studies:
        if (type(study) is not StudyRecord
                or type(study.key) is not str or not STUDY.fullmatch(study.key)
                or type(study.study_id) is not str or not study.study_id):
            raise ValueError("invalid source-derived study identity")
        if study.key in paths:
            raise ValueError("duplicated source study directory")
        paths.add(study.key)
        groups[study.study_id].append(study.key)
    return {identity: tuple(sorted(paths))
            for identity, paths in sorted(groups.items())
            if len(paths) > 1}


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


def _review_target(root: Path, study: StudyRecord, evidence: str) -> str:
    """Resolve the single in-study reference to the original CHAREVID002 documents."""
    if study.key != 'experiments/indexed_char_evidence':
        return evidence
    # read_review still requires a study-local Markdown path. The scanner
    # separately checks both scoped docs and rejects linked paths. Neither
    # later native runs nor another study's results can replace this pair.
    if evidence != f'{study.key}/EVIDENCE.md':
        raise ValueError(f'{study.key}: expected the exact study evidence reference')
    reference = root / evidence
    primary = SCOPED_PRIMARY[study.key]
    protocol = hashlib.sha256((root / primary.protocol).read_bytes()).hexdigest()
    result = hashlib.sha256((root / primary.result).read_bytes()).hexdigest()
    expected = (f'# {primary.identity}\n\n'
                f'[Protocol](../../{primary.protocol}) `{protocol}`\n\n'
                f'[Preliminary results](../../{primary.result}) `{result}`\n')
    if reference.read_bytes() != expected.encode('utf-8'):
        raise ValueError(f'{study.key}: primary evidence reference or digest mismatch')
    return primary.result


def inventory(repo: Path, review_file: Path | None = None) -> dict[str, Any]:
    """Stable JSON-ready source-derived inventory; missing review is visible."""
    studies = scan_experiments(repo)
    root = repo.resolve(strict=True)
    file = review_file if review_file is not None else root / 'docs' / 'RESEARCH_REVIEW.json'
    if (file.is_symlink() or not file.is_file() or
            not file.resolve(strict=True).is_relative_to(root)):
        raise ValueError('review file must be a non-symlinked local repository file')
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
        expected_evidence = known[key].result or known[key].protocol
        # The reviewed lexical-exposure study has exactly one historical
        # WSD019 measurement and one transparently linked WSD020 secondary.
        # Its curated public landing may be the *secondary* result, but no
        # other experiment can claim a component/foreign family as primary.
        sanctioned_secondary = (
            ADMINISTRATIVE_SECONDARY.get(key) is not None
            and known[key].protocol == f"{key}/PROTOCOL_WSD019.md"
            and judgment['evidence'] == f"{key}/RESULTS_WSD020.md"
            and any(
                family.identity == 'WSD020'
                and family.role == 'secondary_study'
                and family.result == judgment['evidence']
                for family in known[key].evidence_families
            )
        )
        evidence = root / judgment['evidence']
        if (evidence.is_symlink() or not evidence.is_file() or
                not evidence.resolve(strict=True).is_relative_to(root)):
            raise ValueError(f'{key}: missing or symlinked curated evidence')
        target = _review_target(root, known[key], judgment['evidence'])
        if target != expected_evidence and not sanctioned_secondary:
            raise ValueError(f'{key}: curated evidence must reference its frozen primary result or preflight protocol')
    return {'schema_version': 1, 'source': 'local_git_checkout_files_only',
            'study_count': len(studies), 'evidence_family_count': sum(len(s.evidence_families) for s in studies),
            'numeric_collisions': numeric_collisions(studies),
            'study_id_collisions': study_id_collisions(studies),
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
        for identity, paths in result['study_id_collisions'].items():
            if identity.startswith('WSD'):
                print(f"{identity} collides: {', '.join(paths)}")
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
