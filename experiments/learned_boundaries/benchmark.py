"""EXP007: train-only Unicode-gap classifier, held-out boundary and task checks.

Synthetic authored affixes; no real-language boundary or tokenizer claim.
"""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sys
import time

import numpy as np
import sklearn
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from threadpoolctl import threadpool_limits

BASE = Path(__file__).resolve().parents[1] / 'interior_identifiability'
sys.path.insert(0, str(BASE))
from fixture import COUNTS, Row, make_splits  # noqa: E402

BOUNDARY_ARMS = ('learned', 'shuffled', 'uniform')
TASK_ARMS = ('oracle', 'learned', 'shuffled', 'uniform', 'char_tfidf')


def gold_gaps(row: Row) -> tuple[int, ...]:
    n = 0
    cuts = []
    for component in row.components[:-1]:
        n += len(component)
        cuts.append(n)
    if n >= len(row.text) or not all(0 < cut < len(row.text) for cut in cuts):
        raise ValueError('bad authored component boundaries')
    return tuple(cuts)


def gap_features(word: str) -> list[dict[str, str]]:
    """Categorical contexts at all Unicode-codepoint gaps, no gold/label inputs."""
    result = []
    for i in range(1, len(word)):
        left, right = word[:i], word[i:]
        f = {f'L{k}': left[-k:] for k in (1, 2, 3)}
        f.update({f'R{k}': right[:k] for k in (1, 2, 3)})
        f['cross1'] = left[-1:] + '|' + right[:1]
        f['cross2'] = left[-2:] + '|' + right[:2]
        result.append(f)
    return result


def boundary_training(rows: list[Row], shuffled: bool = False) -> tuple[list[dict[str,str]], np.ndarray]:
    rng = np.random.default_rng(11)
    features, labels = [], []
    for row in rows:
        f = gap_features(row.text)
        true = set(gold_gaps(row))
        y = np.array([int(i in true) for i in range(1, len(row.text))], dtype=np.int64)
        if shuffled:
            y = rng.permutation(y)
        features.extend(f)
        labels.extend(y.tolist())
    return features, np.array(labels, dtype=np.int64)


def fit_boundary(rows: list[Row], shuffled: bool = False):
    start = time.perf_counter()
    features, labels = boundary_training(rows, shuffled)
    vectorizer = DictVectorizer()
    x = vectorizer.fit_transform(features)
    clf = LogisticRegression(max_iter=1000, C=1, class_weight='balanced', random_state=0)
    clf.fit(x, labels)
    return vectorizer, clf, {'training_gaps': len(labels), 'training_positives': int(labels.sum()),
                             'features': x.shape[1], 'fit_seconds': time.perf_counter()-start,
                             'converged': bool(max(clf.n_iter_) < 1000),
                             'shuffled_training_targets': shuffled}


def thresholded(row: Row, vectorizer, clf) -> tuple[tuple[int,...], tuple[int,...]]:
    probabilities = clf.predict_proba(vectorizer.transform(gap_features(row.text)))[:, 1]
    raw = tuple(i+1 for i, value in enumerate(probabilities) if value >= .5)
    chosen = set(raw)
    # The experiment permits 3 or 4 parts; no per-example true count is supplied.
    if len(chosen) > 3:
        chosen = set(sorted(chosen, key=lambda gap: (-probabilities[gap-1], gap))[:3])
    if len(chosen) < 2:
        for gap in sorted(range(1, len(row.text)), key=lambda gap: (-probabilities[gap-1], gap)):
            chosen.add(gap)
            if len(chosen) == 2:
                break
    return raw, tuple(sorted(chosen))


def uniform_cuts(row: Row) -> tuple[int,...]:
    n = len(row.text)
    return (n//3, 2*n//3)


def segment_at(word: str, cuts: tuple[int,...]) -> tuple[str,...]:
    if (len(cuts) not in (2,3) or tuple(sorted(set(cuts))) != cuts
            or cuts[0] <= 0 or cuts[-1] >= len(word)):
        raise ValueError('invalid predicted Unicode cuts')
    indices = (0, *cuts, len(word))
    parts = tuple(word[a:b] for a,b in zip(indices, indices[1:]))
    if not all(parts) or ''.join(parts) != word:
        raise ValueError('segmentation not reversible')
    return parts


def task_features(rows: list[Row], cut_list: list[tuple[int,...]]) -> np.ndarray:
    x = np.zeros((len(rows), 4, 256), dtype=np.float64)
    for i, (row,cuts) in enumerate(zip(rows, cut_list)):
        parts = segment_at(row.text, cuts)
        slots = ((0, parts[0]), (1, parts[1]), (3, parts[-1]))
        if len(parts) == 4:
            slots += ((2, parts[2]),)
        for slot, token in slots:
            bs = token.encode('utf-8')
            x[i,slot] = np.bincount(np.frombuffer(bs, dtype=np.uint8), minlength=256) / len(bs)
    return x.reshape(len(rows), -1)


def boundary_metrics(rows: list[Row], guesses: list[tuple[int,...]]) -> dict:
    total_tp=total_fp=total_fn=exact=0
    by_count = {}
    for count in COUNTS:
        indices = [i for i,r in enumerate(rows) if len(r.components)==count]
        tp=fp=fn=match=0
        pred_counts=Counter()
        for i in indices:
            gold,pred = set(gold_gaps(rows[i])),set(guesses[i])
            tp += len(gold & pred)
            fp += len(pred-gold)
            fn += len(gold-pred)
            match += int(gold == pred)
            pred_counts[len(pred)] += 1
        total_tp+=tp; total_fp+=fp; total_fn+=fn; exact+=match
        precision=tp/(tp+fp) if tp+fp else 0.
        recall=tp/(tp+fn) if tp+fn else 0.
        f1=2*precision*recall/(precision+recall) if precision+recall else 0.
        by_count[str(count)] = {'n':len(indices),'exact':match,'exact_rate':match/len(indices),
                                'tp':tp,'fp':fp,'fn':fn,'precision':precision,'recall':recall,'f1':f1,
                                'predicted_cuts':{str(k):v for k,v in sorted(pred_counts.items())}}
    precision=total_tp/(total_tp+total_fp) if total_tp+total_fp else 0.
    recall=total_tp/(total_tp+total_fn) if total_tp+total_fn else 0.
    return {'n':len(rows),'exact':exact,'exact_rate':exact/len(rows),
            'tp':total_tp,'fp':total_fp,'fn':total_fn,'precision':precision,'recall':recall,
            'f1':2*precision*recall/(precision+recall) if precision+recall else 0.,
            'by_count':by_count}


def task_metrics(rows: list[Row], probs: np.ndarray) -> dict:
    gold=np.array([r.label for r in rows])
    predicted=probs.argmax(axis=1)
    result={}
    for name, indices in [('total',range(len(rows)))] + [
            (str(k),[i for i,r in enumerate(rows) if len(r.components)==k]) for k in COUNTS]:
        indices=np.array(list(indices))
        correct=int((gold[indices]==predicted[indices]).sum())
        result[name]={'n':len(indices),'correct':correct,'accuracy':correct/len(indices),
                      'log_loss':float(log_loss(gold[indices],probs[indices],labels=[0,1,2]))}
    return result


def run() -> dict:
    splits=make_splits()
    # Source fixture and row identities are fixed; labels are never supplied to gap features.
    for split,rows in splits.items():
        if not len({r.text for r in rows})==len(rows):
            raise ValueError('duplicate word in '+split)
    trained={}
    fitted={}
    for name in ('learned','shuffled'):
        vec,clf,meta=fit_boundary(splits['train'], shuffled=name=='shuffled')
        trained[name]=(vec,clf)
        fitted[name]=meta
    boundary_scores={}; task_scores={}
    classified={}
    for split in ('validation','test'):
        rows=splits[split]
        classified[split]={'oracle':[gold_gaps(row) for row in rows],
                           'uniform':[uniform_cuts(row) for row in rows]}
        boundary_scores[split]={}
        for name,(vec,clf) in trained.items():
            vals=[thresholded(row,vec,clf) for row in rows]
            classified[split][name]=[bounded for raw,bounded in vals]
            boundary_scores[split][name+'_raw']=boundary_metrics(rows,[raw for raw,bounded in vals])
            boundary_scores[split][name]=boundary_metrics(rows,classified[split][name])
        boundary_scores[split]['uniform']=boundary_metrics(rows,classified[split]['uniform'])
    start=time.perf_counter()
    clf=LogisticRegression(max_iter=1000, C=10, random_state=0)
    x=task_features(splits['train'],[gold_gaps(r) for r in splits['train']])
    clf.fit(x,[r.label for r in splits['train']])
    fitted['all']={'parameters':int(clf.coef_.size+clf.intercept_.size),'features':x.shape[1],
                   'fit_seconds':time.perf_counter()-start,'converged':bool(max(clf.n_iter_)<1000)}
    start=time.perf_counter()
    vectorizer=TfidfVectorizer(analyzer='char', ngram_range=(2,5))
    x=vectorizer.fit_transform([r.text for r in splits['train']])
    tfclf=LogisticRegression(max_iter=1000,C=10,random_state=0)
    tfclf.fit(x,[r.label for r in splits['train']])
    fitted['char_tfidf']={'parameters':int(tfclf.coef_.size+tfclf.intercept_.size),'features':x.shape[1],
                         'fit_seconds':time.perf_counter()-start,'converged':bool(max(tfclf.n_iter_)<1000)}
    for split in ('validation','test'):
        rows=splits[split]
        task_scores[split]={}
        for name,cuts in classified[split].items():
            task_scores[split][name]=task_metrics(rows,clf.predict_proba(task_features(rows,cuts)))
        task_scores[split]['char_tfidf']=task_metrics(rows,tfclf.predict_proba(
            vectorizer.transform([r.text for r in rows])))
    return {'fitted':fitted,'boundary':boundary_scores,'task':task_scores}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-commit',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if len(args.source_commit)!=40 or any(c not in '0123456789abcdef' for c in args.source_commit):
        parser.error('requires frozen exact source commit')
    if args.output.exists():
        parser.error('never overwrite old evidence')
    affinity=sorted(os.sched_getaffinity(0))
    if len(affinity)!=2:
        raise RuntimeError('exactly two CPU-affinity cores required')
    paths=(Path(__file__),BASE/'fixture.py',BASE/'benchmark.py')
    hashes={str(p.relative_to(Path(__file__).resolve().parents[1])):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths}
    with threadpool_limits(limits=2):
        result=run()
    if hashes!={str(p.relative_to(Path(__file__).resolve().parents[1])):hashlib.sha256(p.read_bytes()).hexdigest()
               for p in paths}:
        raise RuntimeError('source changed during fit')
    data={'experiment':'007','synthetic_only':True,'source_commit':args.source_commit,
          'source_sha256':hashes,'cpu_affinity':affinity,'threads':2,
          'numpy':np.__version__,'sklearn':sklearn.__version__,'python':platform.python_version(),
          'split_sizes':{'train':432,'validation':144,'test':144},'total_fits':4,**result}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open('x') as out:
        json.dump(data,out,sort_keys=True,allow_nan=False,indent=2)
        out.write('\n')
    print(json.dumps({'test_boundary':{name:{k:s[k] for k in ('exact','n','f1')}
                                       for name,s in result['boundary']['test'].items()},
                      'test_task':{name:score['total'] for name,score in result['task']['test'].items()}},indent=2))


if __name__=='__main__':
    main()
