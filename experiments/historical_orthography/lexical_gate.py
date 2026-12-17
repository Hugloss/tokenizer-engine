"""Lexical gating ablation for historical candidate retrieval."""
from external_edits import fit, candidates
from qualify import load, canonical_audit
from pathlib import Path
import argparse
import hashlib
import json

def evaluate(train,test,vocabulary):
    rules=fit(train)
    seen={s for s,t in train}
    result={}
    for mode in ('raw','lexical'):
        hits=total=changed=unchanged=false=0
        for s,t in test:
            if s in seen: continue
            c=candidates(rules,s)
            if mode=='lexical': c &= vocabulary
            hits+=s!=t and t in c
            total+=len(c)
            changed+=s!=t
            unchanged+=s==t
            false+=s==t and bool(c)
        result[mode]=dict(hits=hits,candidates=total,changed=changed,
                          unchanged=unchanged,unchanged_with_candidates=false)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('train','test','vocabulary'): p.add_argument(name)
    a=p.parse_args()
    train,h1=load(a.train);test,h2=load(a.test)
    if canonical_audit(train,test)['identical_row_multiset']:
        raise ValueError('canonically identical splits')
    raw=Path(a.vocabulary).read_bytes()
    vocab=frozenset(raw.decode('utf-8').splitlines())-{''}
    if not vocab: raise ValueError('empty vocabulary')
    print(json.dumps(dict(train_sha256=h1,test_sha256=h2,
        vocabulary_sha256=hashlib.sha256(raw).hexdigest(),
        metrics=evaluate(train,test,vocab)),sort_keys=True))
if __name__=='__main__': main()
