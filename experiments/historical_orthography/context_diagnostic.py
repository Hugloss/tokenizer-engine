"""Authored context diagnostic; cues are not learned."""
from collections import Counter

# language, surface, context, expected sense
CASES = (
    ('sv','fara','stor risk','danger'),
    ('sv','fara','resa till staden','travel'),
    ('nb','gaard','på en gård','farm'),
    ('nb','gaard','herr gaard','name'),
    ('sv','rolig','en lustig historia','amusing'),
    ('nb','rolig','en stille person','calm'),
    ('sv','var','var ligger staden','where'),
    ('sv','var','han var hemma','past_be'),
    ('nb','gaard','gaard nämndes','unknown'),
    ('sv','fara','ordet fara','unknown'),
)
CANDIDATES = {'fara': {'danger','travel'}, 'gaard': {'farm','name'},
              'rolig': {'amusing','calm'}, 'var': {'where','past_be'}}
LANGUAGE = {('sv','rolig'): {'amusing'}, ('nb','rolig'): {'calm'}}
CUES = {'risk':'danger','resa':'travel','gård':'farm','herr':'name',
        'ligger':'where','hemma':'past_be'}

def predict(language, word, context, mode):
    options = CANDIDATES.get(word, set())
    if mode != 'surface':
        options = options & LANGUAGE.get((language,word), options)
    if mode == 'context' and len(options) > 1:
        votes = {CUES[token] for token in context.casefold().split() if token in CUES}
        options = options & votes
    return next(iter(options)) if len(options) == 1 else 'unknown'

def report():
    result = {}
    for mode in ('surface','language','context'):
        counts = Counter()
        for lang, word, ctx, expected in CASES:
            predicted = predict(lang,word,ctx,mode)
            counts['correct'] += predicted == expected
            counts['answered'] += predicted != 'unknown'
            counts['wrong_answer'] += predicted != 'unknown' and predicted != expected
        result[mode] = dict(counts)
    return result

if __name__ == '__main__':
    print(report())
    assert predict('sv','fara','risk resa','context') == 'unknown'
    assert predict('nb','gaard','herr gård','context') == 'unknown'
    assert report()['context']['correct'] == len(CASES)
