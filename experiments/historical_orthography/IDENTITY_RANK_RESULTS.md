# Identity ranking diagnostic

Executed local Python numeric reproduction of the scoring on authored bref and chef fixtures. Training lif→liv repeated three times, lif→lib once (synthetic noise). Vocabulary brev, chef; lexical bonus one.

| Support | Identity prior | bref selection | chef selection |
|---|---:|---|---|
| occurrences | 1 | brev | chev |
| occurrences | 2 | brev | abstain |
| occurrences | 3 | brev | chef |
| occurrences | 4 | abstain | chef |
| unique pairs | 1 | brev | chef |
| unique pairs | 2 | abstain | chef |
| unique pairs | 3 | bref | chef |
| unique pairs | 4 | bref | chef |

Deduplication changes the score scale and requires retuning. Unique pairs are not independent documents. Identity prior is manually selected; vocabulary is evaluation-aware. Abstention is distinct from selecting identity. No corpus accuracy claim or automatic rewriting. Exact committed module and full suite not executed.
