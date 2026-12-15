"""Fresh first-party lexical compatibility scenarios; no independent lexical gold."""
import importlib.util
from pathlib import Path
import sys
from dataclasses import replace


def load_prior(name):
    path=Path(__file__).resolve().parents[1]/"adaptive_pair_fusion"/f"{name}.py"
    spec=importlib.util.spec_from_file_location("exp057_"+name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module


prior=load_prior("fixture")
Pair,Mention,mention=prior.Pair,prior.Mention,prior.mention
SHARED,NOISE=prior.SHARED,prior.NOISE

SPELL_MORE=[
    ("hämta","haemta","hamta","hämtare","hämning"),
    ("kvinna","qvinna","qwinna","kvinnokläder","kvint"),
    ("rättelse","raettelse","rattelse","rättsfall","rätsida"),
    ("kväll","qväll","kvaell","kvällsmat","kvällning"),
    ("häst","haest","hast","häststall","hästa"),
    ("båtresa","baatresa","batresa","båttrailer","båthus"),
    ("tärnor","tährnor","taernor","tärning","tärnbo"),
    ("värmeboden","wermeboden","W3rmeboden","värmebordet","värmebostad"),
    ("fågel","fogel","faagel","fågelbo","fågelbur"),
    ("kvist","qvist","qwist","kvistning","kvistgran"),
    ("skärgården","skaergaarden","skargarden","skärgårdsbåt","skärgårdskrog"),
]
SOUND_MORE=[
    ("hjälm","jälm","hjelm","hjälmhållare","jämn"),
    ("ljud","jud","liud","ljudkort","ljudspår"),
    ("skjuts","sjuts","schuts","skjutsning","skjutbana"),
    ("gjorde","jorde","giorde","jord","gjord"),
    ("tjära","chära","kjära","kära","tjärdal"),
    ("sjuk","schuk","skjuk","sjukvård","sunk"),
    ("sjunga","schunga","skjunga","sjunker","sångbok"),
    ("stjälk","själk","schälk","stjälp","stjälkbit"),
    ("hjärta","järta","hjerta","hjärtblad","järnbit"),
    ("kök","tjök","chök","köksskåp","köksbord"),
    ("skära","sjära","schära","skärbräda","skärsår"),
]
COMPOUND_MORE=[
    ("bränslepump","bränsle pump","bränsle-pump","bränslerör","bränslemätare"),
    ("vindrutetorkare","vindrute torkare","vindrute-torkare","vindrutespolare","torkarblad"),
    ("kopplingspedal","kopplings pedal","kopplings-pedal","kopplingswire","gaspedal"),
    ("gasfjäder","gas fjäder","gas-fjäder","gasflaska","bladfjäder"),
    ("stänkskydd","stänk skydd","stänk-skydd","stänklapp","innerskärm"),
    ("flänspackning","fläns packning","fläns-packning","flänsmutter","gummipackning"),
    ("spridarventil","spridar ventil","spridar-ventil","spridarmunstycke","stoppventil"),
    ("navkapsel","nav kapsel","nav-kapsel","navmutter","kapselhållare"),
    ("kylvätsketank","kylvätske tank","kylvätske-tank","kylvätskeslang","expansionstank"),
    ("säkringsbox","säkrings box","säkrings-box","säkringshållare","reläbox"),
    ("strålkastarhus","strålkastar hus","strålkastar-hus","strålkastarglas","backspegelhus"),
]
SEMANTIC_MORE=[
    ("verkstad","verkstadsanläggning","reparationslokal","kundmottagning","lagerlokal"),
    ("hjullastare","wheelloader","lastmaskin","grävmaskin","lastbil"),
    ("reservdel","sparepart","ersättningsdel","förbrukningsvara","verktygssats"),
    ("förgasare","carburetor","förgasningsaggregat","insprutare","gasspjäll"),
    ("generator","alternator","växelströmsgenerator","startmotor","laddningsregulator"),
    ("handbroms","parkeringsbroms","parkingbrake","fotbroms","bromsvajer"),
    ("stötdämpare","shockabsorber","dämpardon","spiralfjäder","stödlager"),
    ("styrled","tierodend","styrstagsled","styrstång","styrväxel"),
    ("hastighetsmätare","speedometer","fartmätare","varvräknare","vägmätare"),
    ("skruvmejsel","screwdriver","mejsel","skruvdragare","skiftnyckel"),
    ("ventilation","luftväxling","luftomsättning","uppvärmning","luftkonditionering"),
]
# Independent explicit resource, incomplete and co-designed. Prior only TRAIN
# lexical links, no prior held-out relation labels in the new fitting resource.
SYNONYMS=prior.SYNONYMS[:5]+(
    ("verkstad","reparationslokal"),("hjullastare","wheelloader"),
    ("reservdel","sparepart"),("förgasare","carburetor"),("generator","alternator"),
    ("handbroms","parkeringsbroms"),("stötdämpare","shockabsorber"),
    ("styrled","tierodend"),("hastighetsmätare","speedometer"),
    ("ventilation","luftväxling"),
)
RELATED=prior.RELATED[:5]+(
    ("verkstad","kundmottagning"),("hjullastare","grävmaskin"),
    ("reservdel","verktygssats"),("förgasare","insprutare"),
    ("generator","startmotor"),("handbroms","fotbroms"),
    ("stötdämpare","spiralfjäder"),("styrled","styrstång"),
    ("hastighetsmätare","varvräknare"),("skruvmejsel","skruvdragare"),
    ("ventilation","luftkonditionering"),
)
ID_MORE=[
    ("J-330","J-331","j-330"),("K-218","K-219","k-218"),("L-992","L-993","l-992"),
    ("M-701","M-702","m-701"),("N-008","N-009","n-008"),("Q-558","Q-559","q-558"),
    ("R-6004-ZZ","R-6004-Z","r-6004-zz"),("T-0017","T-0018","t-0017"),
    ("U-70L","U-70R","u-70L"),("V-511","V-512","v-511"),("X2-73","X2-74","x2-73"),
]
# Across families, these authored reusable cue clusters appear in different
# directions. They are fixture generation metadata, never model inputs.
TOPICS={
    "digital":("skärmen","datorn","systemet","nätet"),
    "construction":("betong","väggen","golvet","huset"),
    "finance":("pengar","konto","betalning","kassan"),
    "travel":("bilen","stationen","fordonet","vägen"),
    "geography":("floden","stranden","vattnet","marken"),
    "garment":("jackan","tyget","plagget","kappan"),
    "music":("gitarren","konserten","musiken","sången"),
    "animal":("djuret","buren","svansen","pälsen"),
    "empty":("tomheten","ingenting","utrymmet","utaninnehåll"),
    "mechanical":("verktyget","metallen","axeln","motorn"),
}
CONTEXT=[
    ("bank","finance","geography"),
    ("mus","digital","animal"),
    ("rock","garment","music"),
    ("plan","travel","construction"),
    ("tomt","geography","empty"),
    ("port","digital","construction"),
    ("fönster","construction","digital"),
    ("kort","finance","digital"),
    ("tunnel","digital","construction"),
    ("skala","music","mechanical"),
    ("not","music","geography"),
    ("terminal","digital","travel"),
    ("platta","digital","construction"),
    ("ruta","construction","digital"),
    ("kanal","digital","geography"),
    ("växel","finance","mechanical"),
]


def split(i):
    return "train" if i<8 else "dev" if i<11 else "test"


def make_rows():
    rows=[]
    def add(cohort,i,anchor,alternatives):
        family=f"fresh:{cohort}:{i:02d}"
        for j,r in enumerate(alternatives):
            rows.append(Pair(f"{family}:{j}",family,cohort,split(i),anchor,r,int(j<2)))
    for cohort,groups in (
        ("spelling",prior.SPELLING[:5]+SPELL_MORE),
        ("sound",prior.SOUND[:5]+SOUND_MORE),
        ("compound",prior.COMPOUND[:5]+COMPOUND_MORE),
        ("semantic",prior.SEMANTIC[:5]+SEMANTIC_MORE)):
        for i,(anchor,*alternatives) in enumerate(groups):
            add(cohort,i,mention(anchor,SHARED),
                tuple(mention(t,SHARED if j%2==0 else NOISE) for j,t in enumerate(alternatives)))
    for i,(focus,pos,neg) in enumerate(CONTEXT):
        # Variation across families; different cues from the same topic are
        # intentionally compatible, whereas reversing the anchor is not.
        p=TOPICS[pos];n=TOPICS[neg]
        start=i%4
        p=p[start:]+p[:start];n=n[start:]+n[:start]
        anchor=(("vid",p[0],"inte",n[0]),(p[1],))
        a=(("vid",p[2],"inte",n[2]),(p[3],))
        b=(("kring",p[3],"utan",n[3]),(p[2],))
        c=(("vid",n[0],"inte",p[0]),(n[1],))
        d=(("kring",n[3],"utan",p[3]),(n[2],))
        add("context",i,mention(focus,anchor),tuple(mention(focus,cx) for cx in (a,b,c,d)))
    for i,(code,other,case) in enumerate(prior.IDENTIFIERS[:5]+ID_MORE):
        add("identifier",i,mention(code,SHARED,True),
            (mention(code,SHARED,True),mention(code,NOISE,True),mention(other,SHARED,True),
             mention(case,NOISE,True) if i%2==0 else mention(code,NOISE,False)))
    return tuple(rows)


def legacy_rows():
    return tuple(r for r in prior.make_rows() if r.split=="test")
