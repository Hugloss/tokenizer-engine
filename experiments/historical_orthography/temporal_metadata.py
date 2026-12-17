"""Authored metadata ablation; not a learned contextual model."""
ROWS = (
    ("historical",1850,"common",True),
    ("modern quote",2000,"common",True),
    ("old name",1850,"name",False),
    ("modern name",2000,"name",False),
    ("unknown date",None,"common",True),
    ("ambiguous old",1850,"unknown",False),
    ("ambiguous modern",2000,"unknown",False),
    ("wrong entity cue",1850,"name",True),
)
def select(year, cue, mode):
    old = year is not None and year < 1900
    context = {"common":2,"name":-3,"unknown":0}[cue]
    score = {"always":2,"date":2*old,"context":context,
             "combined":context+old}[mode]
    return score >= 2

def report(mode, rows=ROWS):
    pairs = [(select(y,c,mode),t) for _,y,c,t in rows]
    return (sum(p and t for p,t in pairs),
            sum(p and not t for p,t in pairs),
            sum(not p and t for p,t in pairs))

if __name__ == "__main__":
    expected = {"always":(4,4,0),"date":(2,2,2),
                "context":(3,0,1),"combined":(3,0,1)}
    for mode, counts in expected.items():
        assert report(mode)==counts
        assert report(mode,ROWS[::-1])==counts
        print(mode,counts)
    # The chosen date bonus cannot change any decision for the allowed cues.
    for year in (None,1850,1900,2000):
        for cue in ("common","name","unknown"):
            assert select(year,cue,"context")==select(year,cue,"combined")
