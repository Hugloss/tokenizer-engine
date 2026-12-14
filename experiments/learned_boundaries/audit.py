"""Read and validate EXP007 lossless raw evidence, independent of sklearn fitting."""

from collections import Counter
import hashlib
import json
import lzma
import math
from pathlib import Path

ROOT=Path(__file__).parent
EXPERIMENTS=ROOT.parent
SOURCE_COMMIT='104c8edd31dff146d3673fdc9b8237e677d61c9b'
ARCHIVE_SHA256='e66b02b3c5124c64accd04a72df2b28eb730ab989618c5fbc66ab204ddbe2528'
RAW_SHA256='f19d38cf1f22747c19d1565c985dd4e312f103e212ce4ffb0cfa252aec0583d4'
SOURCE_SHA256={
    'interior_identifiability/benchmark.py':'4f6506886814f1099c37629ccd9f7e227510672d254fbccb3fc317a3bfd7dfac',
    'interior_identifiability/fixture.py':'433354eb9f0921bc0d01d07ab8868c0afd80391509d275d5d42765ca630ba5b4',
    'learned_boundaries/benchmark.py':'b2934524efa3e26f36d5e6f820358619b66cc5d4cc57436bfdaf59d787e4b5a7',
}
BOUNDS={'learned','learned_raw','shuffled','shuffled_raw','uniform'}
TASKS={'oracle','learned','shuffled','uniform','char_tfidf'}
SPLITS={'train':432,'validation':144,'test':144}


def verify_document(doc:dict)->dict:
    if (doc.get('experiment')!='007' or doc.get('synthetic_only') is not True
            or doc.get('source_commit')!=SOURCE_COMMIT or doc.get('source_sha256')!=SOURCE_SHA256):
        raise ValueError('source identity mismatch')
    if (doc.get('split_sizes')!=SPLITS or doc.get('total_fits')!=4
            or len(doc.get('cpu_affinity',[]))!=2 or doc.get('threads')!=2):
        raise ValueError('fit counts, split sizes or CPU policy invalid')
    fitted=doc.get('fitted',{})
    if set(fitted)!={'learned','shuffled','all','char_tfidf'}:
        raise ValueError('incomplete fit grid')
    for key,fit in fitted.items():
        if fit.get('converged') is not True or not math.isfinite(fit['fit_seconds']) or fit['fit_seconds']<0:
            raise ValueError('invalid convergence/fit status')
        if key in ('learned','shuffled'):
            if (fit['training_positives']!=1080 or fit['training_gaps']!=16632
                    or fit['shuffled_training_targets']!=(key=='shuffled')):
                raise ValueError('wrong boundary fit policy')
        elif key=='all' and (fit['features']!=1024 or fit['parameters']!=3075):
            raise ValueError('wrong downstream model capacity')
    if set(doc.get('boundary',{}))!={'validation','test'} or set(doc.get('task',{}))!={'validation','test'}:
        raise ValueError('missing validation or test cohort')
    for split in ('validation','test'):
        bounds,tasks=doc['boundary'][split],doc['task'][split]
        if set(bounds)!=BOUNDS or set(tasks)!=TASKS:
            raise ValueError('missing or duplicate metric arm')
        for arm,metric in bounds.items():
            if metric['n']!=144 or set(metric['by_count'])!={'3','4'}:
                raise ValueError('boundary denominator mismatch')
            tp=fp=fn=exact=0
            for count,cell in metric['by_count'].items():
                if cell['n']!=72 or sum(cell['predicted_cuts'].values())!=72:
                    raise ValueError('invalid per-count coverage')
                if cell['tp']+cell['fn']!=72*(int(count)-1):
                    raise ValueError('gold boundary count mismatch')
                for name in ('tp','fp','fn','exact'):
                    if type(cell[name]) is not int or cell[name]<0:
                        raise ValueError('invalid gap integer')
                if not 0<=cell['exact']<=72:
                    raise ValueError('exact boundary count invalid')
                p=cell['tp']/(cell['tp']+cell['fp']) if cell['tp']+cell['fp'] else 0.
                r=cell['tp']/(cell['tp']+cell['fn']) if cell['tp']+cell['fn'] else 0.
                f=2*p*r/(p+r) if p+r else 0.
                for observed,expected in ((cell['precision'],p),(cell['recall'],r),(cell['f1'],f),
                                          (cell['exact_rate'],cell['exact']/72)):
                    if not math.isfinite(observed) or abs(observed-expected)>1e-12:
                        raise ValueError('per-count boundary metric inconsistency')
                tp+=cell['tp'];fp+=cell['fp'];fn+=cell['fn'];exact+=cell['exact']
            if (tp,fp,fn,exact)!=(metric['tp'],metric['fp'],metric['fn'],metric['exact']):
                raise ValueError('boundary totals do not reconcile')
            p=tp/(tp+fp) if tp+fp else 0.;r=tp/(tp+fn) if tp+fn else 0.
            f=2*p*r/(p+r) if p+r else 0.
            for observed,expected in ((metric['precision'],p),(metric['recall'],r),
                                      (metric['f1'],f),(metric['exact_rate'],exact/144)):
                if not math.isfinite(observed) or abs(observed-expected)>1e-12:
                    raise ValueError('total boundary metric inconsistency')
        for arm,metric in tasks.items():
            if set(metric)!={'total','3','4'}:
                raise ValueError('missing task count')
            for key,cell in metric.items():
                n=144 if key=='total' else 72
                if cell['n']!=n or type(cell['correct']) is not int or not 0<=cell['correct']<=n:
                    raise ValueError('wrong task denominator')
                if (not math.isfinite(cell['accuracy']) or not math.isfinite(cell['log_loss'])
                        or cell['log_loss']<0 or abs(cell['accuracy']-cell['correct']/n)>1e-12):
                    raise ValueError('task accuracy/loss inconsistency')
            if (metric['total']['correct']!=metric['3']['correct']+metric['4']['correct']
                    or abs(metric['total']['log_loss']-(metric['3']['log_loss']+metric['4']['log_loss'])/2)>1e-10):
                raise ValueError('task count/loss mismatch')
    return {'boundary':{name:{k:doc['boundary']['test'][name][k] for k in ('n','exact','f1')}
                        for name in sorted(BOUNDS)},
            'task':{name:doc['task']['test'][name]['total'] for name in sorted(TASKS)}}


def audit(path:Path=ROOT/'receipt_007.json.xz')->dict:
    archive=path.read_bytes()
    if hashlib.sha256(archive).hexdigest()!=ARCHIVE_SHA256:
        raise ValueError('archive digest mismatch')
    raw=lzma.decompress(archive)
    if hashlib.sha256(raw).hexdigest()!=RAW_SHA256:
        raise ValueError('raw receipt digest mismatch')
    for name,expected in SOURCE_SHA256.items():
        if hashlib.sha256((EXPERIMENTS/name).read_bytes()).hexdigest()!=expected:
            raise ValueError('frozen source digest mismatch')
    doc=json.loads(raw,parse_constant=lambda k:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
    return verify_document(doc)


if __name__=='__main__':
    print(json.dumps(audit(),sort_keys=True,indent=2))
