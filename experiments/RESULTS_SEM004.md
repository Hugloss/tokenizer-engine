# WORD010/SEM004 — Research inventory and evidence ledger

Status: experimental, authored development diagnostics; not production qualification.
PR #115; inventory baseline 1cc34bcffa3d15423cafb25d05bc4f6014966e68.
This ledger reconstructs conversation-reported results. It is not a native execution log. Exact committed Python execution and independent evaluation remain pending. Do not treat historical reproduction claims as independently verified.

## Results and provenance

| Candidate | Reported result | Evidence limitation |
|---|---|---|
| WORD010 lexical baseline | development 12/12; challenge 0/8 | JS reproduction |
| WORD010/SEM004-A longest suffix | 5/8 | historical synthetic diagnostic; exact fixture not preserved here |
| WORD010/SEM004-B shortest suffix | 5/8 | same limitation |
| WORD010/SEM004-D modifier validation | 7/8; positive recall 6/6; positive selection 5/6; negative rejection 2/2 | historical synthetic diagnostic; improvement was rejection, not selection |
| D2 recursive | 4/4 positive recall, 2/2 rejection; 3/4 unique expected head | authored controls; native execution pending |
| D3 bounded enumeration | repeated-a length 10: 4862 trees; length 11 exceeds default budget | historical reproduction; exact script rerun pending |
| D4 packed | length 11: 16796 trees / 56 edges; length 20: 1767263190 / 191; length 32: 14544636039226909 / 497 | JS exact-integer reproduction; not runtime speedup |
| C frequency | 4/4 policy controls; rare correct head fails | JS reproduction; synthetic frequencies |
| E learned | reported 8/8 for seeds 17,29,43; prior only 4/8; context only 8/8 | oracle-like feature; identical train/test feature-label patterns; not linguistic generalization; native rerun required |
| F1 context | 6/8, 2 abstentions | JS reproduction |
| F2 exclusive tokens | 5/8, 1 wrong, 2 abstentions | JS reproduction; negative result |
| F3 morphology fusion | 6/8, unchanged predictions | JS reproduction; no learned overlap for added features |
| F4 semantic expansion | 8/8 development; 1/4 competing | JS reproduction; associations chosen after inspecting failures |
| F3 competing | 3/4 | JS reproduction |
| F7-A window 1 | 5/8 development, 2/4 competing | JS reproduction |
| F7-B window 2 | 4/8 development, 2/4 competing | JS reproduction |
| F7-C window 3 | 6/8 development, 3/4 competing | JS reproduction |

F3 and F4 both yield 9/12 combined. F3 has zero wrong and three abstentions; F4 has two wrong and one abstention. F7-A/B/C yield 7/12, 6/12, 9/12 respectively. No demonstrated net improvement over F3. Do not promote F4 on development accuracy alone.

## Executable inventory

- sem004_recursive_diagnostic.py: reversible alternatives, linking-s, opaque lexical leaves, bounded enumeration.
- sem004_packed_diagnostic.py: exact forest counts and head sets without enumerating trees.
- sem004_frequency_diagnostic.py: distinct head ranking, ties/zero abstention, rare-head negative control.
- sem004_learned_diagnostic.py: three-seed synthetic training and ablations.
- sem004_context_diagnostic.py: text-derived token counts and exclusive-token ablation.
- sem004_fusion_diagnostic.py: morphology and context, null improvement.
- sem004_semantic_diagnostic.py: post-hoc concept associations, separate namespaces.
- sem004_competing_diagnostic.py: competing-domain failures.
- sem004_window_diagnostic.py: fixed local windows, absent/repeated target controls.

## Findings and limitations

Candidate recall, immediate head, terminal lexical head, contextual sense and downstream class accuracy are distinct metrics. Preserve alternatives (drivaxel+lager versus driv+axellager); opaque lexical leaves may produce multiple terminal heads. Modifier validation helps rejection but does not guarantee ranking. Packed counts are not latency measurements. Default enumeration budgets (128 characters, 10000 nodes) are provisional. Packed graph still needs resource controls.

Frequency cannot resolve rare senses. Morphological expansion without semantic training overlap need not help. Domain associations are not synonyms and may mislead: a warehouse containing paint is not a material layer; a mechanic drinking lager is not a bearing. Fixed windows lose relevant evidence. Multiple target occurrences need explicit spans. The two datasets reuse IDs a1,n1,h1,h2; namespace them before aggregation. Scorer lacks multi-answer and candidate-recall support. Authored examples are not independent; one layer sentence is unnatural Swedish. No private originals used.

## Reproduction and outstanding work

From experiments/, run each sem004_*_diagnostic.py with Python (without -O); run WORD010 scorer tests and full repository suite. Record exact commit, commands, outputs and failures. Prior chat reports are not proof of execution. Historical A/B/D fixtures and exact training weights are not recovered in this ledger; reconstruct only with explicit provenance or mark unavailable. Preserve negative results and avoid claiming independent accuracy.

Next: target-span and directional features, grammatical relationships, learned weighting with three seeds and genuinely source-separated examples, independent Swedish lexical evidence, multi-answer scoring, SNI/NACE and spare-parts downstream comparisons. No downstream gains measured. Do not merge solely on these diagnostics.

## Unified verification entry point

Run `python experiments/run_sem004_diagnostics.py > sem004_results.json` from the repository root. The runner records revision, dirty status, Python version, each script's output and exit status; it continues after individual failures and exits nonzero if any fail. Default timeout is 60 seconds per script. Store output outside the checkout if a clean-tree record is required. Inventory verified 9/9; native runner execution remains pending. WORD010 and full repository tests remain separate requirements.

## F8/F11 directional occurrence diagnostic

`sem004_directional_diagnostic.py` (c9c4029431a30e3d4c854a3941a5a77e56deadbb) adds left/right token features and original character spans for each exact target occurrence. JS reproduction: development 6/8 (two wrong: bearing->layer, warehouse->beer), competing 4/4; combined 10/12, versus F3 9/12 with zero wrong. No independent improvement established. Multi-occurrence span controls implemented, not semantic accuracy verified. Native execution pending. F9/F10/F12/F13/F14 remain outstanding.
