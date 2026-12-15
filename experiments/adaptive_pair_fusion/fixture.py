"""First-party fictional compatibility scenarios, not real entity or taxonomy gold."""
from dataclasses import dataclass
from tokenizer_engine.variant_retrieval import LexicalToken


@dataclass(frozen=True)
class Mention:
    focus: tuple[LexicalToken, ...]
    left: tuple[str, ...] = ()
    right: tuple[str, ...] = ()


@dataclass(frozen=True)
class Pair:
    id: str
    family: str
    cohort: str
    split: str
    left: Mention
    right: Mention
    same: int


def mention(text, context=((), ()), literal=False):
    return Mention((LexicalToken(text,"literal"),) if literal else
                   tuple(LexicalToken(w,"word") for w in text.split()), *context)


# Anchor, two author-assumed equivalent forms, two different terms. These
# examples do not assert that any actual organizations have the same identity.
SPELLING = [
    ("kvarn","qvarn","qwarn","kvarter","krona"),
    ("vit","hvit","hwit","vin","vikt"),
    ("afton","affton","aftohn","aftal","avtoning"),
    ("rörelse","rorelse","roerelse","rörelseidkare","röding"),
    ("vägar","wägar","vaegar","våg","vägg"),
    ("trädgård","traedgaard","tradgard","trädstam","trädgårdsbod"),
    ("järn","jaern","jarn","järnmalm","järv"),
    ("Örnar","Öhrnar","Oernar","öron","öringar"),
    ("Växthuset","Vexthuset","W3xthuset","växthustaket","växthotell"),
    ("åkeri","aakeri","akeri","åkersork","åkermark"),
    ("sjöfart","sjoefart","sjofart","sjöfarare","sjöfågel"),
]
SOUND = [
    ("hjul","hjuul","hjuhl","jul","hjulspår"),
    ("gärna","järna","gaerna","gärning","gärde"),
    ("ljus","jus","liuss","lus","ljusstake"),
    ("kemi","tjemi","shemi","kam","kemikalie"),
    ("skjorta","sjorta","schorta","skor","skjortkrage"),
    ("hjort","jort","hiort","jord","hjorthorn"),
    ("tjugo","chugo","kjugo","tjock","tjugonde"),
    ("stjärna","sjärna","scherna","stjärnbild","stjärnfall"),
    ("skäl","schäl","skähl","själ","stjäl"),
    ("kärlek","tjärlek","chaerlek","kärl","kärlekssång"),
    ("gjuta","juta","giuta","gjutform","jute"),
]
# For positive pairs the joined focus is an authored phrase interpretation;
# the second variant has an internal hyphen. Negative near compounds share
# components but describe another item.
COMPOUND = [
    ("oljefilter","olje filter","olje-filter","oljetråg","luftfilter"),
    ("bromsskiva","broms skiva","broms-skiva","bromsbelägg","slipskiva"),
    ("motorfäste","motor fäste","motor-fäste","motorhuv","väggfäste"),
    ("stålrör","stål rör","stål-rör","ståltråd","plaströr"),
    ("slangklämma","slang klämma","slang-klämma","slangnippel","pappersklämma"),
    ("fläktrem","fläkt rem","fläkt-rem","fläkthus","kilrem"),
    ("tändstift","tänd stift","tänd-stift","tändspole","kopparstift"),
    ("värmeväxlare","värme växlare","värme-växlare","värmefläkt","värmekabel"),
    ("tryckgivare","tryck givare","tryck-givare","tryckmätare","tryckventil"),
    ("lagerbock","lager bock","lager-bock","lagerhus","sågbock"),
    ("kabelgenomföring","kabel genomföring","kabel-genomföring","kabelsko","rörgenomföring"),
]
SEMANTIC = [
    ("bil","automobil","personbil","buss","garage"),
    ("läkare","doktor","medikus","patient","sjuksköterska"),
    ("fest","kalas","tillställning","konferens","middag"),
    ("resa","färd","tur","biljett","resväska"),
    ("renovering","upprustning","förnyelse","rivning","bygglov"),
    ("cykel","velociped","hoj","moped","cykelställ"),
    ("dator","datamaskin","computer","skärm","tangentbord"),
    ("kullager","ballbearing","ball-bearing","axel","glidlager"),
    ("kondensator","capacitor","kapacitansdon","motstånd","transformator"),
    ("elaggregat","kraftenhet","kraftaggregat","elkabel","säkring"),
    ("lön","avlöning","arbetsersättning","skatt","pension"),
]
# Separate co-designed lexical prior, not generated from gold rows. Intentionally
# incomplete: second positive usually absent; related neighbors may be negative.
SYNONYMS = (
    ("bil","automobil"),("läkare","doktor"),("fest","kalas"),
    ("resa","färd"),("renovering","upprustning"),("cykel","velociped"),
    ("dator","datamaskin"),("kullager","ballbearing"),
    ("kondensator","capacitor"),("lön","avlöning"),
)
RELATED = (
    ("bil","buss"),("läkare","patient"),("fest","middag"),
    ("resa","biljett"),("renovering","rivning"),("cykel","moped"),
    ("dator","skärm"),("kullager","axel"),("kondensator","motstånd"),
    ("elaggregat","elkabel"),("lön","skatt"),
)
# Same ambiguous focus, reference context and alternative contexts. Context
# positions are explicit. Some compatible contexts paraphrase with zero exact
# overlap; some incompatible contexts deliberately share words/order fragments.
CONTEXT = [
    ("bank", (("pengar",),("konto",)), (("pengar",),("lån",)), (("ekonomi",),("saldo",)), (("flod",),("strand",)), (("konto",),("flod",))),
    ("mus", (("klicka",),("skärmen",)), (("klicka",),("datorn",)), (("pekare",),("usb",)), (("bur",),("ost",)), (("skärmen",),("djur",))),
    ("rock", (("jacka",),("vinter",)), (("jacka",),("värme",)), (("kläder",),("plagg",)), (("musik",),("gitarr",)), (("vinter",),("konsert",))),
    ("plan", (("ritning",),("byggnad",)), (("ritning",),("våning",)), (("projektera",),("layout",)), (("flyga",),("pilot",)), (("byggnad",),("flygplats",))),
    ("tomt", (("mark",),("bygglov",)), (("mark",),("hus",)), (("fastighet",),("gräns",)), (("glas",),("ingenting",)), (("hus",),("utan",))),
    ("laddade", (("filen",),("servern",)), (("filen",),("nätet",)), (("dokument",),("uppladdning",)), (("batteriet",),("ström",)), (("servern",),("batteri",))),
    ("fil", ((),("vid","datorn","inte","verktyget")), ((),("vid","datorn","dokument")), (("mappen",),("digital",)), ((),("vid","verktyget","inte","datorn")), (("metall",),("slipa",))),
    ("bilade", (("familjen",),("till","europa")), (("familjen",),("till","semestern")), (("resenärerna",),("längs","motorvägen")), (("betong",),("upp","golvet")), (("golvet",),("upp","europa"))),
    ("lager", ((),("vid","butiken","inte","axeln")), ((),("vid","butiken","varor")), (("inventering",),("reserv",)), ((),("vid","axeln","inte","butiken")), (("rotation",),("hjul",))),
    ("spik", (("hammare",),("bräda",)), (("hammare",),("trä",)), (("snickare",),("fäste",)), (("tipset",),("häst",)), (("bräda",),("spel",))),
    ("kran", (("vatten",),("köket",)), (("vatten",),("handfat",)), (("blandare",),("diskbänk",)), (("lyfta",),("byggplats",)), (("köket",),("lyft",))),
]
IDENTIFIERS = [
    ("AX-100","AX-101","ax-100"),("BR-20","BR-21","br-20"),
    ("CX7-22","CX7-23","cx7-22"),("D-900","D-901","d-900"),
    ("E88-A","E88-B","e88-A"),("F01-X","F01-Y","f01-X"),
    ("G-15L","G-15R","g-15L"),("SKF-6205-2RS","SKF-6205-2RZ","skf-6205-2rs"),
    ("AB-006","AB-007","ab-006"),("P-1000","P-1001","p-1000"),
    ("W3X-400","W3X-401","w3x-400"),
]
SHARED = (("vid",),("kontroll",))
NOISE = (("ny",),("artikel",))


def split(i):
    return "train" if i < 5 else "dev" if i < 7 else "test"


def make_rows():
    rows = []
    def add(cohort,i,anchor,alternatives):
        family=f"{cohort}:{i:02d}"
        for j,right in enumerate(alternatives):
            rows.append(Pair(f"{family}:{j}",family,cohort,split(i),anchor,right,int(j<2)))
    for cohort,groups in (("spelling",SPELLING),("sound",SOUND),("compound",COMPOUND),("semantic",SEMANTIC)):
        for i,(anchor,*alternatives) in enumerate(groups):
            add(cohort,i,mention(anchor,SHARED),
                tuple(mention(t,SHARED if j%2==0 else NOISE) for j,t in enumerate(alternatives)))
    for i,(focus,anchor,*alternatives) in enumerate(CONTEXT):
        add("context",i,mention(focus,anchor),tuple(mention(focus,c) for c in alternatives))
    for i,(code,other,case) in enumerate(IDENTIFIERS):
        add("identifier",i,mention(code,SHARED,True),
            (mention(code,SHARED,True),mention(code,NOISE,True),
             mention(other,SHARED,True),
             mention(case,NOISE,True) if i%2==0 else mention(code,NOISE,False)))
    return tuple(rows)
