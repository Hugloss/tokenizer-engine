"""Pairwise lexical evidence; no task label, family, cohort or row ID consumed."""
from collections import Counter, defaultdict
from pathlib import Path
import sys
import unicodedata
import numpy as np
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.swedish_ascii_variants import swedish_ascii_variant_keys

# Reuse the pinned train-only BPE implementation without importing fixture.
# Namespaced file loader avoids shadowing this experiment's features module.
import importlib.util
def _load_prior(name):
    path = Path(__file__).resolve().parents[1]/"six_view_neural_fusion"/f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"exp056_{name}",path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

CharacterBPE = _load_prior("features").CharacterBPE
VIEWS = ("bpe","compound","spelling","sound","semantic","context")
FEATURE_NAMES = (
    ("subword_jaccard","subword_containment","edit_similarity","typed_exact","both_literal","mixed_type"),
    ("root_jaccard","root_containment","both_recognized","one_recognized","joined_exact","boundary_difference"),
    ("spelling_match","ascii_digraph_match","ascii_mark_loss_match","both_spelling","one_spelling"),
    ("loose_sound_match","initial_sound_match","both_sound","one_sound"),
    ("direct_synonym","direct_related","neighbor_jaccard","both_linked","one_linked"),
    ("left_jaccard","right_jaccard","same_relative_position","whole_jaccard","cross_side_jaccard","both_context","one_context"),
)


def normalized(t):
    return t.surface if t.kind=="literal" else unicodedata.normalize("NFC",t.surface.casefold())


def typed(m):
    return tuple((t.kind,normalized(t)) for t in m.focus)


def validate(m):
    if not m.focus or any(t.kind not in ("word","literal") or not t.surface or
                         any(c.isspace() for c in t.surface) for t in m.focus):
        raise ValueError("invalid mention")
    if any(t.kind=="literal" for t in m.focus) and len(m.focus)!=1:
        raise ValueError("literal focus must be one token")
    if any(not isinstance(w,str) or not w or any(c.isspace() for c in w)
           for w in (*m.left,*m.right)):
        raise ValueError("invalid context")


def literal(m):
    return m.focus[0].kind=="literal"


def conflict(a,b):
    return (literal(a) or literal(b)) and typed(a)!=typed(b)


def pair_set(a,b):
    return len(a&b)/len(a|b) if a or b else 0.


def contain(a,b):
    return len(a&b)/min(len(a),len(b)) if a and b else 0.


def coverage(a,b):
    return float(bool(a) and bool(b)),float(bool(a)!=bool(b))


def edit(a,b):
    # Levenshtein, exact Unicode scalar comparison on normalized natural focus.
    previous=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        current=[i]
        for j,d in enumerate(b,1):
            current.append(min(current[-1]+1,previous[j]+1,previous[j-1]+(c!=d)))
        previous=current
    return 1-previous[-1]/max(len(a),len(b),1)


def join_words(words):
    # Remove explicit internal hyphens only when all pieces are alphabetic.
    parts=[p for w in words for p in w.split("-")]
    return "".join(parts) if parts and all(p.isalpha() for p in parts) else None


class PairFeatures:
    def __init__(self, train_mentions, synonyms, related):
        words=[]
        for m in train_mentions:
            validate(m)
            words.extend(normalized(t) for t in m.focus if t.kind=="word")
        self.bpe=CharacterBPE(words)
        counts=Counter(w for w in words if 2<=len(w)<=128 and w.isalpha())
        self.root_frequencies=dict(counts)
        self.compounds=CompoundTokenizer(counts)
        self.synonyms={frozenset(p) for p in synonyms}
        self.related={frozenset(p) for p in related}
        self.neighbors=defaultdict(set)
        for link in self.synonyms | self.related:
            for a in link:
                self.neighbors[a].update(link-{a})

    def encode(self,m):
        validate(m)
        w=tuple(normalized(t) for t in m.focus)
        if literal(m):
            return w,set(),set(),{},set(),None
        sub={piece for word in w for piece in self.bpe.encode(word)}
        roots=set()
        keys=defaultdict(set)
        for word in w:
            if word.isalpha() and 2<=len(word)<=128:
                h=self.compounds.analyze(word,top_k=1)
                if h and h[0].status=="recognized":
                    roots.update(p.lexeme for p in h[0].pieces if p.lexeme is not None)
            for k in swedish_ascii_variant_keys(word):
                keys[k.channel].add(k.signature)
        # Compare phrase-level lexical graph surface endpoints (direct only).
        surface=" ".join(w)
        neighbors=self.neighbors.get(surface,set())
        return w,sub,roots,keys,neighbors,join_words(w)

    def compare(self,a,b):
        wa,sa,ra,ka,na,ja=self.encode(a)
        wb,sb,rb,kb,nb,jb=self.encode(b)
        lit=literal(a) or literal(b)
        both_lit=literal(a) and literal(b)
        exact=typed(a)==typed(b)
        if lit:
            stat=(0.,0.,0.,float(exact),float(both_lit),float(not both_lit))
            comp=(0.,)*6; spell=(0.,)*5; sound=(0.,)*4; semantic=(0.,)*5
        else:
            stat=(pair_set(sa,sb),contain(sa,sb),edit(" ".join(wa)," ".join(wb)),float(exact),0.,0.)
            comp=(pair_set(ra,rb),contain(ra,rb),*coverage(ra,rb),
                  float(ja is not None and ja==jb),float(wa!=wb and ja is not None and ja==jb))
            def matches(names):
                return tuple(float(bool(ka.get(n,set())&kb.get(n,set()))) for n in names)
            def available(names,k):
                return set().union(*(k.get(n,set()) for n in names))
            sp=("spelling","ascii_digraph","ascii_mark_loss")
            so=("loose_sound","initial_sound")
            spell=(*matches(sp),*coverage(available(sp,ka),available(sp,kb)))
            sound=(*matches(so),*coverage(available(so,ka),available(so,kb)))
            link=frozenset((" ".join(wa)," ".join(wb)))
            semantic=(float(link in self.synonyms),float(link in self.related),
                      pair_set(na,nb),*coverage(na,nb))
        def context(m):
            left=tuple(unicodedata.normalize("NFC",w.casefold()) for w in reversed(m.left[-3:]))
            right=tuple(unicodedata.normalize("NFC",w.casefold()) for w in m.right[:3])
            positions={(side,i,w) for side,ws in (("l",left),("r",right)) for i,w in enumerate(ws)}
            return set(left),set(right),positions
        al,ar,ap=context(a); bl,br,bp=context(b)
        ctx=(pair_set(al,bl),pair_set(ar,br),pair_set(ap,bp),
             pair_set(al|ar,bl|br),max(pair_set(al,br),pair_set(ar,bl)),
             *coverage(ap,bp))
        result=(stat,comp,spell,sound,semantic,ctx)
        if any(len(v)!=len(names) or not all(0<=x<=1 for x in v)
               for v,names in zip(result,FEATURE_NAMES)):
            raise ValueError("invalid feature values")
        return result

    def transform(self,pairs):
        rows=[self.compare(a,b) for a,b in pairs]
        return tuple(np.asarray([r[i] for r in rows],dtype=float)
                     for i in range(len(VIEWS)))
