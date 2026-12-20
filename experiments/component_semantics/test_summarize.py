"""Independent receipt-auditor controls; executed after EXP005 fitting."""

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from summarize import ROOT, audit, SOURCE_COMMIT
from receipt_inputs import receipt_pins, unpack_verified


class SummaryAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = ROOT / 'receipts'
        archive_sha, cls.pins = receipt_pins()
        archive = os.environ.get('EXP005_ARCHIVE')
        if cls.source.is_symlink() or not cls.source.is_dir():
            raise ValueError('invalid EXP005 receipt directory')
        loose = list(cls.source.glob('*.json'))
        if archive is not None:
            if loose:
                raise ValueError('supply only one EXP005 receipt source')
            cls.source = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
            unpack_verified(Path(archive), cls.source, archive_sha, cls.pins)
        elif not loose:
            raise unittest.SkipTest('32 external receipt files are required for the optional audit ring')
        elif ({p.name for p in loose} != cls.pins.keys()
              or any(p.is_symlink() or not p.is_file() for p in loose)):
            raise ValueError('invalid EXP005 receipt inventory')
        cls.original, = [p for p in cls.source.glob('*.json') if p.name == 'cued_all_11.json']
        cls.receipt_count = len(list(cls.source.glob('*.json')))

    def copy_and_change(self, callback):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            for path in self.source.glob('*.json'):
                shutil.copyfile(path, folder / path.name)
            callback(folder)
            return audit(folder)

    def test_completed_grid_reconciles(self):
        self.assertEqual(self.receipt_count, 32)
        result = audit(self.source)
        self.assertEqual(result['fit_count'], 32)
        self.assertEqual(result['source_commit'], SOURCE_COMMIT)
        self.assertEqual(set(result['aggregates']), {'cued', 'opaque'})
        self.assertEqual({row['filename']: row['sha256'] for row in result['metrics_by_run']},
                         self.pins)

    def test_missing_receipt_fails_closed(self):
        def damage(folder):
            (folder / self.original.name).unlink()
        with self.assertRaisesRegex(ValueError, 'incomplete grid'):
            self.copy_and_change(damage)

    def test_duplicate_run_fails_closed(self):
        def damage(folder):
            shutil.copyfile(folder / self.original.name, folder / 'extra.json')
        with self.assertRaisesRegex(ValueError, 'duplicate fit'):
            self.copy_and_change(damage)

    def test_source_commit_and_fingerprint_mismatch_rejected(self):
        for field in ('source_commit', 'source_sha256'):
            def damage(folder):
                path = folder / self.original.name
                value = json.loads(path.read_text())
                if field == 'source_commit':
                    value[field] = '0' * 40
                else:
                    value[field]['benchmark.py'] = '0' * 64
                path.write_text(json.dumps(value))
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'source'):
                self.copy_and_change(damage)

    def test_denominator_and_optimizer_steps_mismatch_rejected(self):
        for field in ('denominator', 'steps'):
            def damage(folder):
                path = folder / self.original.name
                value = json.loads(path.read_text())
                if field == 'denominator':
                    value['run']['metrics']['test_both']['correct'] += 1
                else:
                    value['run']['optimizer_steps'] = -1
                path.write_text(json.dumps(value))
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'mismatch'):
                self.copy_and_change(damage)


if __name__ == '__main__':
    unittest.main()
