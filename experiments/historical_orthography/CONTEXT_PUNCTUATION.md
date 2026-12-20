# Punctuation follow-up

Executed an in-memory variant of context_diagnostic.py replacing whitespace splitting with re.findall(r"[^\\W_]+", context.casefold()). Original cohort counts remained 2/10, 4/10, 10/10. The isolated punctuation probe `stor risk.` changed from unknown to danger. This is a local diagnostic, not a committed production tokenizer change. Remaining adversarial cases were not rerun with this variant; no aggregate improvement claim.
