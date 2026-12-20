from collections import Counter
from learned_rules import TRAIN, TEST, NEG

def fit(rows):
    rules=Counter()
    for lang,a,b in rows:
        if a==b: continue
        p=0
        while p<min(len(a),len(b)) and a[p]==b[p]: p+=1
        s=0
        while s<min(len(a)-p,len(b)-p) and a[len(a)-1-s]==b[len(b)-1-s]: s+=1
        old,new=a[p:len(a)-s],b[p:len(b)-s]
        if old: rules[lang,old,new]+=1
    return rules

def predict(rules,lang,word):
    return {word[:i]+b+word[i+len(a):] for l,a,b in rules if l==lang for i in range(len(word)) if word.startswith(a,i)}

def report(rows):
    rules=fit(rows)
    pos=[(w,t,sorted(predict(rules,l,w))) for l,w,t in TEST]
    neg=[(w,sorted(predict(rules,l,w))) for l,w in NEG]
    return dict(hits=sum(t in c for w,t,c in pos),total=sum(len(c) for w,t,c in pos)+sum(len(c) for w,c in neg),false=sum(bool(c) for w,c in neg),positive=pos,negative=neg)

if __name__=='__main__':
    print(sorted(fit(TRAIN).items())); print(report(TRAIN))
    assert report(TRAIN)==report(TRAIN[::-1])
    assert report([])['total']==0
    assert not predict(fit(TRAIN),'sv','baat')
    assert fit([('sv','same','same')])=={}
