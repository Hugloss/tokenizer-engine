"""Prove same-name tests run in independent processes with honest statuses."""

from pathlib import Path
from threading import Barrier
import json
import os
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch
from research_ledger import scan_experiments
from verify_experiments import main, execute_plan, plan_from_record, plans_from_record, plan_test


def create_suite(root,name,*,body):
    path=root/'experiments'/name
    path.mkdir(parents=True,exist_ok=True)
    (root/'src').mkdir(exist_ok=True)
    (path/'test_audit.py').write_text(body)
    (path/'PROTOCOL_016.md').write_text('fictional prefit protocol')
    return path


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        (self.root/'experiments').mkdir()

    def _two_cpus(self):
        return tuple(sorted(os.sched_getaffinity(0))[:2])

    def test_parallel_development_keeps_disjoint_cores_and_every_receipt(self):
        for name in ('alpha', 'beta'):
            create_suite(self.root, name, body='import unittest\n')
        output = self.root / 'parallel.json'
        started = Barrier(2, timeout=10)

        def worker(plan, *, affinity, **options):
            from verify_experiments import TestReceipt
            started.wait()
            status = 'FAIL' if plan.study == 'alpha' else 'PASS'
            return TestReceipt(plan.study, status, 1, 0, int(status == 'FAIL'),
                               affinity, '', '')

        args = ['--repo', str(self.root), '--run', '--profile', 'development',
                '--jobs', '2', '--output', str(output)]
        with patch('os.sched_getaffinity', return_value={1, 3, 5, 7}), \
                patch('verify_experiments.execute_plan', side_effect=worker):
            self.assertEqual(main(args), 1)
        rows = json.loads(output.read_text())
        self.assertEqual([(r['study'], r['status']) for r in rows],
                         [('alpha', 'FAIL'), ('beta', 'PASS')])
        self.assertEqual({tuple(r['affinity']) for r in rows}, {(1, 3), (5, 7)})

    def test_parallel_jobs_never_share_a_pair_or_change_historical_profiles(self):
        create_suite(self.root, 'alpha', body='import unittest\n')
        args = ['--repo', str(self.root), '--run', '--jobs', '2']
        with patch('os.sched_getaffinity', return_value={0, 1}), \
                patch('verify_experiments.execute_plan') as run:
            with self.assertRaisesRegex(ValueError, 'two available CPUs'):
                main(args + ['--profile', 'development'])
            with self.assertRaises(SystemExit):
                main(args)
            with self.assertRaises(SystemExit):
                main(args + ['--profile', 'exp005-history'])
            run.assert_not_called()

    def test_isolated_duplicate_test_audit_modules_both_pass(self):
        a="import unittest\nclass Check(unittest.TestCase):\n def test_a(self): self.assertEqual('a','a')\n"
        b="import unittest\nclass Check(unittest.TestCase):\n def test_b(self): self.assertEqual('b','b')\n"
        create_suite(self.root,'alpha',body=a)
        create_suite(self.root,'beta',body=b)
        x=execute_plan(plan_test(self.root,'alpha'),affinity=self._two_cpus())
        y=execute_plan(plan_test(self.root,'beta'),affinity=self._two_cpus())
        self.assertEqual((x.status,y.status,x.discovered_tests,y.discovered_tests),('PASS','PASS',1,1))
        self.assertNotEqual(plan_test(self.root,'alpha').pythonpath[0],
                            plan_test(self.root,'beta').pythonpath[0])

    def _exp005(self):
        study = create_suite(self.root, 'component_semantics', body='import unittest\n')
        (study / 'test_audit.py').unlink()
        for name in ('fixture', 'benchmark', 'receipt_inputs', 'another'):
            (study / f'test_{name}.py').write_text(
                'import unittest\nclass C(unittest.TestCase):\n    def test_case(self): pass\n')
        (study / 'test_summarize.py').write_text(
            'import unittest\nclass History(unittest.TestCase):\n'
            '    @classmethod\n    def setUpClass(cls): raise unittest.SkipTest("absent archive")\n'
            '    def test_grid(self): pass\n')
        return study

    def test_exp005_development_is_a_distinct_scope_and_full_stays_strict(self):
        study = self._exp005()
        for flags, code, name, status, count in (
            ([], 1, 'component_semantics', 'PARTIAL', 4),
            (['--profile', 'development'], 0, 'component_semantics@development', 'PASS', 4),
            (['--profile', 'exp005-history'], 1, 'component_semantics@exp005-history', 'FAIL', 0),
        ):
            with self.subTest(flags=flags):
                path = self.root / (name + '.json')
                self.assertEqual(main(['--repo', str(self.root), '--run',
                                       '--output', str(path), *flags]), code)
                row, = json.loads(path.read_text())
                self.assertEqual((row['study'], row['status'], row['discovered_tests']),
                                 (name, status, count))
                self.assertEqual(row['skips'], int(code != 0))
        (study / 'test_summarize.py').unlink()
        with self.assertRaisesRegex(ValueError, 'incomplete EXP005'):
            main(['--repo', str(self.root), '--profile', 'development'])

    def test_exp005_profiles_partition_the_default_modules_once(self):
        study = self._exp005()
        (study / 'test_summarize.py').write_text(
            'import unittest\nclass History(unittest.TestCase):\n    def test_grid(self): pass\n')
        counts = {}
        for profile in ('development', 'exp005-history', 'full'):
            path = self.root / (profile + '.json')
            self.assertEqual(main(['--repo', str(self.root), '--run', '--profile', profile,
                                   '--output', str(path)]), 0)
            row, = json.loads(path.read_text())
            counts[profile] = row['discovered_tests']
            self.assertEqual('test_grid' in row['stderr_tail'], profile != 'development')
        self.assertEqual(counts, {'development': 4, 'exp005-history': 1, 'full': 5})

    def test_development_never_tolerates_unrelated_failures_or_skips(self):
        study = self._exp005()
        args = ['--repo', str(self.root), '--run', '--profile', 'development']
        (study / 'test_another.py').write_text('raise RuntimeError("broken control")\n')
        self.assertEqual(main(args), 1)
        (study / 'test_another.py').write_text('import unittest\n')
        create_suite(self.root, 'other', body=(
            'import unittest\nclass C(unittest.TestCase):\n'
            '    def test_skipped(self): self.skipTest("missing")\n'))
        self.assertEqual(main(args), 1)

    def test_no_tests_is_failure_not_pass(self):
        create_suite(self.root,'alpha',body='import unittest\n')
        x=execute_plan(plan_test(self.root,'alpha'),affinity=self._two_cpus())
        self.assertEqual((x.status,x.discovered_tests),('FAIL',0))

    def test_skipped_test_is_partial_not_qualified(self):
        test='import unittest\nclass C(unittest.TestCase):\n @unittest.skip("optional")\n def test_a(self): pass\n'
        create_suite(self.root,'alpha',body=test)
        x=execute_plan(plan_test(self.root,'alpha'),affinity=self._two_cpus())
        self.assertEqual((x.status,x.skips,x.discovered_tests),('PARTIAL',1,1))

    def test_symlinked_test_file_is_never_executed(self):
        path=create_suite(self.root,'alpha',body='import unittest\n')
        old=path/'test_audit.py';old.unlink()
        original=self.root/'safe-file.py';original.write_text('import unittest\n')
        old.symlink_to(original)
        with self.assertRaisesRegex(ValueError,'symlinked'):
            plan_test(self.root,'alpha')

    def test_malformed_study_and_missing_tests_rejected(self):
        create_suite(self.root,'alpha',body='import unittest')
        for bad in ('../etc','A','alpha/other',''):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                plan_test(self.root,bad)
        (self.root/'experiments'/'alpha'/'test_audit.py').unlink()
        with self.assertRaisesRegex(ValueError,'no focused'):
            plan_test(self.root,'alpha')

    def test_explicit_research_dependency_paths_are_stable(self):
        create_suite(self.root,'compiled_byte_matching',body='import unittest\n')
        create_suite(self.root,'finite_state_byte_dp',body='import unittest\n')
        create_suite(self.root,'causal_byte_accounting',body='import unittest\n')
        plan=plan_test(self.root,'compiled_byte_matching')
        self.assertEqual([Path(x).name for x in plan.pythonpath],
                         ['compiled_byte_matching','finite_state_byte_dp',
                          'causal_byte_accounting','src'])

    def test_missing_skipped_and_failed_suites_do_not_hide_the_healthy_one(self):
        def body(line):
            return "import unittest\nclass C(unittest.TestCase):\n    def test_a(self): " + line + "\n"

        create_suite(self.root, 'healthy', body=body("pass"))
        create_suite(self.root, 'partial', body=body('self.skipTest("optional asset")'))
        create_suite(self.root, 'broken', body=body('self.fail("broken")'))
        empty = create_suite(self.root, 'empty', body=body("pass"))
        (empty / "test_empty.py").write_text("import unittest\n")
        absent = create_suite(self.root, 'absent', body=body("pass"))
        (absent / "test_audit.py").unlink()
        report = self.root / "summary.json"
        receipts = self.root / "receipts.json"
        args = ['--repo', str(self.root), '--run', '--summary', str(report),
                '--output', str(receipts)]
        for name in ('healthy', 'partial', 'broken', 'empty', 'absent', 'unknown'):
            args.extend(('--study', name))
        self.assertEqual(main(args), 1)
        result = json.loads(report.read_text())
        self.assertEqual(result["passed"], ["healthy"])
        self.assertEqual(result["failed"], ["broken", "empty"])
        self.assertEqual(result["skipped"], {"partial": 1})
        self.assertEqual(result["missing"], ["absent", "unknown", "experiments.empty.test_empty"])
        self.assertEqual(result["executed"], ["healthy", "partial", "broken", "empty"])
        self.assertEqual(result["tests_run"], 4)
        self.assertEqual(json.loads(receipts.read_text())[1]["skip_reasons"], ["optional asset"])

    def test_absent_receipt_cannot_produce_a_green_run(self):
        create_suite(self.root, 'alpha', body='import unittest\n')
        report = self.root / 'summary.json'
        with patch('verify_experiments._execute_plans', return_value=[]):
            self.assertEqual(main(['--repo', str(self.root), '--run',
                                   '--summary', str(report)]), 1)
        self.assertEqual(json.loads(report.read_text())['missing'], ['alpha'])

    def test_public_package_fallback_runs_only_selected_test(self):
        path=self.root/'experiments'/'compound_snapshots'
        path.mkdir(parents=True)
        (self.root/'src').mkdir()
        fallback=self.root/'tests'/'test_compound_snapshot.py'
        fallback.parent.mkdir()
        fallback.write_text('import unittest\nclass C(unittest.TestCase):\n def test_valid(self): self.assertTrue(True)\n')
        plan=plan_test(self.root,'compound_snapshots')
        self.assertEqual(Path(plan.pythonpath[0]).name,'src')
        self.assertEqual(plan.command[-3:], ('-p','test_compound_snapshot.py','-v'))
        result=execute_plan(plan,affinity=self._two_cpus())
        self.assertEqual((result.status,result.discovered_tests),('PASS',1))

    def test_checkpoint_runtime_is_explicit_and_study_local(self):
        import sys
        python = self.root / 'isolated-python'
        python.symlink_to(sys.executable)
        for study in ('automatic_context_roles', 'factorized_context_roles', 'alpha'):
            expected = sys.executable if study == 'alpha' else str(python)
            create_suite(self.root, study, body=(
                'import sys, unittest\nclass C(unittest.TestCase):\n'
                f' def test_runtime(self): self.assertEqual(sys.executable, {expected!r})\n'))
            plan = plan_test(self.root, study)
            result = execute_plan(plan, checkpoint_python=python, affinity=self._two_cpus())
            self.assertEqual(result.status, 'PASS', result.stderr_tail)
            self.assertEqual(result.module_counts, ((f'experiments.{study}.test_audit', 1),))
        python.unlink()
        with self.assertRaisesRegex(ValueError, 'checkpoint interpreter'):
            execute_plan(plan_test(self.root, 'automatic_context_roles'),
                         checkpoint_python=python, affinity=self._two_cpus())

    def test_syntax_error_fails_not_qualified(self):
        create_suite(self.root,'alpha',body='import unittest\nclass C(\n')
        result=execute_plan(plan_test(self.root,'alpha'),affinity=self._two_cpus())
        self.assertEqual(result.status,'FAIL')
        self.assertNotEqual(result.returncode,0)

    def test_import_path_is_transparent_not_global_all_experiments(self):
        create_suite(self.root,'alpha',body='import unittest\n')
        create_suite(self.root,'beta',body='import unittest\n')
        plan=plan_test(self.root,'alpha')
        self.assertEqual(len(plan.pythonpath),2)
        self.assertIn('experiments/alpha',plan.pythonpath[0])
        self.assertNotIn('experiments/beta',':'.join(plan.pythonpath))

    def test_invalid_budget_affinity_or_hashseed_rejected(self):
        create_suite(self.root,'alpha',body='import unittest\n')
        plan=plan_test(self.root,'alpha')
        with self.assertRaises(ValueError):execute_plan(plan,affinity=(0,0))
        with self.assertRaises(ValueError):execute_plan(plan,affinity=(0,1),timeout=0)
        with self.assertRaises(ValueError):execute_plan(plan,affinity=(0,1),hash_seed='not_an_int')


    def test_inventory_record_reuse_preserves_both_wsd003_test_suites(self):
        create_suite(self.root, 'sense_lexicon', body=(
            'import unittest\nclass C(unittest.TestCase):\n'
            ' def test_local(self): self.assertTrue(True)\n'))
        public = self.root / 'tests' / 'test_sense_lexicon.py'
        public.parent.mkdir()
        public.write_text(
            'import unittest\nclass C(unittest.TestCase):\n'
            ' def test_public(self): self.assertTrue(True)\n')
        record = scan_experiments(self.root)[0]
        self.assertIn('tests/test_sense_lexicon.py', record.tests)
        # A caller owning its source record must not implicitly rescan it.
        with patch.object(Path, 'rglob', side_effect=AssertionError('duplicate source scan')):
            plans = plans_from_record(self.root, record)
        self.assertEqual(len(plans), 2)
        self.assertEqual([p.study for p in plans],
                         ['sense_lexicon', 'sense_lexicon@public'])
        self.assertEqual([p.pythonpath[0].split('/')[-1] for p in plans],
                         ['sense_lexicon', 'src'])
        qualified = [execute_plan(p, affinity=self._two_cpus()) for p in plans]
        self.assertEqual([(r.status, r.discovered_tests) for r in qualified],
                         [('PASS', 1), ('PASS', 1)])

    def test_record_plan_rejects_external_or_stale_test_paths(self):
        create_suite(self.root, 'alpha', body='import unittest\n')
        record = scan_experiments(self.root)[0]
        with self.assertRaisesRegex(ValueError, 'recorded test path'):
            plan_from_record(self.root, replace(record, tests=('../../external.py',)))
        (self.root / record.tests[0]).unlink()
        with self.assertRaisesRegex(ValueError, 'recorded test path'):
            plan_from_record(self.root, record)

    def test_exp_root_symlink_rejected_by_both_planning_routes(self):
        create_suite(self.root, 'alpha', body='import unittest\n')
        record = scan_experiments(self.root)[0]
        exp = self.root / 'experiments'
        saved = self.root / 'saved_experiments'
        exp.rename(saved)
        exp.symlink_to(saved, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'experiments root'):
            plan_test(self.root, 'alpha')
        with self.assertRaisesRegex(ValueError, 'experiments root'):
            plan_from_record(self.root, record)

    def test_no_public_suite_fabricated_when_absent(self):
        create_suite(self.root, 'alpha', body='import unittest\n')
        record = scan_experiments(self.root)[0]
        self.assertEqual(len(plans_from_record(self.root, record)), 1)
        with self.assertRaisesRegex(ValueError, 'package-level'):
            plan_from_record(self.root, record, public_suite=True)


if __name__ == '__main__':
    unittest.main()
