"""Audit split overlap without treating recurring historical words as leakage."""
from qualify import load, audit, canonical_audit
import argparse
import json

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('train');parser.add_argument('test')
    args=parser.parse_args()
    train,a=load(args.train);test,b=load(args.test)
    result=audit(train,test)
    canonical = canonical_audit(train, test)
    print(json.dumps(dict(result,train_sha256=a,test_sha256=b,canonical_overlap=canonical),sort_keys=True))
    return 1 if result['identical_row_multiset'] or canonical['identical_row_multiset'] else 0

if __name__=='__main__':
    raise SystemExit(main())
