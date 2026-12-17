"""Small authored diagnostic of learned single-span edits, not semantic ML."""
from collections import Counter
from difflib import SequenceMatcher

TRAIN = [('sv','hwad','vad'),('sv','äfven','även'),('sv','qvinna','kvinna'),('sv','godt','gott'),('sv','lif','liv'),('nb','baat','båt')]
TEST = [('sv','hvilken','vilken'),('sv','öfver','över'),('sv','qvarn','kvarn'),('sv','rödt','rött'),('sv','bref','brev'),('nb','gaard','gård'),('nb','haar','hår')]
NEG = [('nb','aaron'),('nb','aalto'),('nb','aachen'),('sv','fara'),('sv','fisk'),('sv','fint'),('sv','baat'),('sv','hus')]

def fit(rows):
    rules = Counter()
    for lang, source, target in rows:
        edits = [(source[i:j],target[k:l]) for op,i,j,k,l in SequenceMatcher(None,source,target,autojunk=False).get_opcodes() if op != 'equal']
        if len(edits)==1 and edits[0][0]:
            rules[(lang,*edits[0])] += 1
    return rules

def predict(rules, lang, word, minimum=1):
    return {word[:i]+new+word[i+len(old):] for (language,old,new),count in rules.items() if language==lang and count>=minimum for i in range(len(word)) if word.startswith(old,i)}

def report(rows):
    rules=fit(rows)
    return {m:(sum(t in predict(rules,l,w,m) for l,w,t in TEST),sum(bool(predict(rules,l,w,m)) for l,w in NEG)) for m in (1,2)}

if __name__=='__main__':
    print(fit(TRAIN)); print(report(TRAIN))
    assert report(TRAIN)==report(list(reversed(TRAIN)))
    assert not ({(l,w) for l,w,t in TRAIN}&{(l,w) for l,w,t in TEST})
    assert predict(fit(TRAIN),'sv','baat')==set()
    assert report([])=={1:(0,0),2:(0,0)}
