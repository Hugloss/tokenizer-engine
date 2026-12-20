# TAXONOMY010 — Weight-scale sensitivity
2026-12-18. Inspected commit 319aa7c955e681794498b012d151bac3140f46f0, compounds.py blob e8cd302c06a05907dfda2910c6a80a129a260f49, tests/test_compounds.py blob ca0257c420cfd61507491a4752bd82b4b8b3d449. Eight existing test methods inspected, not executed.

For a known whole word and a two-part exact analysis without linker/edit penalties, assign identical positive weight w to all three lexemes. Default scores: whole=log1p(w)+1.5; split=2*log1p(w)-2. Difference=log1p(w)-3.5; split outranks whole iff w>exp(3.5)-1 (~32.11545). At equality the shorter route wins. Unknown score defaults to zero. This is a score-formula diagnostic, not measured tokenizer accuracy. decide() may conservatively abstain on a recognized whole/compound clash; do not conflate analyze ranking with safe decision.

Computed arithmetic controls (w, whole, split): 0.1,1.595310,-1.809380; 1,2.193147,-0.613706; 5,3.291759,1.583519; 20,4.544522,4.089045; 100,6.115121,7.230241. Uniform rescaling alone can reverse ranking. Negative split scores are filtered by default unknown threshold. These are authored hypothetical score calculations, not actual corpus results.

## Proposed experiment controls
Freeze candidate vocabulary, compare uniform weights at several scales, frequency and lineage weights with matched scale/coverage, and validation-only penalty calibration. Report analyze top-1, candidate recall, decide safe output, abstention and byte reconstruction separately. Keep test families and upstream lineage disjoint. No default scoring change without independent held-out evidence. Two CPU cores for future runs. No new parser or acquisition code; data-index and data-acquisition retain ownership. Preserve negative results and distinguish weight calibration from linguistic improvement.

No runtime tests, source acquisition or model training performed. Existing source and tests unchanged.
