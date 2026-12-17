"""Evaluate caller-provided historical/modern TSV splits without downloading data."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def load(path):
    raw = Path(path).read_bytes()
    rows = []
    for number, line in enumerate(raw.decode('utf-8').splitlines(), 1):
        if not line:
            continue
        fields = line.split('\t')
        if len(fields) != 2 or not all(fields):
            raise ValueError(f'{path}:{number}: expected two nonempty fields')
        rows.append(tuple(fields))
    if not rows:
        raise ValueError(f'{path}: empty split')
    return rows, hashlib.sha256(raw).hexdigest()


def evaluate(train, test):
    counts = defaultdict(Counter)
    for source, target in train:
        counts[source][target] += 1
    lookup = {s: min(c, key=lambda t: (-c[t], t)) for s,c in counts.items()}
    result = {}
    for name, predict in [('identity', lambda s:s), ('memorizer', lambda s:lookup.get(s,s))]:
        groups = defaultdict(Counter)
        for s,t in test:
            p = predict(s)
            for group in ('all', 'seen' if s in lookup else 'unseen', 'unchanged' if s==t else 'changed'):
                c=groups[group]
                c['total']+=1
                c['correct']+=p==t
                c['false_change']+=s==t and p!=s
        result[name]={g:dict(c) for g,c in sorted(groups.items())}
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('train'); parser.add_argument('test')
    args=parser.parse_args()
    train, a=load(args.train); test,b=load(args.test)
    if a==b:
        raise ValueError('identical train and test bytes')
    print(json.dumps({'train_sha256':a,'test_sha256':b,'shared_source_types':len({s for s,t in train}&{s for s,t in test}),'metrics':evaluate(train,test)},sort_keys=True,indent=2))

if __name__=='__main__':
    main()
