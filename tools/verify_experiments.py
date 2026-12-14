"""Run selected local experiment tests in independent, two-core processes.

Does not train models or download resources on import. The default CLI only
prints commands; even a complete test PASS cannot establish publisher rights.
"""

from argparse import ArgumentParser
from dataclasses import dataclass, asdict
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from research_ledger import PACKAGE_TEST_FALLBACK, StudyRecord, scan_experiments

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
    imports = [directory]
    for dependency in DEPENDENCIES.get(study, ()):
        extra = root / 'experiments' / dependency
        if (not extra.is_dir() or extra.is_symlink() or
                not extra.resolve(strict=True).is_relative_to(root)):
            raise ValueError(f'missing or non-local dependency: {dependency}')
        imports.append(extra)
    imports.append(root / 'src')
    return TestPlan(study, (sys.executable, '-m', 'unittest', 'discover',
                            '-s', str(directory), '-p', 'test_*.py', '-v'),
                    tuple(str(x) for x in imports), str(root))


def plans_from_record(repo: Path, record: StudyRecord) -> tuple[TestPlan, ...]:
    """Expose *all* selected suites, including both WSD003 source and API tests."""
    first = plan_from_record(repo, record)
    has_local = any(Path(p).parent.as_posix() == record.key for p in record.tests)
    fallback = PACKAGE_TEST_FALLBACK.get(Path(record.key).name)
    if has_local and fallback in record.tests:
        return first, plan_from_record(repo, record, public_suite=True)
    return (first,)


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
    tests = tuple(directory.glob('test_*.py'))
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
    imports = [directory]
    for dependency in DEPENDENCIES.get(study, ()):
        extra = root / 'experiments' / dependency
        if not extra.is_dir() or extra.is_symlink():
            raise ValueError(f'missing explicit dependency: {dependency}')
        imports.append(extra)
    imports.append(root / 'src')
    return TestPlan(study, (sys.executable,'-m','unittest','discover',
                             '-s',str(directory),'-p','test_*.py','-v'),
                    tuple(str(x) for x in imports), str(root))


def execute_plan(plan: TestPlan, *, hash_seed: str = '0', timeout: int = 120,
                 affinity: tuple[int, ...] | None = None) -> TestReceipt:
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
    env = os.environ.copy()
    env.update({'PYTHONPATH':os.pathsep.join(plan.pythonpath), 'PYTHONHASHSEED':hash_seed,
                'PYTHONDONTWRITEBYTECODE':'1', 'OMP_NUM_THREADS':'2',
                'OPENBLAS_NUM_THREADS':'2', 'MKL_NUM_THREADS':'2', 'NUMEXPR_NUM_THREADS':'2'})
    cmd = ('taskset','-c',','.join(str(v) for v in affinity),*plan.command)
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


def main(argv=None):
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path(__file__).parents[1])
    parser.add_argument('--study',action='append',default=[])
    parser.add_argument('--run',action='store_true',help='explicitly execute selected tests locally')
    parser.add_argument('--timeout',type=int,default=120)
    parser.add_argument('--hash-seed',default='0')
    parser.add_argument('--output',type=Path,default=None)
    args=parser.parse_args(argv)
    # Scan source metadata only once, then reuse the explicit immutable records.
    source_records = scan_experiments(args.repo)
    by_name = {Path(s.key).name: s for s in source_records}
    requested = args.study or list(by_name)
    if any(n not in by_name for n in requested):
        parser.error('unknown study requested')
    plans = [plan for name in requested
             for plan in plans_from_record(args.repo, by_name[name])]
    if not args.run:
        for p in plans:
            print(f"DRY RUN {p.study}: PYTHONPATH={os.pathsep.join(p.pythonpath)} {' '.join(p.command)}")
        return 0
    results = [execute_plan(p,hash_seed=args.hash_seed,timeout=args.timeout) for p in plans]
    if args.output is not None:
        if args.output.exists():
            parser.error('refuse to overwrite existing test receipt')
        args.output.parent.mkdir(exist_ok=True,parents=True)
        with args.output.open('x',encoding='utf-8') as fp:
            json.dump([asdict(r) for r in results],fp,ensure_ascii=False,indent=2)
            fp.write('\n')
    for result in results:
        print(f'{result.study}: {result.status}, {result.discovered_tests} tests, {result.skips} skips')
    return 0 if all(r.status=='PASS' for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
