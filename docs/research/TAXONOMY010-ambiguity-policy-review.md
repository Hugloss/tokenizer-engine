# TAXONOMY010 — Ambiguity policy review
2026-12-18. Inspected exact PR head 319aa7c955e681794498b012d151bac3140f46f0, compounds.py blob e8cd302c06a05907dfda2910c6a80a129a260f49 and tests/test_compounds.py blob ca0257c420cfd61507491a4752bd82b4b8b3d449. Eight existing test methods cover linkers, elision, Unicode, alternatives, whole preference, exhaustive top-k, admission and optional e. Not executed.

## Analytical counterexample
Authored fixture: CompoundTokenizer({"telefon":50,"tele":1,"fon":1}, allow_s=False, allow_drop_e_s=False). For "telefon", the direct whole score is log(51)+1.5 = 5.431825632724326; the direct split score is 2*log(2)-2 = -0.6137056388801094. Default unknown_score=0 filters the split before decide() searches for competing compounds. Thus source inspection predicts abstained=False despite a structurally valid two-part route. Arithmetic independently evaluated; actual Python implementation not executed. This is a distinction between structural and score-qualified ambiguity, not evidence that telefon is linguistically a compound.

## Policy and test proposal
Keep existing ranking and default behavior unchanged pending explicit policy review. Compare structural ambiguity (any admissible complete multi-part path) versus score-qualified ambiguity (existing threshold). A structural reachability DP can reuse existing lattice edges without enumerating paths or duplicating segmentation. Test the fixture above, a strong competing split, no split, unknown word, linker and Unicode cases. Report abstention coverage, false abstention on simplex words, false splits and accuracy independently; structural ambiguity is not automatically better. Add regression in existing owning test suite only after policy decision, not a second framework. Verify actual runtime before claiming defect or improvement.

## Ownership
This is tokenizer algorithm policy, not source acquisition or data handling. No catalog, downloader, external dataset, classifier or shared runtime dependency. Preserve TAXONOMY009 projection controls. No production changes, Python tests, rights approval or benchmark in this cycle.
