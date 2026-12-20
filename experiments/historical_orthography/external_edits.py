"""Training-only single-edit candidate baseline for external TSV splits."""
from collections import Counter
from qualify import load, audit, canonical_audit
import argparse
import json

def fit(rows):
    rules=Counter()
    for s,t in rows:
        if s==t: continue
        p=0
        while p<min(len(s),len(t)) and s[p]==t[p]: p+=1
        q=0
        while q<min(len(s)-p,len(t)-p) and s[-1-q]==t[-1-q]: q+=1
        old,new=s[p:len(s)-q],t[p:len(t)-q]
        if old: rules[old,new,p==0,q==0]+=1
    return rules

def candidates(rules, word):
    out=set()
    for old,new,initial,final in rules:
        for i in range(len(word)):
            if word.startswith(old,i) and (i==0)==initial and (i+len(old)==len(word))==final:
                out.add(word[:i]+new+word[i+len(old):])
    return out

def evaluate(train,test):
    rules=fit(train)
    seen={s for s,t in train}
    out=Counter()
    for s,t in test:
        if s in seen: continue
        c=candidates(rules,s)
        out['unseen']+=1
        out['changed']+=s!=t
        out['hits']+=s!=t and t in c
        out['candidates']+=len(c)
        out['unchanged_with_candidates']+=s==t and bool(c)
    return dict(out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('train');p.add_argument('test')
    a=p.parse_args()
    train,h1=load(a.train);test,h2=load(a.test)
    if canonical_audit(train,test)['identical_row_multiset']:
        raise ValueError('canonically identical splits')
    print(json.dumps(dict(train_sha256=h1,test_sha256=h2,metrics=evaluate(train,test)),sort_keys=True))
if __name__=='__main__': main()
