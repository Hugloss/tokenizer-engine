# Contiguous span alignment

Executed a standalone local equivalent of span_rules.py with the same six training pairs, seven positive and eight negative inputs, twice (default and PYTHONHASHSEED=2). Four assertions passed each time. The committed module imports the existing fixture rather than duplicating it; that exact imported module and full package suite have not been executed.

Previous learned alignment: 5/7 hits, 16 candidates, 6/8 negative inputs. Contiguous span: 6/7 hits, 17 candidates, 6/8 negative inputs. Precision 6/17. The new d→t rule recovers rödt but produces candidates on all seven additional modern controls: dag→tag, död→döt/töd, hund→hunt, bad→bat, stad→stat, god→got, dator→tator. Across the expanded negative cohort: 13/15 false inputs; total candidates 25, precision 6/25. These are authored post-review controls, not independent corpus estimates.

Independent exhaustive single-replacement enumeration confirms that godt→gott admits both d→t and dt→tt, and äfven→även admits both f deletion and fv→v. Hwad→vad does not by itself identify hv→v. Retain the negative results; compare contextual edit selection on new frozen cohorts. No semantic or neural model claim.
