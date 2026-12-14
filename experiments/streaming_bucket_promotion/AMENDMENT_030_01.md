# EXP030 Amendment 01 — Fix authored medium fixture before benchmark

**Written before any EXP030 benchmark run.** The original protocol used
the informal phrase "a/aa/aaa/aaaa/ab/aba/b/ba lexical constituents",
but the frozen public CompoundTokenizer requires min_lexeme_length >= 2.
The actual second-grid medium lexicon therefore contains **only valid
2+ codepoint forms**: aa, aaa, aaaa, aaaaa, ab, aba, abaa, ba, baa, bab,
baba, bb, bba, aab and abb. Numeric weights are fixed in benchmark.py
and no single-letter dictionary lexemes or changed admission conditions
are introduced.

The medium word list, fixed before timing, consists of:
aaabaaabaa, aabaabaaabaaa, abaabaababa, baaabaaabaa, aaaaabaaaa,
ababaababa, ababababa, aabaabaabaab, abaabaabaaaa and baaabaabaaba,
each repeated five times. The independent shallow-k1 control uses the
first 60 frozen sparse source forms repeated five times.

This corrects a protocol typing contradiction before measurements; the
main question, full EXP026/027 five-arm fixture digest, source identity
constraints, per-state promotion threshold (8), exact-output contract,
original CPU/hash-seed timing controls and preregistered guard remain
unchanged. Preserve this amendment alongside the original protocol.
