"""Independent EXP008 frozen-receipt auditor; no model inference or training."""

from collections import Counter
from dataclasses import asdict
import hashlib
import json
import lzma
import math
from pathlib import Path

from fixture import make_fixture

ROOT=Path(__file__).parent
SOURCE_COMMIT='e252ed735fcbd8bf2be6077f206147307d63ae79'
RAW_SHA256='2ed4a04702fd5054da688e9abe11115a6b2ceaa92892116c4c5dda4a3c10972f'
ARCHIVE_SHA256='707830a5c417555419f516ada598e0dc402dc582c5e0a90a7bda4f55d05d1497'
SOURCE_SHA256={
 'src/tokenizer_engine/compounds.py':'f45edcbbe9c2b42e419c48aafc98958de8b639ac7bc7e97f666026f96fc361f5',
 'experiments/compound_lattice/benchmark.py':'9f869016c6ec1001659ac4a692aa2d9be1e7979eeb91a70baa16b71c923f47fc',
 'experiments/compound_lattice/fixture.py':'3eb694f4f1a9a0230986efd0181d08eb65bca6488adb2e448136aabd17822246',
}
ARMS=('no_split','greedy_exact','dp_exact','dp_s','dp_s_edit','dp_s_edit_e')


def verify_document(doc:dict)->dict:
    vocab,splits=make_fixture()
    if (doc.get('experiment')!='008' or doc.get('synthetic_only') is not True
            or doc.get('source_commit')!=SOURCE_COMMIT
            or doc.get('source_sha256')!=SOURCE_SHA256
            or doc.get('lexicon_size')!=len(vocab)):
        raise ValueError('source, fixture or lexicon identity invalid')
    if doc.get('cpu_affinity') is None or len(doc['cpu_affinity'])!=2:
        raise ValueError('two-CPU policy violated')
    if doc.get('arms')!=list(ARMS) or set(doc['results'])!=set(ARMS):
        raise ValueError('incomplete or modified method grid')
    sizes={split:len(rows) for split,rows in splits.items()}
    if doc.get('split_sizes')!=sizes:
        raise ValueError('split-size mismatch')
    fixture_hash=hashlib.sha256(json.dumps(
       {key:[asdict(row) for row in rows] for key,rows in splits.items()},
       sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    if doc.get('fixture_sha256')!=fixture_hash:
        raise ValueError('regenerated fixture SHA-256 mismatch')
    expected={(arm,split,row.source_id):row for arm in ARMS for split,rows in splits.items() for row in rows}
    seen={}; by_cohort={}
    for r in doc['per_row']:
        key=(r['arm'],r['split'],r['source_id'])
        if key not in expected or key in seen:
            raise ValueError('unexpected/duplicate per-row evidence')
        row=expected[key]
        if (r['word']!=row.word or r['group']!=row.group or
                tuple(r['gold_cuts'])!=row.cuts or tuple(r['gold_lexemes'])!=row.lexemes):
            raise ValueError('row identity or gold annotation mismatch')
        cuts=r['pred_cuts']
        if (not isinstance(cuts,list) or cuts!=sorted(set(cuts)) or
                any(type(c) is not int or c<1 or c>=len(row.word) for c in cuts)):
            raise ValueError('invalid surface cut offsets')
        if (r['status'] not in ('unknown','recognized') or
                len(r['pred_lexemes'])!=len(cuts)+1 or
                r['round_trip'] is not True or not math.isfinite(r['score'])):
            raise ValueError('invalid candidate status, score or reconstruction')
        if r['status']=='unknown' and (cuts or r['pred_lexemes']!=[None]):
            raise ValueError('unknown output must be unsplit')
        seen[key]=r
        by_cohort.setdefault((r['arm'],r['split']),[]).append((row,r))
    if set(seen)!=set(expected):
        raise ValueError('incomplete per-row evidence')
    summary={}
    for arm in ARMS:
        summary[arm]={}
        run=doc['results'][arm]
        if (not math.isfinite(run['elapsed_seconds']) or run['elapsed_seconds']<0 or
                set(run['metrics'])!=set(sizes)):
            raise ValueError('invalid runtime or cohort grid')
        for split,rows in splits.items():
            item=run['metrics'][split]
            rows_out=by_cohort[(arm,split)]
            hits=lemmas=abst=round_trips=false_splits=tp=fp=fn=0
            group=Counter()
            by_group={}
            for row,rec in rows_out:
                predicted=set(rec['pred_cuts']);gold=set(row.cuts)
                match=predicted==gold
                identity=match and tuple(rec['pred_lexemes'])==row.lexemes
                hits+=match;lemmas+=identity;abst+=rec['status']=='unknown'
                round_trips+=rec['round_trip']
                false_splits+=row.group=='known_simplex' and bool(predicted)
                tp+=len(predicted & gold);fp+=len(predicted-gold);fn+=len(gold-predicted)
                group[row.group]+=1
                bucket=by_group.setdefault(row.group,{'n':0,'exact':0,'lemma_exact':0,'abstain':0,'false_splits':0})
                bucket['n']+=1;bucket['exact']+=match;bucket['lemma_exact']+=identity
                bucket['abstain']+=rec['status']=='unknown'
                bucket['false_splits']+=row.group=='known_simplex' and bool(predicted)
            if group!=Counter(r.group for r in rows):
                raise ValueError('group coverage mismatch')
            vals={'n':len(rows),'exact':hits,'lemma_exact':lemmas,
                  'utf8_roundtrips':round_trips,'abstain':abst,
                  'false_splits':false_splits,'tp':tp,'fp':fp,'fn':fn}
            if any(item.get(k)!=v for k,v in vals.items()) or item.get('by_group')!=by_group:
                raise ValueError('cohort metric totals mismatch')
            p=tp/(tp+fp) if tp+fp else 0.
            q=tp/(tp+fn) if tp+fn else 0.
            f=2*p*q/(p+q) if p+q else 0.
            values={'exact_rate':hits/len(rows),'lemma_exact_rate':lemmas/len(rows),
                    'precision':p,'recall':q,'f1':f}
            if any(not math.isfinite(item[k]) or abs(item[k]-v)>1e-12 for k,v in values.items()):
                raise ValueError('recomputed F1 or rate mismatch')
            summary[arm][split]={'n':len(rows),'exact':hits,'lemma_exact':lemmas,'f1':f}
    return summary


def unpacked_receipt(path:Path=ROOT/'receipt_008.packed.json.xz') -> dict:
    compressed=path.read_bytes()
    if hashlib.sha256(compressed).hexdigest()!=ARCHIVE_SHA256:
        raise ValueError('compressed evidence digest mismatch')
    packed=json.loads(lzma.decompress(compressed),
                      parse_constant=lambda k:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
    if packed.get('schema')!='exp008-packed/v1':
        raise ValueError('wrong packed evidence schema')
    doc=packed['meta']
    predicted=packed['predictions']
    _,splits=make_fixture()
    expected_rows=[(arm,split,row) for arm in ARMS
                   for split,rows in splits.items() for row in rows]
    if len(predicted)!=len(expected_rows):
        raise ValueError('incomplete packed prediction grid')
    doc['per_row']=[]
    for (arm,split,row),item in zip(expected_rows,predicted):
        if not isinstance(item,list) or len(item)!=5:
            raise ValueError('invalid packed prediction fields')
        cuts,lemmas,status,score,round_trip=item
        doc['per_row'].append({
          'arm':arm,'split':split,'source_id':row.source_id,'group':row.group,
          'word':row.word,'gold_cuts':row.cuts,'gold_lexemes':row.lexemes,
          'pred_cuts':cuts,'pred_lexemes':lemmas,'status':status,
          'score':score,'round_trip':round_trip})
    reconstructed=json.dumps(doc,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()+b'\n'
    if hashlib.sha256(reconstructed).hexdigest()!=RAW_SHA256:
        raise ValueError('reconstructed original raw receipt digest mismatch')
    return doc


def audit(path:Path=ROOT/'receipt_008.packed.json.xz') -> dict:
    for rel,expected in SOURCE_SHA256.items():
        if hashlib.sha256((ROOT.parents[1]/rel).read_bytes()).hexdigest()!=expected:
            raise ValueError('frozen implementation/source digest mismatch')
    return verify_document(unpacked_receipt(path))


if __name__=='__main__':
    print(json.dumps(audit(),sort_keys=True,indent=2))
