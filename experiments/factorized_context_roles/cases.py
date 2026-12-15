"""Fresh crossed source-bound role examples, not natural-word-sense annotations."""
import sys
from pathlib import Path
from dataclasses import dataclass
from collections import Counter
import json

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"experiments/automatic_context_roles"))
import fixture as old_fixture
from extractor import words
from benchmark import byte_span

TOPICS=old_fixture.TOPICS
FOCI=("ankare","axel","balja","bult","damm","dorn","drake","fjäder","fläns","fälg","gångjärn","hjälm",
      "igel","kanyl","kassett","kil","klyka","kloss",
      "krage","länk","mantel","muff","munstycke","nock","nippel","plint","ränna","skarv","slang","svets")
SPLITS=("train","dev","test")
STYLES={
    "train":("gäller P inte N","avser inte N utan P","för P men ej N","hör till P snarare än N"),
    "dev":("syftar på P och inte N","handlar om inte N utan P","avser P men inte N","kopplas till P snarare än N"),
    "test":("anknyter till P och ej N","förknippas inte med N utan P","betecknar P dock inte N","relateras till P hellre än N"),
}
LAYOUTS=("single","target_first","target_second")
INVALID=("incomplete","alternative","uncertainty","identical","no_contrast","boundary","outside_negation","reverse_incomplete")

@dataclass(frozen=True)
class Case:
    id:str
    family:str
    split:str
    phenomenon:str
    text:str
    focus:tuple
    gold:tuple|None
    expected:str
    anchor:bool
    wording:str
    layout:str
    cue_status:str


def template(style,p,n,annotated=True):
    return [(p,"p" if annotated else None) if w=="P" else (n,"n" if annotated else None) if w=="N"
            else (w,None) for w in style.split()]


def render(f,p,n,style,layout,i):
    target=[(f.upper() if i%2==0 else f,"f")]+template(style,p,n)
    distract=[(f,None)]+template("gäller P inte N",n,p,False)
    prefix=old_fixture.plain("Övrigt",":") if i%3==0 else []
    if layout=="single":bits=target
    elif layout=="target_first":bits=target+distract
    elif layout=="target_second":bits=distract+old_fixture.plain(";")+target
    else:raise ValueError(layout)
    return old_fixture.assemble(prefix+bits)


def unsupported(f,p,n,kind,i):
    focus=(f,"f")
    seq={
        "incomplete":old_fixture.plain("gäller",p),
        "alternative":old_fixture.plain("gäller",p,"eller",n),
        "uncertainty":old_fixture.plain("kanske","gäller",p,"inte",n),
        "identical":old_fixture.plain("gäller",p,"inte",p),
        "no_contrast":old_fixture.plain("gäller",p,"och",n),
        "boundary":old_fixture.plain("är","oklar",";",f,"gäller",p,"inte",n),
        "outside_negation":old_fixture.plain("gäller",p,f.upper(),"gäller",n,"inte",p),
        "reverse_incomplete":old_fixture.plain("avser","inte",n),
    }[kind]
    prefix=old_fixture.plain("Övrigt",":") if i%3==0 else []
    return old_fixture.assemble(prefix+[focus]+seq)


def make_rows():
    rows=[]
    for i,f in enumerate(FOCI):
        s="train" if i<12 else "dev" if i<18 else "test"
        a=i%8;b=(a+1+(i//8)%4)%8;p,n=TOPICS[a],TOPICS[b]
        j=i%4
        text,focus,gold=render(f,p[j],n[j],"gäller P inte N","single",i)
        rows.append(Case(f"{i:02d}:anchor",f,s,"anchor",text,focus,gold,"same",True,"anchor","single","known"))
        for k,style in enumerate(STYLES[s]):
            oov=s=="test" and k==i%4
            pw,nw=(p[4],n[4]) if oov else (p[(j+k+1)%4],n[(j+k+2)%4])
            for layout in LAYOUTS:
                for same in (True,False):
                    x,y=(pw,nw) if same else (nw,pw)
                    # Same layout, casing, prefix and cue identities across orientation; only polarity swaps.
                    text,focus,gold=render(f,x,y,style,layout,i)
                    rows.append(Case(f"{i:02d}:{k}:{layout}:{int(same)}",f,s,"oov" if oov else "known",
                                     text,focus,gold,"same" if same else "different",False,str(k),layout,"oov" if oov else "known"))
        for k,kind in enumerate(INVALID):
            text,focus,gold=unsupported(f,p[j],n[j],kind,i)
            assert gold is None
            rows.append(Case(f"{i:02d}:invalid:{k}",f,s,kind,text,focus,None,"abstain",False,kind,"invalid","unsupported"))
    return tuple(rows)


def validate(rows):
    assert len(rows)==990 and len({c.id for c in rows})==990
    assert len(FOCI)==len(set(FOCI))==30
    assert not set(FOCI)&(set(old_fixture.FOCI)|set(old_fixture.prior.FOCI))
    older=json.loads((ROOT/"experiments/adaptive_pair_fusion/receipt_057_seed0.json").read_text())["metadata"]["test_rows"]
    newer=json.loads((ROOT/"experiments/siamese_lexical_embeddings/INPUTS_058.json").read_text())["evaluations"]["test"]["rows"]
    prior={w["surface"].casefold() for row in older+newer if row["cohort"]=="context" for w in row["left"]["focus"]}
    assert not set(FOCI)&prior
    assert not set(STYLES["test"])&(set(STYLES["train"])|set(STYLES["dev"]))
    for s,k in zip(SPLITS,(12,6,12)):
        group=[c for c in rows if c.split==s]
        assert len(group)==33*k
        assert len({c.family for c in group})==k
        for f in {c.family for c in group}:
            sub=[c for c in group if c.family==f]
            assert sum(c.anchor for c in sub)==1
            crossed=[c for c in sub if not c.anchor and c.gold is not None]
            assert Counter((c.wording,c.layout,c.expected) for c in crossed)==Counter(
                (str(t),l,v) for t in range(4) for l in LAYOUTS for v in ("same","different"))
            assert sum(c.cue_status=="oov" for c in crossed)==(6 if s=="test" else 0)
            for t in range(4):
                for v in ("same","different"):
                    matching=[c for c in crossed if c.wording==str(t) and c.expected==v]
                    assert len({tuple(c.text[slice(*r)] for r in c.gold) for c in matching})==1
                    assert len({tuple(w.norm for w in words(c.text,c.focus)) for c in matching})==1
    for c in rows:
        assert c.text[slice(*c.focus)].casefold()==c.family
        if c.gold:
            assert set(c.gold)<={w.span for w in words(c.text,c.focus)}
            assert c.expected!="abstain"
        for span in (c.focus,*(c.gold or ())):
            a,b=byte_span(c.text,span)
            assert c.text.encode()[a:b].decode()==c.text[slice(*span)]
