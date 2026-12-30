# Head-aware compound abstention — #191

Development research only; predeclared before private inference. Reuse
the exact #189 CompoundPiece designated development cohort (1,108 positive,
567 negative) and the C8 derivation development cohort (1,245). Reconstruct
the earlier selection and compare its full commitment; validation rows are
exclusion-only. No EMEA, Lexin, CompoundPiece validation, or earlier C7/C8
heldout inference, no source rows, no learned parameters, and no default
API or production changes.

The existing conservative policy vetoes explicit morphological analyses and
productive endings. An exact unchanged lexical right head may provide
evidence that a suffix is internal to that head rather than a whole-word
derivation. The proposed exception requires all competing endings to be
internal to a known head with at least three remaining codepoints, compatible
head POS, and no supported whole-form derivation or inflection. Test
conservative three-part and two-part recognition, the head-aware equivalents,
and a cautious-edits head-aware arm; no additional variants after inference.

Comparator must reproduce the earlier full development receipt. A candidate
is eligible only if it preserves or improves all three historical counts:
exact positives >=381, negative splits <=29, derivation splits <=33.
Choose largest exact count, then fewer negative splits, then fewer derivation
splits, then earlier declared arm. Report all candidates, including losses.
No production promotion even if a candidate improves; independent fresh
boundary and lexical-identity cohorts remain mandatory for that decision.

Run on two CPU cores with the existing verified publisher originals and
aggregate receipts in private external storage. The replay needs only the
originally approved exposure audit for CoDeRooMor and SweWiC; remove those
reacquired originals after replay. No hosted Actions.
