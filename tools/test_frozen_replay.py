"""Offline regression controls for source-pinned and working-tree suites."""

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from frozen_replay import REPLAY_COMMITS, historical_modules
from research_ledger import scan_experiments
from verify_experiments import execute_plan, plans_from_record


class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.study = self.root / 'experiments' / 'example'
        self.study.mkdir(parents=True)
        for directory in ('src', 'tests', 'docs'):
            path = self.root / directory
            path.mkdir()
            (path / 'version').write_text('original')
        (self.study / 'PROTOCOL_001.md').write_text('synthetic')
        (self.study / 'receipt_001.json').write_text('{}')
        for module, version in (('test_audit', 'original'), ('test_live', 'current')):
            (self.study / (module + '.py')).write_text(
                'import unittest\nfrom pathlib import Path\n'
                'class Check(unittest.TestCase):\n'
                '    def test_source(self):\n'
                f'        self.assertEqual(Path("src/version").read_text(), {version!r})\n')
        self.git('init', '-q')
        self.revision = self.commit()
        self.source = self.root / 'src/version'
        self.source.write_text('current')
        self.head = self.commit()
        self.enterContext(patch.dict(REPLAY_COMMITS, example=self.revision))
        self.archive, self.current = plans_from_record(self.root, scan_experiments(self.root)[0])

    def git(self, *args):
        return subprocess.check_output(
            ['git', '-C', str(self.root), '-c', 'user.name=Fixture',
             '-c', 'user.email=fixture@example.org', *args], text=True).strip()

    def commit(self):
        self.git('add', '.')
        self.git('commit', '-qm', 'Fixture')
        return self.git('rev-parse', 'HEAD')

    def test_distinct_source_contexts_no_checkout_mutation(self):
        old = execute_plan(self.archive)
        now = execute_plan(self.current)
        self.assertEqual((old.status, now.status), ('PASS', 'PASS'))
        self.assertEqual((old.discovered_tests, now.discovered_tests), (1, 1))
        self.assertEqual(old.replay_commit, self.revision)
        self.assertIsNone(now.replay_commit)
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.head)
        self.assertEqual(self.git('status', '--porcelain'), '')

    def test_missing_revision_refuses_fallback(self):
        with patch.dict(REPLAY_COMMITS, example='0' * 40):
            result = execute_plan(self.archive)
        self.assertEqual((result.status, result.discovered_tests), ('FAIL', 0))

    def test_committed_receipt_drift_cannot_be_hidden_by_archive(self):
        (self.study / 'receipt_001.json').write_text('{"altered":true}')
        self.commit()
        result = execute_plan(self.archive)
        self.assertEqual(result.status, 'FAIL')
        self.assertIn('changed original study input', result.stderr_tail)

    def test_dirty_source_fails_before_replay(self):
        self.source.write_text('changed')
        self.assertEqual(execute_plan(self.archive).status, 'FAIL')
        self.assertEqual(self.source.read_text(), 'changed')


class DiscoveryTests(unittest.TestCase):
    def test_historical_and_live_modules_never_share_source_context(self):
        repo = Path(__file__).resolve().parents[1]
        records = {Path(r.key).name: r for r in scan_experiments(repo)}
        for name in ('adaptive_pair_fusion', 'contextual_variant_retrieval',
                     'siamese_lexical_embeddings', 'six_view_neural_fusion',
                     'swedish_ascii_variants', 'swedish_initial_sound',
                     'variant_source_agreement', 'exact_prefix_keys', 'source_only_lexical'):
            with self.subTest(study=name):
                frozen, *others = plans_from_record(repo, records[name])
                expected = {f'experiments.{name}.test_audit'}
                if name == 'exact_prefix_keys':
                    expected.add(f'experiments.{name}.test_audit_replay')
                if name == 'source_only_lexical':
                    expected.add(f'experiments.{name}.test_lexical_source_grid')
                    self.assertIn('experiments.source_only_lexical.test_current_grid',
                                  others[0].command)
                self.assertEqual(historical_modules(name), expected)
                self.assertEqual(set(frozen.command[2:]), expected)
                self.assertFalse(any(expected.intersection(p.command) for p in others))

    def test_real_inventory_has_disjoint_complete_test_plans(self):
        repo = Path(__file__).resolve().parents[1]
        records = {Path(r.key).name: r for r in scan_experiments(repo)}
        self.assertTrue(REPLAY_COMMITS.keys() <= records.keys())
        for name, record in records.items():
            with self.subTest(study=name):
                plans = plans_from_record(repo, record)
                self.assertTrue(plans)
                modules = [arg for p in plans for arg in p.command
                           if arg.startswith(f'experiments.{name}.')]
                expected = [f'experiments.{name}.{Path(t).stem}' for t in record.tests
                            if Path(t).parent.as_posix() == record.key]
                self.assertCountEqual(modules, expected)
                self.assertEqual(len(modules), len(set(modules)))
        self.assertEqual(records['historical_orthography'].study_id, 'HISTORTH001')
        self.assertEqual(records['semantic_inference'].study_id, 'SEM001')
        self.assertEqual(records['indexed_char_evidence'].study_id, 'CHAREVID002')
        self.assertIn('experiments/cross_layer_noisy_recovery/baseline_receipt.json',
                      records['cross_layer_noisy_recovery'].evidence_families[0].receipts)

    def test_indexed_study_refuses_linked_protocol_and_conflicting_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / 'experiments/indexed_char_evidence'
            folder.mkdir(parents=True)
            docs = root / 'docs'
            docs.mkdir()
            result = docs / 'CHAREVID002_PRELIMINARY_RESULTS.md'
            result.touch()
            protocol = docs / 'CHAREVID002_INDEXED_COMPARISON_PROTOCOL.md'
            protocol.symlink_to(result)
            with self.assertRaisesRegex(ValueError, 'linked evidence'):
                scan_experiments(root)
            protocol.unlink()
            protocol.touch()
            (folder / 'PROTOCOL_001.md').touch()
            with self.assertRaisesRegex(ValueError, 'mixed numbered'):
                scan_experiments(root)

    def test_fixture_cannot_redirect_second_test_to_another_study(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / 'experiments/factorized_context_roles'
            other = root / 'experiments/automatic_context_roles'
            target.mkdir(parents=True)
            other.mkdir()
            (target / 'PROTOCOL_061.md').touch()
            (other / 'PROTOCOL_060.md').touch()
            (target / 'test_audit.py').write_text(
                'import sys, unittest\nsys.path.insert(0, "experiments/automatic_context_roles")\n'
                'class First(unittest.TestCase):\n'
                '    def test_redirect(self): self.assertTrue(sys.path[0].endswith("automatic_context_roles"))\n')
            (other / 'test_experiment.py').write_text('raise AssertionError("wrong study")')
            (target / 'test_experiment.py').write_text(
                'import unittest\nclass Local(unittest.TestCase):\n'
                '    def test_origin(self): self.assertIn("factorized_context_roles", __name__)\n')
            record = next(r for r in scan_experiments(root) if r.study_id == 'EXP061')
            plan, = plans_from_record(root, record)
            outcome = execute_plan(plan)
            self.assertEqual((outcome.status, outcome.discovered_tests), ('PASS', 2))
