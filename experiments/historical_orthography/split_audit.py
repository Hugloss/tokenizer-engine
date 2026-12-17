"""Audit split overlap without treating recurring historical words as leakage."""
from collections import Counter
from qualify import load
import argparse
import json

def audit(train, test):
    a,b=Counter(train),Counter(test)
    shared=a.keys() & b.keys()
    sources={s for s,t in train}
    return {
        'identical_row_multiset': a==b,
        'shared_pair_types':len(shared),
        'shared_pair_occurrences':sum((a&b).values()),
        'test_rows_with_seen_pair':sum(b[p] for p in shared),
        'test_rows_with_seen_source':sum(s in sources for s,t in test),
        'train_rows':len(train),'test_rows':len(test),
    }

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('train');parser.add_argument('test')
    args=parser.parse_args()
    train,a=load(args.train);test,b=load(args.test)
    result=audit(train,test)
    print(json.dumps(dict(result,train_sha256=a,test_sha256=b),sort_keys=True))
    return 1 if result['identical_row_multiset'] else 0

if __name__=='__main__':
    raise SystemExit(main())
