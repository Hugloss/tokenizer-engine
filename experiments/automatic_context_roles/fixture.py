"""Controlled annotated raw Swedish-like text. Role spans are evaluation-only."""
from dataclasses import dataclass
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import sys

def load_prior():
    path=Path(__file__).resolve().parents[1]/"role_context_metric"/"experiment.py"
    spec=spec_from_file_location("exp059_metric",path)
    mod=module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    return mod

prior=load_prior()
TOPICS=prior.TOPICS
FOCI=(
    "batteri","båge","bete","block","borst","brännare","brunn","cylinder",
    "drag","däck","ek","fas","filter","flik","fodral","form",
    "fräs","glas","gods","grind","handtag","hake",
    "hammare","hiss","hjulhus","hylsnyckel","kedja","klämma","knut","koppling","korg","krok","kula","lock",
)
@dataclass(frozen=True)
class Case:
    id:str
    family:str
    split:str
    phenomenon:str
    text:str
    focus:tuple[int,int]
    gold:tuple[tuple[int,int],tuple[int,int]]|None
    expected:str
    anchor:bool


def assemble(parts):
    # Literal tokens/punctuation separated by ASCII spaces; spans are exact
    # source codepoint offsets, not positions in normalized text.
    text="";labels={}
    for word,label in parts:
        if text and not text.endswith("\n") and word!="\n":
            text+=" "
        start=len(text);text+=word
        if label:
            if label in labels:
                raise ValueError("duplicate annotation")
            labels[label]=(start,len(text))
    gold=(labels["p"],labels["n"]) if "p" in labels and "n" in labels else None
    return text,labels["f"],gold

def plain(*words):
    return [(w,None) for w in words]

def render(f,p,n,style,j):
    ftag=(f.upper() if j%7==0 else f,"f")
    pos=(p,"p");neg=(n,"n")
    prefix=plain("Övrigt",":") if j%3==0 else []
    if style=="forward":
        bits=[ftag,*plain("gäller"),pos,*plain("inte"),neg]
    elif style=="reverse":
        bits=[ftag,*plain("avser","inte"),neg,*plain("utan"),pos]
    elif style=="but":
        bits=[ftag,*plain("för"),pos,*plain("men","ej"),neg]
    elif style=="rather":
        bits=[ftag,*plain("hör","till"),pos,*plain("snarare","än"),neg]
    elif style=="adjunct":
        bits=[ftag,*plain("gäller"),pos,*plain("inte"),neg,*plain("enligt","notisen")]
    elif style=="repeated":
        first=plain(f,"gäller",n,"inte",p)
        second=[ftag,*plain("gäller"),pos,*plain("inte"),neg]
        bits=(first+plain(";",)+second) if j%2 else (second+plain(f,"avser",n,"inte",p))
    elif style=="novel":
        bits=[ftag,*plain("syftar","på"),pos,*plain("och","inte"),neg]
    elif style=="novel_reverse":
        bits=[ftag,*plain("handlar","om","aldrig"),neg,*plain("utan"),pos]
    elif style=="novel_rather":
        bits=[ftag,*plain("beskriver"),pos,*plain("snarare","än"),neg]
    elif style=="novel_adjunct":
        bits=[ftag,*plain("betyder"),pos,*plain("men","inte"),neg,*plain("enligt","rapporten")]
    elif style=="novel_repeated":
        first=plain(f,"avser",n,"inte",p)
        second=[ftag,*plain("syftar","på"),pos,*plain("och","inte"),neg]
        bits=(first+plain("\n")+second) if j%2 else (second+plain(f.upper(),"gäller",n,"inte",p))
    elif style=="incomplete":
        bits=[ftag,*plain("gäller",p)]
    elif style=="incomplete_reverse":
        bits=[ftag,*plain("gäller","inte",n)]
    elif style=="alternative":
        bits=[ftag,*plain("gäller",p,"eller",n)]
    elif style=="uncertain":
        bits=[ftag,*plain("gäller","kanske",p,"inte",n)]
    elif style=="conflict":
        bits=[ftag,*plain("gäller",p,"inte",p)]
    elif style=="boundary":
        bits=[ftag,*plain("är","oklar",";",f,"gäller",n,"inte",p)]
    elif style=="boundary_repeated":
        bits=[ftag,*plain("är","oklar",f.upper(),"gäller",n,"inte",p)]
    else:
        raise ValueError("unknown template")
    return assemble(prefix+bits)

def make_rows():
    combinations=[(i,(i+d)%8) for d in (1,2) for i in range(8)]
    combinations += [(i,(i+3)%8) for i in range(6)]
    combinations += [(i,(i+4)%8) for i in range(8)]+[(i,(i+5)%8) for i in range(4)]
    train_styles=("forward","reverse","but","rather","adjunct","repeated")
    dev_styles=("forward","reverse","novel_rather","adjunct","repeated","novel")
    test_styles=("novel","novel_reverse","novel_rather","novel_adjunct","novel_repeated","repeated")
    rows=[]
    for i,(focus,(a,b)) in enumerate(zip(FOCI,combinations)):
        s="train" if i<16 else "dev" if i<22 else "test"
        p,n=TOPICS[a],TOPICS[b];j=i%4
        def add(k,pw,nw,style,expected,phen,anchor=False):
            text,span,gold=render(focus,pw,nw,style,i+k)
            rows.append(Case(f"{i:02d}:{k:02d}",focus,s,phen,text,span,gold,expected,anchor))
        add(0,p[j],n[j],"forward","same","anchor",True)
        styles=train_styles if s=="train" else dev_styles if s=="dev" else test_styles
        for k in range(4):
            pw,nw=(
                (p[j],n[j]) if k==0 else
                (p[(j+1)%4],n[(j+2)%4]) if k==1 else
                (p[(j+2)%4],n[(j+3)%4]) if k==2 else
                (p[4],n[4]) if s=="test" else (p[(j+3)%4],n[(j+1)%4])
            )
            # Each positive/negative uses the same style, so layout cannot
            # encode the compatibility label by construction.
            style=styles[(i+k)%len(styles)] if k!=2 else ("novel_repeated" if s=="test" else "repeated")
            phen="oov" if k==3 and s=="test" else "repeated" if k==2 else "same_cues" if k==0 else "paraphrase"
            add(1+2*k,pw,nw,style,"same",phen)
            add(2+2*k,nw,pw,style,"different",phen)
        add(9,p[j],n[j],"incomplete_reverse" if i%2 else "incomplete","abstain","incomplete")
        add(10,p[j],n[j],"uncertain" if i%2 else "alternative","abstain","ambiguous")
        add(11,p[j],n[j],"conflict","abstain","conflict")
        add(12,p[j],n[j],"boundary_repeated" if i%2 else "boundary","abstain","boundary")
    return tuple(rows)
