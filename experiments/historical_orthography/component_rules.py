"""Authored oracle-component diagnostic; no automatic segmentation."""
from position_rules import fit, predict
from learned_rules import TRAIN

POS = [('lifstid', ('lif','s','tid'), 'livstid'),
       ('lifskraft', ('lif','s','kraft'), 'livskraft'),
       ('hafsvatten', ('haf','s','vatten'), 'havsvatten'),
       ('brefpapper', ('bref','papper'), 'brevpapper'),
       ('qvarnsten', ('qvarn','sten'), 'kvarnsten')]
NEG = [('chefslön', ('chef','s','lön')), ('kaffekopp', ('kaffe','kopp')),
       ('stadshus', ('stad','s','hus')), ('fiskbåt', ('fisk','båt')),
       ('qvistberg', ('qvist','berg'))]


def component(rules, language, word, parts):
    if not parts or any(not p for p in parts) or ''.join(parts) != word:
        raise ValueError('invalid surface partition')
    return {''.join(parts[:i])+c+''.join(parts[i+1:])
            for i,p in enumerate(parts) for c in predict(rules,language,p)}


def report():
    rules = fit(TRAIN)
    result = {}
    for mode in ('whole','component'):
        fn = lambda w,p: predict(rules,'sv',w) if mode=='whole' else component(rules,'sv',w,p)
        pos = [(w,t,sorted(fn(w,p))) for w,p,t in POS]
        neg = [(w,sorted(fn(w,p))) for w,p in NEG]
        result[mode] = (sum(t in c for w,t,c in pos),
                        sum(len(c) for w,t,c in pos)+sum(len(c) for w,c in neg),
                        sum(bool(c) for w,c in neg))
        print(mode,pos,neg,result[mode])
    assert result == {'whole': (1,10,4), 'component': (5,9,3)}
    assert fit(TRAIN)==fit(TRAIN[::-1])
    assert component({},'sv','lifstid',('lif','s','tid'))==set()
    try:
        component(rules,'sv','lifstid',('lif','tid'))
    except ValueError:
        pass
    else:
        raise AssertionError('invalid partition accepted')
    assert component(rules,'nb','lifstid',('lif','s','tid'))==set()


if __name__ == '__main__':
    report()
