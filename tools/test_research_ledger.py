"""Synthetic-only research catalog identity and evidence controls."""

import json
from pathlib import Path
import tempfile
import unittest
from research_ledger import inventory, main, numeric_collisions, read_review, scan_experiments


def study(root, name, number, *, results=True, receipt=True, verification=True):
    p = root / 'experiments' / name
    p.mkdir(parents=True,exist_ok=True)
    (p / f'PROTOCOL_{number}.md').write_text('frozen protocol\n')
    if results:
        (p / f'RESULTS_{number}.md').write_text('preserved negative research evidence\n')
    if receipt:
        (p / f'receipt_{number}.json.xz').write_bytes(b'fictional manifest reference only')
    if verification:
        (p / f'VERIFICATION_{number}.json').write_text('{}\n')
    (p / 'test_fixture.py').write_text('import unittest\n')
    return p


def review(root, rows):
    p=root/'docs'/'RESEARCH_REVIEW.json'
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({'schema_version':1,'studies':rows},sort_keys=True))
    return p


def meta(name, number, *, preflight=False):
    key=f'experiments/{name}'
    return dict(assessment='source_preflight_only' if preflight else 'negative_synthetic',
                evidence=f'{key}/PROTOCOL_{number}.md' if preflight else f'{key}/RESULTS_{number}.md',
                takeaway='Result remains explicitly limited',
                limitation='Not a production accuracy improvement',model_promoted=False)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        (self.root/'experiments').mkdir()

    def test_wsd_protocol_family_is_not_assumed_to_be_an_exp_number(self):
        study(self.root,'learned_sense_gate','WSD002')
        study(self.root,'hybrid_compounds','012')
        study(self.root,'contextual_senses','012')
        review(self.root,{
            'experiments/learned_sense_gate':meta('learned_sense_gate','WSD002'),
            'experiments/hybrid_compounds':meta('hybrid_compounds','012'),
            'experiments/contextual_senses':meta('contextual_senses','012')})
        result=inventory(self.root)
        self.assertEqual(result['study_count'],3)
        self.assertEqual(result['numeric_collisions'],
                         {'012':('experiments/contextual_senses','experiments/hybrid_compounds')})
        ids={r['key']:r['study_id'] for r in result['records']}
        self.assertEqual(ids['experiments/learned_sense_gate'],'WSD002')
        self.assertEqual(ids['experiments/hybrid_compounds'],'EXP012')

    def test_numeric_id_collisions_keep_distinct_source_identity(self):
        study(self.root,'alpha', '008')
        study(self.root,'beta', '008',results=False,receipt=False)
        review(self.root,{'experiments/alpha':meta('alpha','008'),
                          'experiments/beta':meta('beta','008',preflight=True)})
        inv=inventory(self.root)
        self.assertEqual(inv['study_count'],2)
        self.assertEqual(inv['numeric_collisions'],{'008':('experiments/alpha','experiments/beta')})
        self.assertEqual(inv['unreviewed'],())
        self.assertEqual(inv['records'][1]['derived_status'],'protocol_preflight_only')
        self.assertEqual(numeric_collisions(scan_experiments(self.root)),inv['numeric_collisions'])

    def test_workflow_public_suite_exists_without_mislabelled_experiment_tests(self):
        p=study(self.root,'compound_workflow','017',receipt=False,verification=False)
        (p/'test_fixture.py').unlink()
        (self.root/'tests').mkdir()
        (self.root/'tests'/'test_compound_workflow.py').write_text('import unittest\n')
        review(self.root,{'experiments/compound_workflow':meta('compound_workflow','017')})
        r=inventory(self.root)['records'][0]
        self.assertEqual(r['tests'],('tests/test_compound_workflow.py',))
        self.assertEqual(r['evidence_gaps'],('original_receipt_not_committed','verification_record_not_found'))

    def test_public_package_test_fallback_is_explicit_and_checked(self):
        study(self.root,'compound_snapshots','016',results=True,receipt=False)
        review(self.root,{'experiments/compound_snapshots':meta('compound_snapshots','016')})
        first=inventory(self.root)['records'][0]
        self.assertIn('test_fixture.py', first['tests'][0])
        (self.root/'experiments'/'compound_snapshots'/'test_fixture.py').unlink()
        p=self.root/'tests'/'test_compound_snapshot.py'
        p.parent.mkdir(parents=True)
        p.write_text('import unittest\n')
        r=inventory(self.root)['records'][0]
        self.assertEqual(r['tests'], ('tests/test_compound_snapshot.py',))
        self.assertNotIn('no_experiment_tests_found',r['evidence_gaps'])

    def test_missing_original_receipt_is_visible_not_silently_complete(self):
        study(self.root,'alpha','005',receipt=False)
        review(self.root,{'experiments/alpha':meta('alpha','005')})
        result=inventory(self.root)
        self.assertIn('original_receipt_not_committed',result['records'][0]['evidence_gaps'])

    def test_missing_verification_is_visible(self):
        study(self.root,'alpha','012',verification=False)
        review(self.root,{'experiments/alpha':meta('alpha','012')})
        self.assertIn('verification_record_not_found',inventory(self.root)['records'][0]['evidence_gaps'])

    def test_unreviewed_new_experiment_discovered_without_fabrication(self):
        study(self.root,'alpha','018')
        review(self.root,{})
        self.assertEqual(inventory(self.root)['unreviewed'],('experiments/alpha',))
        self.assertEqual(main(['--repo',str(self.root),'--require-reviewed']),2)

    def test_inventory_order_and_json_are_deterministic(self):
        study(self.root,'zeta','015')
        study(self.root,'alpha','008')
        review(self.root,{'experiments/alpha':meta('alpha','008'),
                          'experiments/zeta':meta('zeta','015')})
        j1=json.dumps(inventory(self.root),sort_keys=True)
        j2=json.dumps(inventory(self.root),sort_keys=True)
        self.assertEqual(j1,j2)
        self.assertEqual([x['key'] for x in inventory(self.root)['records']],
                         ['experiments/alpha','experiments/zeta'])

    def test_mismatched_results_and_multiple_protocols_rejected(self):
        p=study(self.root,'alpha','011')
        (p/'RESULTS_011.md').rename(p/'RESULTS_010.md')
        with self.assertRaisesRegex(ValueError,'mismatched'):
            scan_experiments(self.root)
        (p/'RESULTS_010.md').rename(p/'RESULTS_011.md')
        (p/'PROTOCOL_010.md').write_text('old number')
        with self.assertRaisesRegex(ValueError,'one numbered'):
            scan_experiments(self.root)

    def test_bad_review_permissions_and_path_rejected(self):
        study(self.root,'alpha','011')
        choices=[dict(meta('alpha','011'),model_promoted=True),
                 dict(meta('alpha','011'),evidence='experiments/alpha/../beta/RESULTS_011.md'),
                 dict(meta('alpha','011'),assessment='production_ready'),
                 dict(meta('alpha','011'),takeaway='')]
        for case in choices:
            with self.subTest(case=case):
                path=review(self.root,{'experiments/alpha':case})
                with self.assertRaises(ValueError):
                    read_review(path)

    def test_duplicate_json_keys_not_last_one_wins(self):
        p=self.root/'review.json'
        p.write_text('{"schema_version":1,"studies":{},"studies":{}}')
        with self.assertRaisesRegex(ValueError,'duplicate'):
            read_review(p)

    def test_unexpected_old_review_not_silently_reassigned(self):
        study(self.root,'alpha','011')
        review(self.root,{'experiments/old_removed':meta('old_removed','005')})
        with self.assertRaisesRegex(ValueError,'absent experiments'):
            inventory(self.root)

    def test_cannot_present_preflight_as_verified_accuracy(self):
        study(self.root,'alpha','008',results=False)
        review(self.root,{'experiments/alpha':meta('alpha','008')})
        with self.assertRaisesRegex(ValueError,'preregistration'):
            inventory(self.root)

    def test_symlinked_or_external_review_rejected(self):
        study(self.root,'alpha','011')
        outside=self.root.parent/'outside-review-guard.json'
        self.addCleanup(outside.unlink,missing_ok=True)
        outside.write_text('{}')
        p=review(self.root,{'experiments/alpha':meta('alpha','011')})
        p.unlink()
        p.symlink_to(outside)
        with self.assertRaisesRegex(ValueError,'non-symlinked'):
            inventory(self.root)

    def test_symlinked_directory_and_file_fail_closed(self):
        good=study(self.root,'alpha','011')
        (self.root/'experiments'/'duplicate').symlink_to(good,target_is_directory=True)
        with self.assertRaisesRegex(ValueError,'symlinked'):
            scan_experiments(self.root)
        (self.root/'experiments'/'duplicate').unlink()
        (good/'alias.md').symlink_to(good/'RESULTS_011.md')
        with self.assertRaisesRegex(ValueError,'symlinked'):
            scan_experiments(self.root)


if __name__ == '__main__':
    unittest.main()
