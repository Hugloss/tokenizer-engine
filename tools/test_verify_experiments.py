"""Prove same-name tests run in independent processes with honest statuses."""

from pathlib import Path
import os
import tempfile
import unittest
from verify_experiments import execute_plan, plan_test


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


if __name__ == '__main__':
    unittest.main()
