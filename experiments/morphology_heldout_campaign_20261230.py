"""Post-run parameterized reproduction of the 2026-12-30 holdout campaign.

Use the documented producer commit for original inference, exact private
inputs and all receipt/manifest digests. This convenience replay was stored
after the run; it does not change or replace the frozen producer. It does
not fetch sources, store lexical inventories or publish publisher records.
By default it only reconstructs the freeze. Explicit scoring requires the
pre-inference commitment and a new output receipt (never re-score an
existing result). Any future replay requires the original narrow approvals.
"""
from pathlib import Path
import os
import json
from hashlib import sha256
from experiments.morphology_prior_exposure import replay_prior_exposure
from experiments.morphology_source_preflight import Original
from experiments.morphology_development import prepare_development
from experiments.morphology_exposure_audit import narrow_proposed_partition
from experiments.morphology_source_controls import published_stimuli, freeze_external_controls


def main():
    root=Path(os.environ['MORPHOLOGY_PRIVATE_DIR']).resolve()
    if not root.is_dir() or not __debug__:
        raise ValueError('existing private input directory and enabled assertions required')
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
    def load_manifest(name):
        d=root/'authored-exposure'/name
        m=json.loads((d/'manifest.json').read_text())
        files={};pins={}
        for i,rec in enumerate(m['entries']):
            raw=base64.b64decode((d/f'{i}.b64').read_bytes(),validate=True)
            assert len(raw)==rec['size'] and hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==rec['sha']
            files[rec['path']]=raw;pins[rec['path']]=(rec['sha'],rec['size'])
        return files,pins,m['commit']
    files,pins,commit=load_manifest('full-fixtures')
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
    from experiments.morphology_heldout import freeze_heldout
    cohort=freeze_heldout(narrow,proposal,inflections=primary[0],derivations=primary[1])
    print('COHORT',json.dumps(cohort.report(),sort_keys=True),flush=True)
    from experiments.saol_citation_lexicon import project_citation_lexicon
    from experiments.morphology_heldout import score_frozen_heldout
    saol=root/'saol14'
    citation=project_citation_lexicon((saol/'saol14-faksimil.jsonl').read_bytes(),
        receipt_bytes=(saol/'TOK-D091.native-selection.receipt.json').read_bytes(),
        receipt_sha256=old['citation']['receipt_sha256'])
    assert citation.report()==old['citation']
    assert len(os.sched_getaffinity(0))==2
    freeze={"evidence_class":"morphology-reference-holdout-campaign-freeze-v1",
            "producer_commit":commit,"index_commit":"b212e7860cb8ea8db4f4627832ac972a3e1b5f43",
            "previous_private_freeze_sha256":digest(prior_raw),
            "previous_authored_audit":{k:prior[k] for k in ("base_audit","supplement_audit","final_audit")},
            "historical_exposure":historical.report(),"fixture_exposure":fixtures.report(),
            "producer_exposure":producer.report(),"prior_study_exposure":audit.report(),
            "previous_partition_sha256":old_narrow.report()['partition_sha256'],
            "partition":narrow.report(),"transitions":transition,
            "reference_cohort":cohort.report(),"citation":citation.report(),
            "primary_receipt_sha256":old['private_primary_receipts'],
            "study_controls_after_replay":ext.report(),"strict_study_controls_after_replay":strict.report(),
            "cpu_affinity_count":2,"no_primary_predictions_before_freeze":True}
    out=root/'coderoomor-exposure'/'reference-freeze.aggregate.json'
    if os.environ.get('MORPH_FREEZE')=='1':
        fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f:json.dump(freeze,f,sort_keys=True,indent=2);f.write('\n')
        print('FROZEN',digest(out.read_bytes()),flush=True)
    elif os.environ.get('MORPH_SCORE')=='1':
        score_path=root/'coderoomor-exposure'/'reference-score.aggregate.json'
        if score_path.exists():
            raise FileExistsError('the frozen run already has a score receipt; do not rerun')
        raw=out.read_bytes()
        assert digest(raw)==os.environ['FREEZE_SHA256'] and json.loads(raw)==freeze
        results=score_frozen_heldout(cohort,expected_freeze=freeze['reference_cohort'],citation=citation)
        report={'evidence_class':'morphology-reference-holdout-campaign-score-v1',
            'freeze_sha256':digest(raw),'preinference_comment_id':int(os.environ['FREEZE_COMMENT_ID']),
            'producer_commit':freeze['producer_commit'],'index_commit':freeze['index_commit'],
            'cpu_affinity_count':2,'results':results}
        out=root/'coderoomor-exposure'/'reference-score.aggregate.json'
        fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f:json.dump(report,f,sort_keys=True,indent=2);f.write('\n')
        print('SCORED',digest(out.read_bytes()),json.dumps(results['results'],sort_keys=True),flush=True)


if __name__ == "__main__":
    main()
