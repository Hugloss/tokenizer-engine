"""Rank historical candidates without discarding out-of-vocabulary forms."""
from external_edits import fit, candidates

def rank(rules, word, vocabulary, bonus=1):
    return sorted(candidates(rules,word),
                  key=lambda c: (-(bonus if c in vocabulary else 0),c))

def evaluate(train,test,vocabulary,bonus=1):
    rules=fit(train)
    seen={s for s,t in train}
    result=dict(changed=0,unchanged=0,top1=0,top2=0,all_hits=0,
                unchanged_with_candidates=0)
    for s,t in test:
        if s in seen: continue
        ranked=rank(rules,s,vocabulary,bonus)
        if s==t:
            result['unchanged']+=1
            result['unchanged_with_candidates']+=bool(ranked)
        else:
            result['changed']+=1
            result['top1']+=t in ranked[:1]
            result['top2']+=t in ranked[:2]
            result['all_hits']+=t in ranked
    return result

if __name__=='__main__':
    train=[('lif','liv'),('lif','lib')]
    test=[('bref','brev'),('chef','chef')]
    assert evaluate(train,test,{'brev'})['top1']==1
    assert evaluate(train,test,{'breb'})['top1']==0
    assert evaluate(train,test,{'breb'})['top2']==1
    assert evaluate(train,test,{'brev'})['unchanged_with_candidates']==1
