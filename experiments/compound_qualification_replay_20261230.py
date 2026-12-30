"""Post-run source-only reconstruction of #189 freeze commitments.

Requires the original narrow private approvals and externally retained exact
originals/manifests/receipts. No downloader, training, inference, or row output;
the consumed #188 and #189 cohorts are never re-scored. Run from repository
root with two CPU cores. The producer commit and aggregate receipts are
authoritative; this parameterized adapter was created after the measurements.
"""
from pathlib import Path
import json
from hashlib import sha256
from experiments.morphology_prior_exposure import replay_prior_exposure
from experiments.morphology_source_preflight import Original
from experiments.morphology_development import prepare_development
from experiments.morphology_exposure_audit import narrow_proposed_partition
from experiments.morphology_source_controls import published_stimuli, freeze_external_controls

def _historical_context(root):
    root=Path(root).resolve()
    def digest(raw):return sha256(raw).hexdigest()
    prior_raw=(root/'compound-controls/control-freeze.private.json').read_bytes()
    assert digest(prior_raw)=='e3c4a80a74818ce20e2755581b18ab1497b283b17389be2229b04cfc798a557a'
    prior=json.loads(prior_raw)
    old_raw=(root/'saol14/development-freeze.private.json').read_bytes()
    assert digest(old_raw)==prior['private_frozen_prior_sha256']
    old=json.loads(old_raw)
    pins={
     'CodeRoomor_v01_lemgramView.csv':'d35dcb990c01231d9e2d6e465c7124713df2ae919d4cfba84ba228af2c7eaa09',
     'CodeRoomor_v01_morphemeView.csv':'0aaeff9f35afbda76b406fac44e487f833c2e8566d85ab9e51a70c702585e45f',
     'swewic.zip':'e3f219bec21a4932f73b172fd76094877f03ef4e07589ec641461b6d8b53116d'}
    def triple(directory, filename):
     p=root/directory
     return (p.joinpath(filename).read_bytes(),p.joinpath(filename+'.receipt.json').read_bytes(),pins[filename])
    audit=replay_prior_exposure(previous_words=prior['words'],coderoomor={f:triple('coderoomor-exposure',f) for f in pins if f.startswith('CodeRoomor')},swewic=triple('swewic-exposure','swewic.zip'))
    print('EXPOSURE',json.dumps(audit.report(),sort_keys=True),flush=True)
    historical=audit
    import base64, hashlib
    from experiments.morphology_fixture_exposure import fixture_exposure
    from experiments.morphology_exposure_audit import _words, ExposureAudit
    def load_manifest(name,restore=False):
        d=root/'authored-exposure'/name
        m=json.loads((d/'manifest.json').read_text())
        files={};pins={}
        for i,rec in enumerate(m['entries']):
            raw=base64.b64decode((d/f'{i}.b64').read_bytes(),validate=True)
            assert len(raw)==rec['size'] and hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==rec['sha']
            files[rec['path']]=raw;pins[rec['path']]=(rec['sha'],rec['size'])
            if restore:
                f=Path(rec['path'])
                if not f.exists():
                    f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
                else:
                    assert raw==f.read_bytes(), 'unexpected existing fixture drift:'+rec['path']
        return files,pins,m['commit']
    files,pins,commit=load_manifest('full-fixtures',restore=False)
    fixtures=fixture_exposure(files=files,pins=pins,commit=commit,prior_words=tuple(sorted(audit.words)))
    print('FIXTURES',json.dumps(fixtures.report(),sort_keys=True),flush=True)
    files,pins,commit=load_manifest('current-producer')
    producer=fixture_exposure(files=files,pins=pins,commit=commit,prior_words=tuple(sorted(fixtures.words)))
    print('PRODUCER',json.dumps(producer.report(),sort_keys=True),flush=True)
    from experiments.morphology_partition import _digest
    study_raw=(root/'compound-controls/table7.publisher-rendered.txt').read_bytes()
    assert digest(study_raw)==prior['controls']['rendered_sha256']
    all_words=producer.words|_words(study_raw.decode())
    audit=ExposureAudit(frozenset(all_words),json.dumps({'exposure_words':len(all_words),'exposure_sha256':_digest(sorted(all_words))}))
    print('FINAL_WORDS',json.dumps(audit.report(),sort_keys=True),flush=True)

    primary=[]
    for sid,name in [('TOK-D096','swe'),('TOK-D097','swe.derivational.v1.tsv')]:
     rb=(root/'verified'/f'{sid}.native-selection.receipt.json').read_bytes()
     assert digest(rb)==old['private_primary_receipts'][sid]
     rec=json.loads(rb); raw=(root/'verified'/name).read_bytes()
     assert digest(raw)==rec['sha256'] and len(raw)==rec['bytes_verified']
     primary.append(Original(raw,rec['sha256']))
    part,proposal=prepare_development(inflections=primary[0],derivations=primary[1],exposure_words=tuple(old['exposure_words']))
    assert part.report()==old['partition'] and proposal.report()['proposal_sha256']==old['proposal_sha256']
    narrow,transition=narrow_proposed_partition(part,inflections=primary[0],derivations=primary[1],audit=audit)
    # Confirm additional exclusions only relative to the most recent prior freeze.
    from experiments.morphology_exposure_audit import ExposureAudit
    a0=ExposureAudit(frozenset(prior['words']),json.dumps({}))
    old_narrow,_=narrow_proposed_partition(part,inflections=primary[0],derivations=primary[1],audit=a0)
    assert old_narrow.report()==prior['narrowed_partition']
    assert all(narrow._members[w] in (arm,'excluded') for w,arm in old_narrow._members.items())
    src=published_stimuli((root/'compound-controls/table7.publisher-rendered.txt').read_bytes(),expected_sha256=prior['controls']['rendered_sha256'])
    ext,strict=freeze_external_controls(src,part,exposure_words=tuple(sorted(audit.words)))
    print('NARROW',json.dumps({'cases':{kind:{arm:len(proposal.proposed_cases(narrow,arm=arm,kind=kind)) for arm in ('development','heldout')} for kind in ('inflection','derivation')},'families':narrow.report()['families'],'transition':transition,'external':ext.report()['selected'],'strict':strict.report()['strict_selected']},sort_keys=True),flush=True)
    from experiments.saol_citation_lexicon import project_citation_lexicon
    saol=root/'saol14'
    citation=project_citation_lexicon((saol/'saol14-faksimil.jsonl').read_bytes(),
        receipt_bytes=(saol/'TOK-D091.native-selection.receipt.json').read_bytes(),
        receipt_sha256=old['citation']['receipt_sha256'])
    assert citation.report()==old['citation']
    assert len(__import__('os').sched_getaffinity(0))==2
    return locals()

import os
from pathlib import Path
import runpy
import json
from hashlib import sha256
from experiments.compoundpiece_qualification import *
from experiments.morphology_fixture_exposure import fixture_exposure
from experiments.morphology_exposure_audit import _words
from experiments.morphology_development import TaskQuery
from experiments.morphology_eval import evaluate
from experiments.morphology_exposure_audit import ExposureAudit
from experiments.morphology_partition import _digest
from experiments.compound_editorial_qualification import *
from experiments.morphology_source_preflight import _norm
from experiments.morphology_eval import evaluate_distinct_pairs
import time

def reconstruct(private_dir, cp_index_catalog, editorial_index_catalog, receipt_dir):
    receipt_dir=Path(receipt_dir)
    assert len(os.sched_getaffinity(0)) == 2
    assert not os.environ.get('MORPH_SCORE') and not os.environ.get('MORPH_FREEZE')
    state=_historical_context(private_dir)
    root=state['root']; cp=root/'compoundpiece'; prior=state['audit']; primary=state['part']
    # Match earlier committed exposure receipt before adding exact merged diff scan.
    old_report=json.loads(Path('experiments/morphology_development/receipt_20261230_reference_freeze.json').read_text())
    assert prior.report()==old_report['prior_study_exposure']
    pins={p:tuple(v) for p,v in json.loads((cp/'current-pins.json').read_text()).items()}
    audit=fixture_exposure(files={p:Path(p).read_bytes() for p in pins},pins=pins,commit='2cb115506f06ede57785f97c526d0b9e68857102',prior_words=tuple(sorted(prior.words)))
    # Also screen every newly authored fixture/module in the candidate PR before scoring.
    exposure=set(audit.words)
    new_paths=('experiments/compoundpiece_qualification.py','tests/test_compoundpiece_qualification.py')
    for path in new_paths:
        exposure |= _words(Path(path).read_text())
    # Native receipts: exact source byte checks, no assumption of independent licence verification.
    def pin(p):return sha256(p.read_bytes()).hexdigest()
    rp={}
    for name,folder in [('train.csv',cp),('valid.csv',cp),('CodeRoomor_v01_lemgramView.csv',root/'coderoomor-exposure'),('CodeRoomor_v01_morphemeView.csv',root/'coderoomor-exposure'),('swewic.zip',root/'swewic-exposure')]:
        rec=folder/(name+'.189.receipt.json')
        r=json.loads(rec.read_text())
        assert r['sha256']==pin(folder/name) and r['bytes_verified']==(folder/name).stat().st_size and not r['training_authorized']
        rp[name]=pin(rec)
    train,train_counts=read_reference((cp/'train.csv').read_bytes(),(cp/'train.csv.189.receipt.json').read_bytes(),receipt_sha256=rp['train.csv'],filename='train.csv')
    valid,valid_counts=read_reference((cp/'valid.csv').read_bytes(),(cp/'valid.csv.189.receipt.json').read_bytes(),receipt_sha256=rp['valid.csv'],filename='valid.csv')
    cohorts=select_cohorts(train,valid,exposure=exposure,primary=primary)
    # Predeclared exact index commit and canonical blob hash resolved by connector.
    index=Path(cp_index_catalog).resolve()
    protocol={'evidence_class':'compoundpiece-qualification-freeze-v1','producer_commit':'547e2d64c12f151ac850729ad103c0787ca6b512',
     'index_commit':'e15985e8db88f211d4efd6d751a495a720754d2b',
     'canonical_catalog_sha256':pin(index/'README.md'),'intake_plan_sha256':pin(index/'INTAKE_PLAN.json'),
     'original_receipts_sha256':rp,'prior_exposure':prior.report(),'merged_diff_exposure':audit.report(),
     'source_counts':{'train':train_counts,'valid':valid_counts},'cohorts':cohorts.report,
     'citation':state['citation'].report(), 'configurations':CONFIGS,'cpu_cores':2,
     'gate':{'min_positive':MIN_POSITIVE,'min_negative':MIN_NEGATIVE,
             'min_strict_positive':MIN_STRICT_POSITIVE,'min_exact_gain':MIN_EXACT_GAIN,
             'max_false_split_increase':MAX_FALSE_SPLIT_INCREASE,
             'independent_human_reference_and_fresh_distinct_lexeme_pairs_required_for_promotion':True},
     'selection':'development paired exact gain then fewer false splits; reject false-split increase >5pp or derivation split regression; if no candidate eligible retain baseline-veto comparator and no promotion',
     'prior_heldout_scored':False,'training_performed':False}
    assert __debug__
    ed=root/'compound-editorial-189'

    assert json.loads((receipt_dir/'compoundpiece_freeze.json').read_text())==protocol
    assert pin(receipt_dir/'compoundpiece_freeze.json')=='480ab06ffca3e9c524b046e01bb3d8768c99cc168318821e6f578c6d1a16e99d'
    assert pin(receipt_dir/'compoundpiece_development.json')=='a7d9380c8955982732459d6bf30076cb28a6206f8068ec2a6fff703450d32292'
    additional_paths=('experiments/compound_editorial_qualification.py','tests/test_compound_editorial_qualification.py')
    additional_words=set()
    for path in additional_paths:
        additional_words |= _words(Path(path).read_text())
    assert not any(_norm(r.word) in additional_words for r in cohorts.validation)
    exposure |= additional_words
    epins={f:pin(ed/(f+'.receipt.json')) for f in ('swe_swe.xml','candidates.sv.txt')}
    emea,ec=read_emea((ed/'candidates.sv.txt').read_bytes(),(ed/'candidates.sv.txt.receipt.json').read_bytes(),receipt_sha=epins['candidates.sv.txt'])
    lexin,links,lc=read_lexin((ed/'swe_swe.xml').read_bytes(),(ed/'swe_swe.xml.receipt.json').read_bytes(),receipt_sha=epins['swe_swe.xml'])
    # Use narrowed primary family map for new editorial controls.
    arms,pairs,rep=freeze_editorial(emea,lexin,links,prior=exposure,primary=state['narrow'],cp_train=train,cp_valid=valid)
    edindex=Path(editorial_index_catalog).resolve()
    fr={'evidence_class':'compound-editorial-qualification-freeze-v1',
        'producer_commit':'c82aa3d014004bbeb0c21b3294238638d7de41c0',
        'index_commit':'7a8baa7f2c2f6884a4fabffd11a8869753e85ed1',
        'index_catalog_sha256':pin(edindex/'README.md'),'intake_plan_sha256':pin(edindex/'INTAKE_PLAN.json'),
        'cp_freeze_sha256':pin(receipt_dir/'compoundpiece_freeze.json'),'first_development_sha256':pin(receipt_dir/'compoundpiece_development.json'),
        'editorial_native_receipt_sha256':epins,'source_counts':{'emea':ec,'lexin':lc},
        'cohorts':rep,'exposure_sha256':_digest(sorted(exposure)),
        'narrowed_primary_partition_sha256':state['narrow'].report()['partition_sha256'],
        'candidate_arms':{k:list(v) for k,v in GUARDED_ARMS.items()},
        'no_validation_predictions':True,'no_prior_heldout_predictions':True,'cpu_cores':2,
        'thresholds':{'positive':100,'negative':50,'strict_positive':20,'exact_gain':0.05,'negative_delta_max':0.05,
                     'distinct_pairs':30,'edit_one_pairs':5,'minimum_pair_resolved_coverage':0.70,'false_merges':0},
        'development_selection':'largest exact positive count among compoundpiece development configurations with no increase vs baseline-veto in C8 development split count and at most 5pp additional labelled negative splits; ties favor fewer splits then baseline; no editorial predictions or labels used for parameter selection'}
    expected=json.loads((receipt_dir/'editorial_freeze.json').read_text())
    if fr!=expected:
        raise ValueError("editorial freeze mismatch")
    return {"compoundpiece_freeze_reconstructed":True,
            "editorial_freeze_reconstructed":True,"inference_performed":False}


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir",required=True)
    parser.add_argument("--cp-index-catalog",required=True)
    parser.add_argument("--editorial-index-catalog",required=True)
    parser.add_argument("--receipt-dir",default="experiments/compound_qualification_20261230")
    args=parser.parse_args()
    print(json.dumps(reconstruct(args.private_dir,args.cp_index_catalog,args.editorial_index_catalog,args.receipt_dir),sort_keys=True))
