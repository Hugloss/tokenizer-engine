# Shared primitive qualification

PR head tested against source blob 4a97ea9e5da0446c0efda908eee6163509d8a6b4 (lexical_primitives.py); local git hash-object matched. On two CPUs (taskset -c 0,1), seeds 0,17,123 each passed 14641 ordered pairs of sequences length 0..4 over bil, lager, fordon, using explicit token removal as independent multiset oracle. Each seed also passed NFC/casefold and punctuation-only controls. Total 43923 pair comparisons and 6 normalization controls.

Direct git ls-remote failed DNS resolution of github.com. Isolated reconstructed source only; no native checkout, no adapter tests, no model fits, no hosted CI. This does not qualify the entire PR.
