# Technical compounds (E7)

`src/tokenizer_engine/technical_compounds.py`: hyphenated technical
tokens (`CNC-fräsmaskin`, `SKF-lager`, `6205-2RS-lager`) analysed as
exact-span parts — abbreviation/identifier prefix preserved intact,
Swedish remainder exposed for compound analysis. Ordinary hyphenated
words are not flagged. Overlap found: E6 claims `6205-2RS-lager` as
one part number; a trailing lowercase Swedish word after a
digit-bearing prefix is treated as a compound part here. Boundary
accuracy on technical gold (B9/C2) remains the gate. Authored
fixtures: `tests/test_technical_compounds.py`.
