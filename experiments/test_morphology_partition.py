"""Fictional records only; no source access or scoring."""
import unittest
from hashlib import sha256

from experiments.morphology_partition import propose_family_partition
from experiments.morphology_source_preflight import Original


def original(text):
    raw = text.encode()
    return Original(raw, sha256(raw).hexdigest())


class FamilyPartitionTests(unittest.TestCase):
    def setUp(self):
        self.inf = original('xen\txens\tN;PL\nxen\txens\tN;PL\nyem\tyems\tN;PL\n')
        self.der = original('xel\txelb\tN\tN\tb\tsuffix\nyem\tyemc\tN\tN\tc\tsuffix\n')
        self.sup = original('xens\txel\tN:N\tl\n')

    def run_partition(self, **overrides):
        args = dict(inflections=self.inf, derivations=self.der, supplemental=self.sup,
                    exposure_words=['XEN', 'not-in-source'], seed=17, heldout_percent=50)
        return propose_family_partition(**(args | overrides))

    def test_exposure_bridge_and_denominators(self):
        partition = self.run_partition()
        for word in ('xen', 'xens', 'xel', 'xelb'):
            self.assertEqual(partition.partition_of(word), 'excluded')
        self.assertIsNone(partition.partition_of('not-in-source'))
        self.assertEqual(partition.partition_of('yem'), partition.partition_of('yemc'))
        self.assertEqual(partition.partition_of('yem'), partition.partition_of('yems'))
        report = partition.report()
        self.assertEqual(report['families']['excluded'], 1)
        self.assertEqual(report['words']['excluded'], 4)
        self.assertEqual(report['exposure_unmatched_words'], 1)
        self.assertEqual(report['rows']['inflection']['excluded'],
                         {'physical_rows': 2, 'unique_rows': 1})
        for name, n in [('inflection', 3), ('derivation', 2), ('supplemental', 1)]:
            self.assertEqual(sum(r['physical_rows'] for r in report['rows'][name].values()), n)
        self.assertFalse(report['holdout_verified'])
        self.assertFalse(report['scoring_performed'])
        self.assertNotIn('xens', repr(report))
        self.assertNotIn('xens', repr(partition))

    def test_order_and_binding(self):
        a = self.run_partition().report()
        b = self.run_partition(exposure_words=['not-in-source', 'xen', 'XEN']).report()
        self.assertEqual(a, b)
        for args in (dict(seed=18), dict(heldout_percent=51), dict(exposure_words=['XEN']),
                     dict(supplemental=None)):
            self.assertNotEqual(a['partition_sha256'], self.run_partition(**args).report()['partition_sha256'])
        # Row reordering preserves arm membership, but is a distinct source byte pin.
        inv = original('\n'.join(reversed(self.inf.raw.decode().splitlines()))+'\n')
        c = self.run_partition(inflections=inv).report()
        self.assertEqual(a['rows'], c['rows'])
        self.assertNotEqual(a['partition_sha256'], c['partition_sha256'])

    def test_all_exposed_does_not_invent_test(self):
        p = self.run_partition(exposure_words=['xen', 'yem']).report()
        self.assertEqual(p['families'], {'development': 0, 'heldout': 0, 'excluded': 2})
        self.assertFalse(p['both_primary_sources_have_heldout_rows'])

    def test_invalid_inputs(self):
        for args in (dict(seed=True), dict(seed=-1), dict(heldout_percent=0),
                     dict(heldout_percent=100), dict(exposure_words=None),
                     dict(exposure_words='xen'), dict(exposure_words=['']),
                     dict(inflections=Original(self.inf.raw, '0'*64))):
            with self.subTest(args=tuple(args)), self.assertRaises(ValueError):
                self.run_partition(**args)

    def test_reports_are_detached(self):
        p = self.run_partition()
        p.report()['families']['excluded'] = 999
        self.assertEqual(p.report()['families']['excluded'], 1)


if __name__ == '__main__':
    unittest.main()
