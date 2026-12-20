# Context diagnostic results

Executed a local copy of context_diagnostic.py, including its assertions, then repeated under PYTHONHASHSEED=1,2,3. Identical counts each time.

| Method | Correct / 10 | Answered | Wrong answers |
|---|---:|---:|---:|
| Surface | 2 | 0 | 0 |
| Language | 4 | 2 | 0 |
| Context | 10 | 8 | 0 |

Two conflicting-cue assertions passed. Additional executed post-review probes:

| Language / word | Context | Authored expected | Actual |
|---|---|---|---|
| sv fara | risk resa | unknown | unknown |
| nb gaard | herr gård | unknown | unknown |
| sv fara | stor risk. | danger | unknown |
| sv fara | ingen risk men resa | travel | unknown |
| sv rolig | han är lugn | calm | amusing |
| sv var | var ligger han hemma | where | unknown |

The rolig probe is an intended historical-sense stress test, not a claim that the fragment establishes the sense in modern Swedish. The context fragments and labels are authored, not independently reviewed sentences. The 2/6 post-review result exposes punctuation sensitivity, inability to resolve competing cues, and hard language gating that cannot represent historical sense shifts. Do not treat the original 10/10 as generalization. No ML training, authentic corpus or full package regression execution. Preserve failures for the next iteration.
