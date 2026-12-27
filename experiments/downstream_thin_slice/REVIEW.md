# G2 training-only check

To check whether the head mapping itself can be recovered, build it from
unambiguous training annotations and training labels only. Reject conflicts.
Keep the original whole-word control and held-out combinations, and report
both conditional accuracy and correct predictions per test surface. This
additional check measures a mechanism on authored data only.

The learned head mapping scored 10/10 against 0/10 for exact lookup.
The exact lookup abstained throughout. Its conditional accuracy is
undefined. This task favors segmentation by construction and does not
test unseen heads or real-world classification.
