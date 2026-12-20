"""Identity competition and unique-pair support diagnostic."""
from external_edits import fit
from frequency_rank import scores, select

def interpret(train, word, vocabulary, identity=1, bonus=1, unique=False):
    rules=fit(sorted(set(train)) if unique else train)
    ranked=scores(rules,word,vocabulary,bonus)
    ranked[word]=identity+bonus*(word in vocabulary)
    return select(ranked), ranked

if __name__=="__main__":
    train=[("lif","liv")]*3+[("lif","lib")]
    assert interpret(train,"bref",{"brev","chef"},identity=2)[0]=="brev"
    assert interpret(train,"chef",{"brev","chef"},identity=2)[0] is None
    assert interpret(train,"chef",{"brev","chef"},identity=3)[0]=="chef"
    assert interpret(train,"bref",{"brev","chef"},identity=2,unique=True)[0] is None
