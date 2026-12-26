"""Synthetic-only research catalog identity and evidence controls."""

import json
from dataclasses import asdict
from pathlib import Path
import tempfile
import unittest
from research_ledger import (derive_evidence_families, inventory, main, numeric_collisions,
                             primary_identity, read_review, scan_experiments,
                             study_id_collisions)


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

    def test_receipt_module_cache_is_not_a_study(self):
        cache = self.root / "experiments" / "__pycache__"
        cache.mkdir()
        (cache / "receipt.pyc").touch()
        self.assertEqual(scan_experiments(self.root), ())

    def test_exp029_source_gold_reuse_is_distinct_reviewed_component(self):
        path=study(self.root,'binary_gold_reuse','029')
        (path/'test_audit.py').write_text('import unittest\\n')
        pkg=self.root/'tests'/'test_binary_gold_reuse.py'
        pkg.parent.mkdir()
        pkg.write_text('import unittest\\n')
        key='experiments/binary_gold_reuse'
        review(self.root,{key:dict(
            assessment='tradeoff_synthetic',
            evidence=key+'/RESULTS_029.md',
            takeaway='Explicit repeated gold/ID source reuse',
            limitation='Cold one-model regression, fictional data only',
            model_promoted=False)})
        inv=inventory(self.root)
        self.assertEqual((inv['study_count'],inv['evidence_family_count'],
                          inv['unreviewed']),(1,1,()))
        x,=inv['records']
        self.assertEqual(x['study_id'],'EXP029')
        self.assertEqual(x['review']['assessment'],'tradeoff_synthetic')
        self.assertFalse(x['review']['model_promoted'])
        self.assertIn('tests/test_binary_gold_reuse.py',x['tests'])
        self.assertIn(key+'/test_audit.py',x['tests'])
        from verify_experiments import plans_from_record
        rec,=scan_experiments(self.root)
        self.assertEqual([x.study for x in plans_from_record(self.root,rec)],
                         ['binary_gold_reuse','binary_gold_reuse@public'])

    def test_wsd007_distinct_posthoc_study_reuses_public_evidence_tests(self):
        study(self.root, 'swewic_context_baselines', 'WSD006')
        study(self.root, 'swewic_prediction', 'WSD006')
        study(self.root, 'swewic_paired_comparison', 'WSD007')
        public = self.root / 'tests' / 'test_paired_binary_eval.py'
        public.parent.mkdir()
        public.write_text('import unittest\\n')
        rows = {
            'experiments/swewic_context_baselines':
                meta('swewic_context_baselines', 'WSD006'),
            'experiments/swewic_prediction':
                meta('swewic_prediction', 'WSD006'),
            'experiments/swewic_paired_comparison':
                meta('swewic_paired_comparison', 'WSD007'),
        }
        review(self.root, rows)
        result = inventory(self.root)
        self.assertEqual((result['study_count'], result['evidence_family_count'],
                          result['unreviewed']), (3, 3, ()))
        self.assertEqual(result['study_id_collisions'],
                         {'WSD006': (
                              'experiments/swewic_context_baselines',
                              'experiments/swewic_prediction')})
        paired = next(x for x in result['records']
                      if x['key']=='experiments/swewic_paired_comparison')
        self.assertEqual(paired['study_id'], 'WSD007')
        self.assertEqual(paired['review']['model_promoted'], False)
        self.assertIn('tests/test_paired_binary_eval.py', paired['tests'])
        self.assertNotIn('WSD007', result['study_id_collisions'])
        from verify_experiments import plans_from_record
        chosen = next(x for x in scan_experiments(self.root)
                      if x.key=='experiments/swewic_paired_comparison')
        self.assertEqual([x.study for x in plans_from_record(self.root,chosen)],
                         ['swewic_paired_comparison',
                          'swewic_paired_comparison@public'])

    def test_wsd006_collision_preserves_both_original_directory_identities(self):
        study(self.root, 'swewic_context_baselines', 'WSD006')
        study(self.root, 'swewic_prediction', 'WSD006')
        source_records = scan_experiments(self.root)
        expected = {'WSD006': (
            'experiments/swewic_context_baselines',
            'experiments/swewic_prediction')}
        self.assertEqual(study_id_collisions(source_records), expected)
        self.assertEqual(numeric_collisions(source_records), {})
        from unittest.mock import patch
        # The public helper is completely derived: no second source-file walk.
        with patch.object(Path, 'rglob',
                          side_effect=AssertionError('second source walk')):
            self.assertEqual(study_id_collisions(source_records), expected)
        review(self.root, {
            'experiments/swewic_context_baselines':
                meta('swewic_context_baselines', 'WSD006'),
            'experiments/swewic_prediction':
                meta('swewic_prediction', 'WSD006')})
        result = inventory(self.root)
        self.assertEqual(result['study_id_collisions'], expected)
        self.assertEqual(result['numeric_collisions'], {})
        self.assertEqual(result['unreviewed'], ())
        self.assertEqual(main(['--repo', str(self.root), '--require-reviewed']), 0)

    def test_distinct_wsd_numbers_do_not_create_false_collision(self):
        study(self.root, 'swewic_context_baselines', 'WSD006')
        study(self.root, 'reliability_guard', 'WSD004')
        records = scan_experiments(self.root)
        self.assertEqual(study_id_collisions(records), {})
        self.assertEqual(numeric_collisions(records), {})
        self.assertEqual(study_id_collisions((records[0],)), {})

    def test_old_numeric_exp_collisions_remain_backwards_compatible(self):
        study(self.root, 'alpha', '012')
        study(self.root, 'beta', '012')
        study(self.root, 'swewic_prediction', 'WSD006')
        source_records = scan_experiments(self.root)
        self.assertEqual(numeric_collisions(source_records),
                         {'012': ('experiments/alpha', 'experiments/beta')})
        self.assertEqual(study_id_collisions(source_records),
                         {'EXP012': ('experiments/alpha', 'experiments/beta')})
        review(self.root, {
            'experiments/alpha': meta('alpha', '012'),
            'experiments/beta': meta('beta', '012'),
            'experiments/swewic_prediction': meta('swewic_prediction', 'WSD006')})
        inv = inventory(self.root)
        self.assertEqual(inv['numeric_collisions'],
                         {'012': ('experiments/alpha', 'experiments/beta')})
        self.assertEqual(inv['study_id_collisions'],
                         {'EXP012': ('experiments/alpha', 'experiments/beta')})
        self.assertEqual(inv['study_count'], 3)
        self.assertEqual(inv['unreviewed'], ())

    def test_mixed_exp_and_wsd_collisions_are_deterministic(self):
        # Source directories deliberately enter out of label order.
        study(self.root, 'zeta', 'WSD006')
        study(self.root, 'theta', '012')
        study(self.root, 'alpha', 'WSD006')
        study(self.root, 'beta', '012')
        source_records = scan_experiments(self.root)
        expect = {
            'EXP012': ('experiments/beta', 'experiments/theta'),
            'WSD006': ('experiments/alpha', 'experiments/zeta'),
        }
        self.assertEqual(study_id_collisions(source_records), expect)
        self.assertEqual(list(study_id_collisions(source_records)), ['EXP012', 'WSD006'])
        self.assertEqual(numeric_collisions(source_records),
                         {'012': ('experiments/beta', 'experiments/theta')})

    def test_invalid_forged_records_and_duplicate_source_paths_fail_closed(self):
        from dataclasses import replace
        with self.assertRaises(TypeError):
            study_id_collisions([])
        with self.assertRaises(ValueError):
            study_id_collisions((object(),))
        study(self.root, 'alpha', 'WSD006')
        original, = scan_experiments(self.root)
        with self.assertRaisesRegex(ValueError, 'duplicated'):
            study_id_collisions((original, original))
        for forged in (replace(original, key='experiments/../alpha'),
                       replace(original, key='not-a-real-experiment'),
                       replace(original, study_id=''),
                       replace(original, study_id=123)):
            with self.subTest(forged=repr(forged)), self.assertRaises(ValueError):
                study_id_collisions((forged,))

    def test_original_unnumbered_context_family_and_receipt_are_scoped(self):
        path = self.root / 'experiments' / 'context_reuse'
        path.mkdir()
        (path / 'PROTOCOL.md').write_text('frozen unnumbered protocol version 1\\n')
        (path / 'RESULTS.md').write_text('synthetic source reuse results\\n')
        (path / 'receipt.json').write_text('{"paired": 7}\\n')
        (path / 'audit.py').write_text('"""independent audit"""\\n')
        pkg = self.root / 'tests' / 'test_context_reuse.py'
        pkg.parent.mkdir()
        pkg.write_text('import unittest\\n')
        evidence = 'experiments/context_reuse/RESULTS.md'
        review(self.root, {'experiments/context_reuse': dict(
            assessment='tradeoff_synthetic', evidence=evidence,
            takeaway='Repeat-only context work reuse', limitation='Synthetic only',
            model_promoted=False)})
        inv = inventory(self.root)
        self.assertEqual((inv['study_count'], inv['evidence_family_count'],
                          inv['unreviewed']), (1, 1, ()))
        record, = inv['records']
        self.assertEqual(record['study_id'], 'context_reuse')
        self.assertEqual(record['protocol'], 'experiments/context_reuse/PROTOCOL.md')
        self.assertEqual(record['result'], evidence)
        self.assertEqual(record['receipts'], ('experiments/context_reuse/receipt.json',))
        self.assertEqual(record['tests'], ('tests/test_context_reuse.py',))
        primary, = record['evidence_families']
        self.assertEqual(primary['identity'], 'context_reuse')
        self.assertEqual(primary['role'], 'primary')
        self.assertEqual(primary['receipts'], record['receipts'])
        self.assertEqual(primary['auditors'], ('experiments/context_reuse/audit.py',))
        self.assertEqual(primary['evidence_gaps'], ('verification_record_not_found',))
        self.assertEqual(record['unassigned_receipts'], ())
        from unittest.mock import patch
        files = tuple(f.relative_to(self.root).as_posix()
                      for f in sorted(path.iterdir()) if f.is_file())
        with patch.object(Path, 'rglob',
                          side_effect=AssertionError('second source walk')):
            replay = derive_evidence_families(record['protocol'], files)
        self.assertEqual(tuple(asdict(item) for item in replay),
                         record['evidence_families'])

    def test_arbitrary_unnumbered_study_is_still_rejected(self):
        path = self.root / 'experiments' / 'alpha'
        path.mkdir()
        (path / 'PROTOCOL.md').write_text('arbitrary unversioned')
        (path / 'RESULTS.md').write_text('arbitrary')
        with self.assertRaisesRegex(ValueError, 'numbered frozen protocol'):
            scan_experiments(self.root)

    def test_context_alias_does_not_mask_mixed_or_missing_evidence(self):
        path = self.root / 'experiments' / 'context_reuse'
        path.mkdir()
        (path / 'PROTOCOL.md').write_text('frozen original')
        (path / 'RESULTS.md').write_text('results')
        (path / 'PROTOCOL_020.md').write_text('unrelated conflicting protocol')
        with self.assertRaisesRegex(ValueError, 'mixed numbered and unnumbered'):
            scan_experiments(self.root)
        (path / 'PROTOCOL_020.md').unlink()
        (path / 'PROTOCOL.md').unlink()
        with self.assertRaisesRegex(ValueError, 'missing original unnumbered protocol'):
            scan_experiments(self.root)

    def test_existing_context_source_public_tests_are_explicitly_mapped(self):
        for name,number,test_name in (
            ('context_set_reuse','032','test_context_sets.py'),
            ('compact_context','042','test_compact_context.py'),
            ('mention_source_index','037','test_context_document_index.py'),
            ('anchored_cue_evidence','WSD010','test_contextual_cues.py'),
            ('source_disjoint_cues','WSD013','test_source_disjoint_cues.py'),
            ('contextual_frames','WSD008','test_contextual_frames.py'),
            ('semantic_alignment','WSD011','test_semantic_alignment.py'),
        ):
            with self.subTest(study=name):
                root=self.root
                directory=study(root,name,number)
                (directory/'test_fixture.py').unlink()
                public=root/'tests'/test_name
                public.parent.mkdir(parents=True,exist_ok=True)
                public.write_text('import unittest\\n')
                record=next(x for x in scan_experiments(root)
                            if x.key=='experiments/'+name)
                self.assertEqual(record.tests,(public.relative_to(root).as_posix(),))
                self.assertNotIn('no_experiment_tests_found',record.evidence_gaps)
                from verify_experiments import plans_from_record
                plans=plans_from_record(root,record)
                self.assertEqual([x.study for x in plans],[name])

    def test_public_fallback_requires_real_existing_file(self):
        directory=study(self.root,'compact_context','042')
        (directory/'test_fixture.py').unlink()
        record,=scan_experiments(self.root)
        self.assertIn('no_experiment_tests_found',record.evidence_gaps)
        self.assertEqual(record.tests,())
        public=self.root/'tests'/'test_compact_context.py'
        public.parent.mkdir(parents=True)
        public.write_text('import unittest\\n')
        record,=scan_experiments(self.root)
        self.assertEqual(record.tests,('tests/test_compact_context.py',))

    def test_public_fallback_symlink_is_not_trusted(self):
        directory=study(self.root,'mention_source_index','037')
        (directory/'test_fixture.py').unlink()
        public=self.root/'tests'/'test_context_document_index.py'
        public.parent.mkdir(parents=True)
        public.symlink_to(directory/'RESULTS_037.md')
        with self.assertRaisesRegex(ValueError,'symlinked public package test'):
            scan_experiments(self.root)

    def test_source_pinned_seeded_original_receipts_are_owned(self):
        path = study(self.root, 'batch_codec_routes', '043',
                     receipt=False, verification=True)
        for seed in ('0', '123'):
            (path / f'receipt_043_seed{seed}.json').write_text('{}\\n')
        record, = scan_experiments(self.root)
        primary, = record.evidence_families
        self.assertEqual(primary.identity, 'EXP043')
        self.assertEqual(primary.receipts, (
            'experiments/batch_codec_routes/receipt_043_seed0.json',
            'experiments/batch_codec_routes/receipt_043_seed123.json',
        ))
        self.assertEqual(primary.evidence_gaps, ())
        self.assertEqual(record.unassigned_receipts, ())
        self.assertEqual(record.receipts, primary.receipts)

    def test_plural_exact_original_receipt_is_not_mislabeled_missing(self):
        path = study(self.root, 'compact_context', '042',
                     receipt=False, verification=True)
        (path / 'RECEIPTS_042.json').write_text('{}\\n')
        # Historical incidental measurements must remain separate
        # and cannot replace official main study evidence.
        (path / 'PRE_RENUMBER_042.json').write_text('{}\\n')
        record, = scan_experiments(self.root)
        self.assertEqual(record.evidence_families[0].receipts, (
            'experiments/compact_context/RECEIPTS_042.json',
        ))
        self.assertEqual(record.unassigned_receipts, ())
        self.assertNotIn('original_receipt_not_committed', record.evidence_gaps)

    def test_historical_exact_packed_originals_restore_primary_ownership(self):
        # Original published paths in older experiments used both packed
        # JSON and packed compressed JSON; do not infer missing originals.
        cases = (
            ('compound_ambiguity', '009', '.packed.json.xz'),
            ('marker_free_compounds', '011', '.packed.json.xz'),
            ('hybrid_compounds', '012', '.packed.json.xz'),
            ('learned_sense_gate', 'WSD002', '.packed.json'),
        )
        for name, number, extension in cases:
            path = study(self.root, name, number,
                         receipt=False, verification=True)
            (path / f'receipt_{number}{extension}').write_bytes(b'original fixture')
        records = {record.key:record for record in scan_experiments(self.root)}
        for name, number, extension in cases:
            with self.subTest(study=name):
                key = f'experiments/{name}'
                primary, = records[key].evidence_families
                expected = f'{key}/receipt_{number}{extension}'
                self.assertEqual(primary.receipts, (expected,))
                self.assertIn(expected, records[key].receipts)
                self.assertNotIn('original_receipt_not_committed',
                                 primary.evidence_gaps)
                self.assertEqual(records[key].unassigned_receipts, ())

    def test_exact_packed_seed_receipts_stay_in_original_family(self):
        path = study(self.root, 'alpha', '009',
                     receipt=False, verification=True)
        for seed in ('0', '123'):
            (path / f'receipt_009_seed{seed}.packed.json.xz').write_bytes(
                b'original seeded fixture')
        record, = scan_experiments(self.root)
        self.assertEqual(record.evidence_families[0].receipts, (
            'experiments/alpha/receipt_009_seed0.packed.json.xz',
            'experiments/alpha/receipt_009_seed123.packed.json.xz',
        ))
        self.assertNotIn('original_receipt_not_committed', record.evidence_gaps)
        self.assertEqual(record.unassigned_receipts, ())

    def test_packed_component_receipt_does_not_attest_parent(self):
        path = study(self.root, 'alpha', '011',
                     receipt=False, verification=True)
        (path / 'LOOKUP_PROTOCOL_011.md').write_text('component protocol\\n')
        (path / 'LOOKUP_RESULTS_011.md').write_text('component result\\n')
        (path / 'receipt_lookup_011.packed.json.xz').write_bytes(
            b'component original fixture')
        record, = scan_experiments(self.root)
        primary, lookup = record.evidence_families
        self.assertEqual(primary.receipts, ())
        self.assertIn('original_receipt_not_committed', primary.evidence_gaps)
        self.assertEqual(lookup.identity, 'EXP011:LOOKUP')
        self.assertEqual(lookup.receipts, (
            'experiments/alpha/receipt_lookup_011.packed.json.xz',))
        self.assertEqual(record.unassigned_receipts, ())

    def test_packed_near_misses_cannot_claim_original_primary(self):
        path = study(self.root, 'alpha', '011',
                     receipt=False, verification=True)
        for filename in (
            'receipt_012.packed.json.xz',
            'receipt_lookup_011.packed.json.xz',
            'receipt_011_backup.packed.json.xz',
            'receipt_011.packed.json.xz.bak',
            'receipt_011.packed.json.xz.replay',
            'receipt_011.packed.txt',
            'receipt_011_seedX.packed.json.xz',
            'receipt_011_seed0.packed.json.xz.bak',
            'PRE_RENUMBER_011.json',
            'receipt_011.replay_1.json',
        ):
            (path / filename).write_bytes(b'not primary original')
        record, = scan_experiments(self.root)
        self.assertEqual(record.evidence_families[0].receipts, ())
        self.assertIn('original_receipt_not_committed', record.evidence_gaps)
        self.assertNotIn('experiments/alpha/receipt_lookup_011.packed.json.xz',
                         record.evidence_families[0].receipts)
        self.assertTrue(record.unassigned_receipts)

    def test_seeded_receipts_cannot_cross_family_or_claim_missing_primary(self):
        path = study(self.root, 'alpha', '043',
                     receipt=False, verification=True)
        # Negative controls for different original numbered studies and
        # component benchmarks. These are not qualified primary receipts.
        for filename in (
            'receipt_044_seed0.json', 'RECEIPTS_044.json',
            'receipt_lookup_043_seed0.json', 'receipt_043_seedX.json',
            'receipt_043_seed0_backup.json', 'PRE_RENUMBER_043.json',
        ):
            (path / filename).write_text('{}\\n')
        record, = scan_experiments(self.root)
        self.assertEqual(record.evidence_families[0].receipts, ())
        self.assertIn('original_receipt_not_committed', record.evidence_gaps)
        self.assertNotIn('experiments/alpha/receipt_lookup_043_seed0.json',
                         record.evidence_families[0].receipts)
        self.assertTrue(record.unassigned_receipts)

    def test_secondary_component_seed_receipt_is_not_primary_evidence(self):
        path = study(self.root, 'alpha', '043',
                     receipt=False, verification=True)
        (path / 'LOOKUP_PROTOCOL_043.md').write_text('benchmark preregistration\\n')
        (path / 'LOOKUP_RESULTS_043.md').write_text('benchmark results\\n')
        (path / 'receipt_lookup_043_seed0.json').write_text('{}\\n')
        record, = scan_experiments(self.root)
        self.assertEqual(record.evidence_families[0].receipts, ())
        component, = record.evidence_families[1:]
        self.assertEqual(component.identity, 'EXP043:LOOKUP')
        self.assertEqual(component.receipts, (
            'experiments/alpha/receipt_lookup_043_seed0.json',
        ))
        self.assertIn('original_receipt_not_committed',record.evidence_gaps)

    def test_plain_receipt_unrelated_to_context_does_not_satisfy_alpha(self):
        path = study(self.root, 'alpha', '022', receipt=False, verification=True)
        (path / 'receipt.json').write_text('{"unrelated": true}')
        record, = scan_experiments(self.root)
        self.assertEqual(record.receipts, ())
        self.assertEqual(record.evidence_families[0].receipts, ())
        self.assertIn('original_receipt_not_committed', record.evidence_gaps)

    def test_source_only_lexical_public_and_local_tests_are_both_visible(self):
        path = study(self.root, 'source_only_lexical', '022')
        public = self.root / 'tests' / 'test_lexical_source.py'
        public.parent.mkdir()
        public.write_text('import unittest\\n')
        record, = scan_experiments(self.root)
        self.assertIn('experiments/source_only_lexical/test_fixture.py', record.tests)
        self.assertIn('tests/test_lexical_source.py', record.tests)
        from verify_experiments import plans_from_record
        plans = plans_from_record(self.root, record)
        self.assertEqual(len(plans), 2)
        self.assertEqual(plans[0].study, 'source_only_lexical')
        self.assertEqual(plans[1].study, 'source_only_lexical@public')

    def test_wsd006_real_pairwise_provisional_study_remains_nonpromoted(self):
        path = study(self.root, 'swewic_context_baselines', 'WSD006',
                     results=True, receipt=False, verification=True)
        (path / 'receipt_WSD006.json').write_text('{"real": true}\\n')
        (path / 'receipt_reuse_WSD006.json').write_text('{"synthetic": true}\\n')
        (path / 'audit.py').write_text('"""real and benchmark audit"""\\n')
        public = self.root / 'tests' / 'test_context_features.py'
        public.parent.mkdir()
        public.write_text('import unittest\\n')
        key = 'experiments/swewic_context_baselines'
        review(self.root, {key: dict(
            assessment='real_pairwise_provisional',
            evidence=key + '/RESULTS_WSD006.md',
            takeaway='Small real Swedish paired context baseline',
            limitation='No significant improvement or trained sense IDs',
            model_promoted=False)})
        inv = inventory(self.root)
        self.assertEqual((inv['study_count'], inv['evidence_family_count'],
                          inv['unreviewed']), (1, 1, ()))
        record, = inv['records']
        self.assertEqual(record['study_id'], 'WSD006')
        self.assertEqual(record['review']['assessment'], 'real_pairwise_provisional')
        self.assertFalse(record['review']['model_promoted'])
        self.assertEqual(record['derived_status'], 'documented_experiment')
        self.assertIn(key + '/receipt_WSD006.json',
                      record['evidence_families'][0]['receipts'])
        self.assertEqual(record['unassigned_receipts'],
                         (key + '/receipt_reuse_WSD006.json',))
        self.assertIn('tests/test_context_features.py',record['tests'])
        from verify_experiments import plans_from_record
        plans=plans_from_record(self.root,scan_experiments(self.root)[0])
        self.assertEqual([x.study for x in plans],
                         ['swewic_context_baselines','swewic_context_baselines@public'])

    def test_wsd006_real_label_cannot_promote_protocol_preflight(self):
        path=study(self.root,'swewic_context_baselines','WSD006',
                   results=False,receipt=False,verification=False)
        key='experiments/swewic_context_baselines'
        review(self.root,{key:dict(
            assessment='real_pairwise_provisional',
            evidence=key+'/PROTOCOL_WSD006.md',
            takeaway='Incorrectly promoted source-only study',
            limitation='No original model result',
            model_promoted=False)})
        with self.assertRaisesRegex(ValueError,'cannot treat preregistration'):
            inventory(self.root)

    def test_wsd005_level_one_source_audit_cannot_impersonate_predictions(self):
        path = study(self.root, 'swewic_evaluation', 'WSD005',
                     results=False, receipt=False, verification=False)
        (path / 'RESULTS_SOURCE_WSD005.md').write_text(
            'Real Swedish publisher source audited, no model fit\\n')
        (path / 'receipt_WSD005.json').write_text('{"source_readiness": true}\\n')
        (path / 'audit_receipt.py').write_text('"""independent source audit"""\\n')
        public = self.root / 'tests' / 'test_context_pair.py'
        public.parent.mkdir()
        public.write_text('import unittest\\n')
        review(self.root, {'experiments/swewic_evaluation': meta(
            'swewic_evaluation', 'WSD005', preflight=True)})
        inv = inventory(self.root)
        self.assertEqual(inv['unreviewed'], ())
        self.assertEqual((inv['study_count'], inv['evidence_family_count']), (1, 1))
        item, = inv['records']
        self.assertEqual(item['study_id'], 'WSD005')
        self.assertEqual(item['derived_status'], 'protocol_preflight_only')
        self.assertIsNone(item['result'])
        self.assertIn('experiments/swewic_evaluation/receipt_WSD005.json',
                      item['evidence_families'][0]['receipts'])
        self.assertIn('experiments/swewic_evaluation/audit_receipt.py',
                      item['auditors'])
        self.assertIn('tests/test_context_pair.py', item['tests'])
        from verify_experiments import plans_from_record
        plans = plans_from_record(self.root, scan_experiments(self.root)[0])
        self.assertEqual([p.study for p in plans],
                         ['swewic_evaluation', 'swewic_evaluation@public'])

    def test_unrelated_source_result_must_not_qualify_model_study(self):
        path = study(self.root, 'alpha', 'WSD005',
                     results=False, receipt=False, verification=False)
        (path / 'RESULTS_SOURCE_WSD005.md').write_text('source only\\n')
        review(self.root, {'experiments/alpha': meta('alpha', 'WSD005',
                                                   preflight=True)})
        item, = inventory(self.root)['records']
        self.assertIsNone(item['result'])
        self.assertEqual(item['derived_status'], 'protocol_preflight_only')

    def test_wsd004_merged_study_keeps_local_and_public_tests(self):
        study(self.root, 'reliability_guard', 'WSD004')
        path = self.root / 'tests' / 'test_reliability_guard.py'
        path.parent.mkdir()
        path.write_text('import unittest\\n')
        record, = scan_experiments(self.root)
        self.assertEqual(record.study_id, 'WSD004')
        self.assertEqual(record.protocol,
                         'experiments/reliability_guard/PROTOCOL_WSD004.md')
        self.assertEqual(record.result,
                         'experiments/reliability_guard/RESULTS_WSD004.md')
        self.assertIn('tests/test_reliability_guard.py', record.tests)
        from verify_experiments import plans_from_record
        plans = plans_from_record(self.root, record)
        self.assertEqual([p.study for p in plans],
                         ['reliability_guard', 'reliability_guard@public'])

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



    def test_exp012_primary_is_preserved_when_wsd001_is_also_in_directory(self):
        p = study(self.root, 'contextual_senses', '012')
        (p / 'WSD001_PROTOCOL.md').write_text('secondary frozen WSD protocol\n')
        (p / 'WSD001_RESULTS.md').write_text('secondary WSD outcome\n')
        review(self.root, {
            'experiments/contextual_senses': meta('contextual_senses', '012')
        })
        result = inventory(self.root)
        primary, = result['records']
        self.assertEqual(primary['study_id'], 'EXP012')
        self.assertEqual(primary['protocol'], 'experiments/contextual_senses/PROTOCOL_012.md')
        self.assertEqual(primary['result'], 'experiments/contextual_senses/RESULTS_012.md')
        self.assertEqual(result['unreviewed'], ())

    def test_wsd003_frozen_primary_naming_and_secondary_lookup_protocol(self):
        p = study(self.root, 'sense_lexicon', 'WSD003')
        (p / 'PROTOCOL_WSD003.md').rename(p / 'WSD003_PROTOCOL.md')
        (p / 'RESULTS_WSD003.md').rename(p / 'WSD003_RESULTS.md')
        (p / 'LOOKUP_PROTOCOL_WSD003.md').write_text('separately frozen component benchmark\n')
        (p / 'LOOKUP_RESULTS_WSD003.md').write_text('synthetic lookup results only\n')
        public = self.root / 'tests' / 'test_sense_lexicon.py'
        public.parent.mkdir()
        public.write_text('import unittest\n')
        row = dict(meta('sense_lexicon', 'WSD003'),
                   evidence='experiments/sense_lexicon/WSD003_RESULTS.md',
                   assessment='positive_component_synthetic')
        review(self.root, {'experiments/sense_lexicon': row})
        result = inventory(self.root)
        self.assertEqual(result['study_count'], 1)
        self.assertEqual(result['unreviewed'], ())
        record = result['records'][0]
        self.assertEqual(record['study_id'], 'WSD003')
        self.assertEqual(record['protocol'], 'experiments/sense_lexicon/WSD003_PROTOCOL.md')
        self.assertEqual(record['result'], 'experiments/sense_lexicon/WSD003_RESULTS.md')
        self.assertIn('tests/test_sense_lexicon.py', record['tests'])
        self.assertEqual(result['numeric_collisions'], {})

    def test_wsd003_secondary_or_mismatched_primary_is_not_silently_admitted(self):
        p = study(self.root, 'sense_lexicon', 'WSD003')
        (p / 'PROTOCOL_WSD003.md').rename(p / 'WSD003_PROTOCOL.md')
        (p / 'RESULTS_WSD003.md').rename(p / 'WSD004_RESULTS.md')
        (p / 'LOOKUP_PROTOCOL_WSD003.md').write_text('secondary only\n')
        with self.assertRaisesRegex(ValueError, 'mismatched'):
            scan_experiments(self.root)
        (p / 'WSD004_RESULTS.md').rename(p / 'WSD003_RESULTS.md')
        (p / 'PROTOCOL_WSD003.md').write_text('duplicate alternate primary\n')
        with self.assertRaisesRegex(ValueError, 'one numbered'):
            scan_experiments(self.root)

    def test_unrelated_markdown_cannot_impersonate_frozen_primary_result(self):
        p = study(self.root, 'alpha', '011')
        (p / 'README.md').write_text('positive-looking but unrelated research\n')
        row = dict(meta('alpha', '011'), evidence='experiments/alpha/README.md')
        review(self.root, {'experiments/alpha': row})
        with self.assertRaisesRegex(ValueError, 'frozen primary'):
            inventory(self.root)

    def test_indexed_char_review_is_bound_to_both_original_documents(self):
        # Exercise the shipped reference without embedding another pin list.
        repo = Path(__file__).resolve().parents[1]
        key = 'experiments/indexed_char_evidence'
        row = read_review(repo / 'docs/RESEARCH_REVIEW.json')[key]
        review(self.root, {key: row})
        (self.root / key).mkdir()
        protocol = 'docs/CHAREVID002_INDEXED_COMPARISON_PROTOCOL.md'
        result = 'docs/CHAREVID002_PRELIMINARY_RESULTS.md'
        for path in (protocol, result, row['evidence']):
            (self.root / path).write_bytes((repo / path).read_bytes())
        record, = inventory(self.root)['records']
        self.assertEqual((record['protocol'], record['result']), (protocol, result))
        self.assertIn('original_receipt_not_committed', record['evidence_gaps'])
        self.assertFalse(record['review']['model_promoted'])

        for path in (protocol, result, row['evidence']):
            with self.subTest(path=path):
                target = self.root / path
                target.write_bytes(target.read_bytes() + b'changed')
                with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                    inventory(self.root)
                target.write_bytes((repo / path).read_bytes())

        alias = f'{key}/other.md'
        ref = self.root / row['evidence']
        (self.root / alias).write_bytes(ref.read_bytes())
        for wrong in (result, alias):
            with self.subTest(wrong=wrong):
                review(self.root, {key: dict(row, evidence=wrong)})
                with self.assertRaises(ValueError):
                    inventory(self.root)
        review(self.root, {key: row})
        ref.unlink()
        ref.symlink_to(self.root / alias)
        with self.assertRaisesRegex(ValueError, 'symlinked'):
            inventory(self.root)

    def test_reviewed_studies_retain_their_evidence_boundaries(self):
        records = {r['key']: r for r in inventory(Path(__file__).resolve().parents[1])['records']}
        for name, assessment in (
            ('cross_layer_noisy_recovery', 'tradeoff_synthetic'),
            ('historical_orthography', 'mixed_synthetic'),
            ('indexed_char_evidence', 'provisional_synthetic'),
            ('semantic_inference', 'mathematical_control'),
            ('semantic_metric_stability', 'source_preflight_only'),
        ):
            with self.subTest(study=name):
                record = records[f'experiments/{name}']
                self.assertEqual(record['review']['assessment'], assessment)
                self.assertIs(record['review']['model_promoted'], False)
                if assessment == 'source_preflight_only':
                    self.assertIsNone(record['result'])
                    self.assertEqual(record['review']['evidence'], record['protocol'])

    def test_preflight_review_must_link_its_exact_protocol(self):
        p = study(self.root, 'alpha', '008', results=False)
        (p / 'README.md').write_text('not a protocol\n')
        row = dict(meta('alpha', '008', preflight=True),
                   evidence='experiments/alpha/README.md')
        review(self.root, {'experiments/alpha': row})
        with self.assertRaisesRegex(ValueError, 'frozen primary'):
            inventory(self.root)

    def test_primary_identity_api_excludes_component_protocols(self):
        self.assertEqual(primary_identity('PROTOCOL_008.md', 'protocol'), '008')
        self.assertEqual(primary_identity('PROTOCOL_WSD002.md', 'protocol'), 'WSD002')
        self.assertEqual(primary_identity('WSD003_PROTOCOL.md', 'protocol'), 'WSD003')
        self.assertEqual(primary_identity('WSD003_RESULTS.md', 'result'), 'WSD003')
        self.assertIsNone(primary_identity('LOOKUP_PROTOCOL_WSD003.md', 'protocol'))
        self.assertIsNone(primary_identity('WSD003_RESULTS.md', 'protocol'))
        self.assertIsNone(primary_identity('WSD003_PROTOCOL.md', 'result'))
        with self.assertRaises(ValueError):
            primary_identity('WSD003_PROTOCOL.md', 'unknown')


    def test_primary_wsd003_and_component_receipt_have_separate_evidence_gaps(self):
        p = study(self.root, 'sense_lexicon', 'WSD003',
                  receipt=False, verification=False)
        (p / 'PROTOCOL_WSD003.md').rename(p / 'WSD003_PROTOCOL.md')
        (p / 'RESULTS_WSD003.md').rename(p / 'WSD003_RESULTS.md')
        (p / 'LOOKUP_PROTOCOL_WSD003.md').write_text('frozen lookup protocol\n')
        (p / 'LOOKUP_RESULTS_WSD003.md').write_text('measured component only\n')
        (p / 'receipt_lookup_WSD003.json').write_text('{"toy": true}\n')
        (p / 'audit_lookup.py').write_text('"""toy receipt auditor"""\n')
        review(self.root, {
            'experiments/sense_lexicon':dict(
                meta('sense_lexicon', 'WSD003'),
                evidence='experiments/sense_lexicon/WSD003_RESULTS.md',
                assessment='positive_component_synthetic')
        })
        result = inventory(self.root)
        self.assertEqual((result['study_count'], result['evidence_family_count']), (1, 2))
        rec, = result['records']
        parent, lookup = rec['evidence_families']
        self.assertEqual((parent['identity'], parent['role']), ('WSD003', 'primary'))
        self.assertEqual((lookup['identity'], lookup['role']),
                         ('WSD003:LOOKUP', 'component_benchmark'))
        self.assertEqual(parent['receipts'], ())
        self.assertIn('original_receipt_not_committed', rec['evidence_gaps'])
        self.assertIn('original_receipt_not_committed', parent['evidence_gaps'])
        self.assertEqual(lookup['receipts'],
                         ('experiments/sense_lexicon/receipt_lookup_WSD003.json',))
        self.assertIn('experiments/sense_lexicon/audit_lookup.py', lookup['auditors'])
        self.assertEqual(rec['receipts'], lookup['receipts'])  # legacy aggregate retained
        self.assertEqual(rec['unassigned_receipts'], ())

    def test_secondary_wsd001_is_discoverable_but_has_no_primary_receipt(self):
        p = study(self.root, 'contextual_senses', '012')
        (p / 'WSD001_PROTOCOL.md').write_text('independent source protocol\n')
        (p / 'WSD001_RESULTS.md').write_text('secondary outcome\n')
        review(self.root, {'experiments/contextual_senses':
                           meta('contextual_senses', '012')})
        out = inventory(self.root)
        self.assertEqual((out['study_count'], out['evidence_family_count']), (1, 2))
        main_study, subordinate = out['records'][0]['evidence_families']
        self.assertEqual((main_study['identity'], main_study['role']),
                         ('EXP012', 'primary'))
        self.assertEqual((subordinate['identity'], subordinate['role']),
                         ('WSD001', 'secondary_study'))
        self.assertEqual(main_study['receipts'],
                         ('experiments/contextual_senses/receipt_012.json.xz',))
        self.assertEqual(subordinate['receipts'], ())
        self.assertIn('original_receipt_not_committed', subordinate['evidence_gaps'])
        self.assertNotIn('original_receipt_not_committed',
                         out['records'][0]['evidence_gaps'])

    def test_unknown_receipts_and_verification_are_explicitly_unassigned(self):
        p = study(self.root, 'alpha', '011')
        (p / 'receipt_unknown_011.json').write_text('{}\n')
        (p / 'verification_unknown_011.json').write_text('{}\n')
        review(self.root, {'experiments/alpha':meta('alpha', '011')})
        r, = inventory(self.root)['records']
        self.assertEqual(r['unassigned_receipts'],
                         ('experiments/alpha/receipt_unknown_011.json',))
        self.assertEqual(r['unassigned_verification'],
                         ('experiments/alpha/verification_unknown_011.json',))

    def test_component_requires_matching_protocol_and_parent_family(self):
        p = study(self.root, 'alpha', '011')
        (p / 'LOOKUP_RESULTS_011.md').write_text('unmatched result\n')
        with self.assertRaisesRegex(ValueError, 'component results without'):
            scan_experiments(self.root)
        (p / 'LOOKUP_RESULTS_011.md').unlink()
        (p / 'LOOKUP_PROTOCOL_019.md').write_text('orphan component protocol\n')
        with self.assertRaisesRegex(ValueError, 'absent study family'):
            scan_experiments(self.root)
        (p / 'LOOKUP_PROTOCOL_019.md').unlink()
        (p / 'LOOKUP_PROTOCOL_011.md').write_text('component protocol\n')
        (p / 'LOOKUP_RESULTS_011.md').write_text('component results\n')
        (p / 'receipt_lookup_011.json').write_text('{}\n')
        groups = scan_experiments(self.root)[0].evidence_families
        self.assertEqual([x.identity for x in groups], ['EXP011', 'EXP011:LOOKUP'])

    def test_pure_grouping_reuses_discovered_paths_without_source_scan(self):
        p = study(self.root, 'alpha', '011')
        scanned = scan_experiments(self.root)[0]
        all_paths = tuple(x.relative_to(self.root).as_posix()
                          for x in sorted(p.rglob('*')) if x.is_file())
        from unittest.mock import patch
        with patch.object(Path, 'rglob',
                          side_effect=AssertionError('second source walk')):
            replay = derive_evidence_families(scanned.protocol, all_paths)
        self.assertEqual(replay, scanned.evidence_families)
        with self.assertRaisesRegex(ValueError, 'cross-study'):
            derive_evidence_families(scanned.protocol,
                                     all_paths + ('experiments/foreign/receipt_011.json',))
        with self.assertRaisesRegex(ValueError, 'cross-study'):
            derive_evidence_families(scanned.protocol,
                                     all_paths + ('experiments/alpha/../foreign/receipt_011.json',))
        with self.assertRaisesRegex(ValueError, 'cross-study'):
            derive_evidence_families(scanned.protocol,
                                     all_paths + ('experiments/alpha//receipt_011.json',))


if __name__ == '__main__':
    unittest.main()
