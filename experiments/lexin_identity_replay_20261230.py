"""Post-run source-only reconstruction of #189's lexical-identity freeze.

Independent approval, exact receipt-bound files and earlier private exposure
manifests are required. No training, prediction or per-row output; no
re-scoring the consumed pair, compound or #188 heldout controls.
"""
import os,time,csv,io,json
from pathlib import Path
from hashlib import sha256
import xml.etree.ElementTree as ET
from experiments.compound_qualification_replay_20261230 import _historical_context
from experiments.morphology_fixture_exposure import fixture_exposure
from experiments.morphology_exposure_audit import _words
from experiments.morphology_partition import _digest
from experiments.lexin_identity_controls import read_citations,freeze_pairs,score_pairs

def reconstruct(private_dir,index_catalog,receipt_dir):
    if not __debug__ or len(os.sched_getaffinity(0))!=2:
        raise ValueError('enabled assertions and exactly two CPU cores required')
    root=Path(private_dir).resolve()
    ed=root/'compound-editorial-189';cp=root/'compoundpiece';repo_receipts=Path(receipt_dir).resolve()

    s=_historical_context(root)
    assert s['audit'].report()==json.loads((repo_receipts/'compoundpiece_freeze.json').read_text())['prior_exposure']
    pins={p:tuple(v) for p,v in json.loads((cp/'current-pins.json').read_text()).items()}
    audit=fixture_exposure(files={p:Path(p).read_bytes() for p in pins},pins=pins,commit='2cb115506f06ede57785f97c526d0b9e68857102',prior_words=tuple(sorted(s['audit'].words)))
    exposure=set(audit.words)
    new_paths=['experiments/compoundpiece_qualification.py','tests/test_compoundpiece_qualification.py','experiments/compound_editorial_qualification.py','tests/test_compound_editorial_qualification.py','experiments/lexin_identity_controls.py','tests/test_lexin_identity_controls.py','experiments/verify_compound_qualification.py','experiments/compound_qualification_replay_20261230.py','experiments/compound_qualification_20261230/README.md']
    for p in new_paths:exposure |= _words(Path(p).read_text())
    # All source targets/constituents observed in prior CP/EMEA/editorial examples,
    # not just selected positive/negative rows. No Lexin definitions or paradigms.
    prior_count=len(exposure)
    for name in ('train.csv','valid.csv'):
     for row in csv.DictReader(io.StringIO((cp/name).read_text())):
      if row['lang']=='sv':exposure |= _words(row['word']+' '+row['segmentation'])
    for line in (ed/'candidates.sv.txt').read_text().splitlines():
     exposure |= _words(line)
    raw=(ed/'swe_swe.xml').read_bytes()
    for el in ET.fromstring(raw).iter('Compound'):
     exposure |= _words(el.text or '')
    receipt=(ed/'swe_swe.xml.identity.receipt.json').read_bytes();rp=sha256(receipt).hexdigest()
    assert rp=='0972e30caf7f212949c7fd3c634de5475bad25f4463b1c6a037bb50ce723ea1a'
    rows,counts=read_citations(raw,receipt,receipt_sha=rp)
    pairs,strata,report=freeze_pairs(rows,exposure=exposure,primary=s['part'])
    def pin(path):return sha256(Path(path).read_bytes()).hexdigest()
    index=Path(index_catalog).resolve()
    fr={'evidence_class':'lexin-citation-distinct-pair-freeze-v1','producer_commit':'5c42d82e3e73efa25cee3ecbf782c75ce5f3af76',
        'index_commit':'9c936a2c2a6d8504a57c4f07d704e04c57de5b46','catalog_sha256':pin(index/'README.md'),
        'intake_sha256':pin(index/'INTAKE_PLAN.json'),'native_receipt_sha256':rp,
        'editorial_score_sha256':pin(repo_receipts/'editorial_score.json'),
        'previous_exposure_words':prior_count,'exposure_words_after_all_prior_source_labels':len(exposure),
        'primary_partition_sha256':s['part'].report()['partition_sha256'],
        'counts':counts,'pairs':report,'cpu_cores':2,'training_performed':False,'no_inference_before_freeze':True,
        'thresholds':{'pairs':30,'edit_one':5,'minimum_resolved_coverage':0.70,'false_merges':0},
        'selection':'same grammatical category, distinct article/lemma/variant IDs, no marked variants or ambiguous citation spellings, one pair per editorial identity, true edit-one first then same prefix and length delta <=2; no inference lexicon consulted for selection'}
    expected=json.loads((repo_receipts/'identity_freeze.json').read_text())
    if fr!=expected:
        raise ValueError("identity freeze mismatch")
    return {"identity_freeze_reconstructed":True,"pairs":len(pairs),
            "inference_performed":False}


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir",required=True)
    parser.add_argument("--index-catalog",required=True)
    parser.add_argument("--receipt-dir",default="experiments/compound_qualification_20261230")
    args=parser.parse_args()
    print(json.dumps(reconstruct(args.private_dir,args.index_catalog,args.receipt_dir),sort_keys=True))
