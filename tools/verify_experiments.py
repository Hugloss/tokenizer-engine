"""Run selected local experiment tests in independent, two-core processes.

Does not train models or download resources on import. The default CLI only
prints commands; even a complete test PASS cannot establish publisher rights.
"""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from queue import SimpleQueue
from dataclasses import dataclass, asdict, replace
import json
import os
from pathlib import Path
from tarfile import TarError
import re
import shlex
import shutil
import subprocess
import sys

from frozen_replay import REPLAY_COMMITS, replay_tree
from research_ledger import EMBEDDED_TESTS, PACKAGE_TEST_FALLBACK, StudyRecord, scan_experiments

MODULE_COMMAND = (sys.executable, '-m', 'unittest', '-v')
CHECKPOINT_STUDIES = frozenset(('automatic_context_roles', 'factorized_context_roles'))
EXP005 = 'component_semantics'
EXP005_AUDIT = f'experiments.{EXP005}.test_summarize'

# Extra modules are consulted only when their experiment is explicitly selected.
# Generic fixture/audit imports must NOT search all experiment directories.
DEPENDENCIES = {
    'compiled_byte_matching': ('finite_state_byte_dp', 'causal_byte_accounting'),
    'finite_state_byte_dp': ('causal_byte_accounting',),
    'root_connectivity': ('real_swedish',),
    'marker_free_compounds': ('compound_lattice',),
    'sentencepiece_compounds': ('compound_lattice',),
}
UNITS = re.compile(r'Ran\s+(\d+)\s+tests?\s+in\s+', re.IGNORECASE)
SKIPS = re.compile(r'\bskipped\s*=\s*(\d+)\b')


@dataclass(frozen=True)
class TestPlan:
    study: str
    command: tuple[str, ...]
    pythonpath: tuple[str, ...]
    root: str


@dataclass(frozen=True)
class TestReceipt:
    study: str
    status: str  # PASS, PARTIAL, FAIL, TIMEOUT; no status for unexecuted plans
    discovered_tests: int
    skips: int
    returncode: int | None
    affinity: tuple[int, ...]
    stdout_tail: str
    stderr_tail: str
    replay_commit: str | None = None
    emulated_skx: bool = False



def plan_from_record(repo: Path, record: StudyRecord, *,
                     public_suite: bool = False) -> TestPlan:
    """Plan from a *previously inventoried* immutable source record.

    The caller owns the scan and may reuse the same records across consumers.
    Check file identity/containment again without redoing source discovery.
    Public package tests can be planned independently of experiment-local tests.
    """
    if type(record) is not StudyRecord or type(public_suite) is not bool:
        raise TypeError('expected StudyRecord and boolean public_suite')
    root = repo.resolve(strict=True)
    exp_root = root / 'experiments'
    if not exp_root.is_dir() or exp_root.is_symlink():
        raise ValueError('experiments root must be an ordinary local directory')
    if not re.fullmatch(r'experiments/[a-z][a-z0-9_]*', record.key):
        raise ValueError('invalid recorded study directory')
    study = Path(record.key).name
    directory = root / record.key
    if (not directory.is_dir() or directory.is_symlink() or
            not directory.resolve(strict=True).is_relative_to(root)):
        raise ValueError('missing or non-local recorded experiment')
    for relative in record.tests:
        target = root / relative
        if (Path(relative).is_absolute() or '..' in Path(relative).parts
                or target.is_symlink() or not target.is_file()
                or not target.resolve(strict=True).is_relative_to(root)):
            raise ValueError('recorded test path missing, linked or non-local')
    local = tuple(p for p in record.tests if Path(p).parent.as_posix() == record.key)
    fallback = PACKAGE_TEST_FALLBACK.get(study)
    has_public = fallback is not None and fallback in record.tests
    if public_suite or not local:
        if not has_public:
            raise ValueError('record has no package-level focused tests')
        target = root / fallback
        if target.parent.is_symlink():
            raise ValueError('symlinked package-level test directory')
        name = f'{study}@public' if public_suite and local else study
        return TestPlan(name, (sys.executable, '-m', 'unittest', 'discover',
                              '-s', str(target.parent), '-p', target.name, '-v'),
                        (str(root / 'src'),), str(root))
    return _local_plan(root, study, tuple(root / name for name in local))


def plans_from_record(repo: Path, record: StudyRecord) -> tuple[TestPlan, ...]:
    """Expose *all* selected suites, including both WSD003 source and API tests."""
    first = plan_from_record(repo, record)
    plans = list(_split_replay(first))
    has_local = any(Path(p).parent.as_posix() == record.key for p in record.tests)
    fallback = PACKAGE_TEST_FALLBACK.get(Path(record.key).name)
    if has_local and fallback in record.tests:
        plans.append(plan_from_record(repo, record, public_suite=True))
    return tuple(plans)


def _split_replay(plan: TestPlan) -> tuple[TestPlan, ...]:
    """Only historical evidence tests require the old implementation."""
    if plan.study not in REPLAY_COMMITS:
        return (plan,)
    modules = plan.command[len(MODULE_COMMAND):]
    audit = f'experiments.{plan.study}.test_audit'
    frozen = {audit}
    if plan.study == 'source_only_lexical':
        # The grid itself is pinned in the EXP022 source inventory.
        frozen.add('experiments.source_only_lexical.test_lexical_source_grid')
    if not frozen.issubset(modules):
        # Planning can inspect incomplete trees. Replay will reject missing files.
        return (plan,)
    current = tuple(m for m in modules if m not in frozen)
    if not current:
        return (plan,)
    return (replace(plan, command=MODULE_COMMAND + tuple(sorted(frozen))),
            replace(plan, study=plan.study + '@current', command=MODULE_COMMAND + current))


def plan_test(repo: Path, study: str) -> TestPlan:
    """Export the precise import order/command; no module import or fitting."""
    if type(study) is not str or not re.fullmatch(r'[a-z][a-z0-9_]*', study):
        raise ValueError('invalid study name')
    root = repo.resolve(strict=True)
    exp_root = root / 'experiments'
    if not exp_root.is_dir() or exp_root.is_symlink():
        raise ValueError('experiments root must be an ordinary local directory')
    directory = exp_root / study
    if (not directory.is_dir() or directory.is_symlink() or
            not directory.resolve(strict=True).is_relative_to(root)):
        raise ValueError('unknown or non-local experiment directory')
    tests = tuple(sorted(directory.glob('test_*.py')))
    tests += tuple(directory / name for name in EMBEDDED_TESTS.get(study, ())
                   if (directory / name).exists())
    if any(t.is_symlink() or not t.is_file() or
           not t.resolve(strict=True).is_relative_to(root) for t in tests):
        raise ValueError('symlinked or non-local test file forbidden')
    if not tests:
        fallback = PACKAGE_TEST_FALLBACK.get(study)
        target = root / fallback if fallback else None
        if (target is None or not target.is_file() or target.is_symlink() or
                not target.resolve(strict=True).is_relative_to(root) or
                target.parent.is_symlink()):
            raise ValueError('experiment has no focused test files')
        return TestPlan(study, (sys.executable,'-m','unittest','discover',
                                 '-s',str(target.parent),'-p',target.name,'-v'),
                        (str(root / 'src'),), str(root))
    return _local_plan(root, study, tests)


def _local_plan(root: Path, study: str, tests: tuple[Path, ...]) -> TestPlan:
    directory = root / 'experiments' / study
    imports = [directory]
    for dependency in DEPENDENCIES.get(study, ()):
        extra = root / 'experiments' / dependency
        if (not extra.is_dir() or extra.is_symlink() or
                not extra.resolve(strict=True).is_relative_to(root)):
            raise ValueError(f'missing or non-local dependency: {dependency}')
        imports.append(extra)
    imports.append(root / 'src')
    # Resolve each test by its full name. EXP061 loads the local audit
    # before its fixtures prepend EXP060, which has identically named tests.
    modules = []
    for path in sorted(tests):
        if (not path.stem.isidentifier() or
                (not path.name.startswith('test_') and path.name not in EMBEDDED_TESTS.get(study, ()))):
            raise ValueError('invalid research test module')
        modules.append(f'experiments.{study}.{path.stem}')
    if study == EXP005:
        required = {EXP005_AUDIT, f'experiments.{study}.test_fixture',
                    f'experiments.{study}.test_benchmark', f'experiments.{study}.test_receipt_inputs'}
        if not required.issubset(modules):
            raise ValueError('incomplete EXP005 test inventory')
    return TestPlan(study, (*MODULE_COMMAND, *modules),
                    tuple(str(x) for x in imports), str(root))


def _profile_plan(plan: TestPlan, profile: str) -> TestPlan:
    """Partition before execution. Never reinterpret a skip or a failure."""
    if profile == 'full' or plan.study != EXP005:
        return plan
    modules = plan.command[len(MODULE_COMMAND):]
    if profile == 'exp005-history':
        selected = (EXP005_AUDIT,)
    elif profile == 'development':
        selected = tuple(m for m in modules if m != EXP005_AUDIT)
    else:
        raise ValueError('unknown experiment profile')
    if not selected or EXP005_AUDIT not in modules:
        raise ValueError('missing EXP005 controls')
    return replace(plan, study=f'{EXP005}@{profile}', command=MODULE_COMMAND + selected)


def execute_plan(plan: TestPlan, *, hash_seed: str = '0', timeout: int = 120,
                 affinity: tuple[int, ...] | None = None,
                 skx_emulator: Path | None = None) -> TestReceipt:
    """Refuse to call zero tests or skipped tests a complete pass."""
    if type(timeout) is not int or not 1 <= timeout <= 3600:
        raise ValueError('invalid per-suite timeout')
    if type(hash_seed) is not str or not hash_seed.isdigit():
        raise ValueError('hash seed must be a nonnegative integer string')
    if affinity is None:
        available = sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else []
        affinity = tuple(available[:2])
    if len(affinity) != 2 or any(type(c) is not int or c < 0 for c in affinity) or affinity[0] == affinity[1]:
        raise ValueError('exactly two distinct CPU cores required')
    if not shutil.which('taskset'):
        raise RuntimeError('local two-core taskset required to execute tests')
    revision = REPLAY_COMMITS.get(plan.study)
    if revision:
        try:
            with replay_tree(Path(plan.root), plan.study) as root:
                replay = plan_test(root, plan.study)
                if replay.command != plan.command:
                    replay = _split_replay(replay)[0]
                    if replay.command != plan.command:
                        raise ValueError('historical test selection changed')
                result = _run(replay, affinity, hash_seed, timeout, ())
                return replace(result, replay_commit=revision)
        except (OSError, TarError, ValueError, subprocess.SubprocessError) as exc:
            return TestReceipt(plan.study, 'FAIL', 0, 0, None, affinity, '',
                               f'Cannot verify pinned source: {exc}', revision)
    prefix = _emulator_prefix(plan.study, skx_emulator)
    result = _run(plan, affinity, hash_seed, timeout, prefix)
    return replace(result, emulated_skx=bool(prefix))


def _emulator_prefix(study, executable):
    if executable is None or study not in CHECKPOINT_STUDIES:
        return ()
    return (str(executable.resolve(strict=True)), '-skx', '--')


def _run(plan, affinity, hash_seed, timeout, prefix):
    env = os.environ.copy()
    env.update({'PYTHONPATH':os.pathsep.join(plan.pythonpath), 'PYTHONHASHSEED':hash_seed,
                'PYTHONDONTWRITEBYTECODE':'1', 'OMP_NUM_THREADS':'2',
                'OPENBLAS_NUM_THREADS':'2', 'MKL_NUM_THREADS':'2', 'NUMEXPR_NUM_THREADS':'2'})
    cmd = ('taskset','-c',','.join(str(v) for v in affinity),*prefix,*plan.command)
    try:
        completed = subprocess.run(cmd,cwd=plan.root,env=env,capture_output=True,
                                   text=True,timeout=timeout,check=False)
    except subprocess.TimeoutExpired as exc:
        return TestReceipt(plan.study,'TIMEOUT',0,0,None,affinity,
                           str(exc.stdout or '')[-4000:],str(exc.stderr or '')[-4000:])
    output = completed.stdout + '\n' + completed.stderr
    matches = UNITS.findall(output)
    count = int(matches[-1]) if len(matches)==1 else 0
    skips = [int(x) for x in SKIPS.findall(output)]
    skip_count = skips[-1] if skips else 0
    status = ('PASS' if completed.returncode==0 and count>0 and skip_count==0 else
              'PARTIAL' if completed.returncode==0 and count>0 and skip_count>0 else 'FAIL')
    return TestReceipt(plan.study,status,count,skip_count,completed.returncode,affinity,
                       completed.stdout[-4000:],completed.stderr[-4000:])


def _execute_plans(plans, args):
    options = dict(hash_seed=args.hash_seed, timeout=args.timeout,
                   skx_emulator=args.skx_emulator)
    if args.jobs == 1:
        return [execute_plan(plan, **options) for plan in plans]

    # Only the parent schedules. Every study still runs in a fresh subprocess
    # with its own deadline, pinned replay tree and two numerical threads.
    cpus = sorted(os.sched_getaffinity(0))
    if 2 * args.jobs > len(cpus):
        raise ValueError('each job requires two available CPUs')
    available = SimpleQueue()
    for i in range(0, 2 * args.jobs, 2):
        available.put((cpus[i], cpus[i + 1]))

    def run(plan):
        pair = available.get()
        try:
            return execute_plan(plan, affinity=pair, **options)
        finally:
            available.put(pair)

    # map preserves the reviewed inventory order, including failed receipts.
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        return list(pool.map(run, plans))


def main(argv=None):
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path(__file__).parents[1])
    parser.add_argument('--study',action='append',default=[])
    parser.add_argument('--profile', choices=('full', 'development', 'exp005-history'),
                        default='full', help='development excludes only the EXP005 raw '
                        'receipt audit; exp005-history runs only that audit')
    parser.add_argument('--run',action='store_true',help='explicitly execute selected tests locally')
    parser.add_argument('--timeout',type=int,default=120)
    parser.add_argument('--jobs', type=int, default=1,
                        help='parallel development plans, each with a separate CPU pair')
    parser.add_argument('--hash-seed',default='0')
    parser.add_argument('--skx-emulator', type=Path,
                        help='local Intel SDE executable for exact EXP060/061 replay only')
    parser.add_argument('--output',type=Path,default=None)
    args=parser.parse_args(argv)
    if args.jobs < 1 or (args.jobs > 1 and args.profile != 'development'):
        parser.error('jobs must be positive and parallelism is for development only')
    # Scan source metadata only once, then reuse the explicit immutable records.
    source_records = scan_experiments(args.repo)
    by_name = {Path(s.key).name: s for s in source_records}
    requested = list(dict.fromkeys(args.study)) or list(by_name)
    if args.profile == 'exp005-history':
        if args.study and requested != [EXP005]:
            parser.error('exp005-history applies only to component_semantics')
        requested = [EXP005]
    if any(n not in by_name for n in requested):
        parser.error('unknown study requested')
    plans = [_profile_plan(plan, args.profile) for name in requested
             for plan in plans_from_record(args.repo, by_name[name])]
    if not plans:
        parser.error('no experiment tests selected')
    if args.profile == 'development' and EXP005 in requested:
        print('Development only. EXP005 historical qualification NOT RUN.')
    if not args.run:
        for p in plans:
            source = REPLAY_COMMITS.get(p.study, 'working tree')
            paths = os.pathsep.join(p.pythonpath)
            if p.study in REPLAY_COMMITS:
                paths = paths.replace(p.root, '<temporary checkout>')
            command = _emulator_prefix(p.study, args.skx_emulator) + p.command
            print(f"DRY RUN {p.study} [{source}]: PYTHONPATH={shlex.quote(paths)} {shlex.join(command)}")
        return 0
    results = _execute_plans(plans, args)
    if args.output is not None:
        if args.output.exists():
            parser.error('refuse to overwrite existing test receipt')
        args.output.parent.mkdir(exist_ok=True,parents=True)
        with args.output.open('x',encoding='utf-8') as fp:
            json.dump([asdict(r) for r in results],fp,ensure_ascii=False,indent=2)
            fp.write('\n')
    for result in results:
        source = result.replay_commit or ('SKX emulation' if result.emulated_skx else 'working tree')
        print(f'{result.study}: {result.status}, {result.discovered_tests} tests, '
              f'{result.skips} skips [{source}]')
        if result.study == f'{EXP005}@exp005-history' and result.status != 'PASS':
            print('EXP005 history unqualified. Check the original receipts and EXP005_ARCHIVE.',
                  file=sys.stderr)
    return 0 if all(r.status=='PASS' for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
