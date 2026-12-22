# EXP064 — Results (synthetic shapes, 420 replicates)

Completed 2026-12-22: original sweep (500/2,000/8,000 stems x 60 seeds)
plus extension (seeds 61-160 at 2,000/8,000; 20,000 stems x 40 seeds).
Checkpointed receipt `receipt_064.jsonl` (420 lines, regenerable per seed;
summary in `receipt_064_summary.json`). Two VM restarts interrupted the run;
checkpoint resume lost and duplicated nothing.

**Circularity restated:** the generator uses the same transition families
the lattice implements. Levels claim nothing about Swedish. Shapes only.

## Reading

- **Composition stays clean, interference grows with lexicon scale.** A5 vs
  A0 paired per 3,000 compounds: gain/loss 193/1.5 (500 stems), 172/1.9
  (2,000, 160 seeds), 165/11.1 (8,000), 148/39.2 (20,000). Net gain shrinks
  as accidental parses multiply; at 20,000 stems losses are a quarter of
  gains. Direct/s strata exactness erodes with scale (direct 1.000 ->
  0.949 A0) even though coverage is unchanged: ambiguity, not coverage.
- **Head inflection dominates failure at every scale** (~0% exact A0-A6 on
  inflected-head strata vs 0.74-1.00 A7, declining with lexicon size).
  Unknown constituent caps at ~5-13% for all arms (EXP065 addresses it).
- **Threshold loss persists:** removing unknown_score filtering gains
  +0.000 (500), +0.022..+0.050 (2,000), +0.021..+0.044 (8,000),
  +0.019..+0.034 (20,000). Count-only weights + frozen penalties partly
  measure this artifact in EXP063 unless amended before scoring.
- **Split penalty dominates; edit penalty near-irrelevant; ranking rarely
  binds** (oracle-exact <=0.004 at 500/2,000, ~0.012 at 8,000, ~0.04 at
  20,000 where ambiguity finally makes ranking matter).
- **False-split guard:** simplex FS 0.0% -> 0.1% -> 0.8% -> 3.4% (A0)
  across 500/2,000/8,000/20,000 stems; A5 adds up to +1.5pp at 20,000.
  Derivation split 1.0% -> 2.4% -> 14.8% -> 30.0% (A0), A2/A5 add
  ~2-3.5pp at large lexica. EXP063's 1pp simplex guard is not trivial at
  realistic lexicon scale; derivations are the sensitive cohort.
- **Power:** discordant rate ~0.059-0.065 at all scales; McNemar n for
  80% power ~1,140-1,270 compounds (2pp), ~510-565 (3pp), ~4,600-5,100
  (1pp). EXP063's 200-row floor detects only ~5pp+. CoDeRooMor compound
  test-cohort size is a first-order admission question.

Replicates: 420 (500 stems × 60 seeds, 2000 stems × 160 seeds, 8000 stems × 160 seeds, 20000 stems × 40 seeds)

## Lexicon 500 stems (60 seeds)

| arm | exact | oracle | unknown | simplex FS | derivation split | abstain |
|---|---|---|---|---|---|---|
| A0 | 0.548±0.010 | 0.548±0.010 | 0.451±0.010 | 0.000±0.001 | 0.010±0.026 | 0.000±0.000 |
| A1 | 0.567±0.010 | 0.568±0.010 | 0.432±0.010 | 0.000±0.001 | 0.010±0.026 | 0.000±0.000 |
| A2 | 0.582±0.010 | 0.583±0.010 | 0.417±0.010 | 0.000±0.001 | 0.011±0.030 | 0.000±0.000 |
| A3 | 0.557±0.010 | 0.558±0.010 | 0.442±0.010 | 0.000±0.001 | 0.010±0.026 | 0.000±0.000 |
| A4 | 0.548±0.010 | 0.549±0.010 | 0.450±0.010 | 0.000±0.001 | 0.010±0.026 | 0.000±0.000 |
| A5 | 0.612±0.010 | 0.613±0.010 | 0.386±0.010 | 0.001±0.001 | 0.011±0.030 | 0.000±0.000 |
| A6 | 0.631±0.010 | 0.633±0.009 | 0.366±0.010 | 0.001±0.001 | 0.011±0.030 | 0.000±0.000 |
| A7 | 0.875±0.007 | 0.877±0.007 | 0.123±0.007 | 0.000±0.001 | 0.011±0.030 | 0.000±0.000 |

- A5 vs A0 paired per 3000 compounds: gain 192.7, loss 1.5, discordant rate 0.065; McNemar n for 80% power: {'1pp': 5083, '2pp': 1271, '3pp': 565}
- A6 vs A0 paired per 3000 compounds: gain 251.9, loss 1.7, discordant rate 0.085; McNemar n for 80% power: {'1pp': 6635, '2pp': 1659, '3pp': 738}
- A7 vs A0 paired per 3000 compounds: gain 982.7, loss 1.6, discordant rate 0.328; McNemar n for 80% power: {'1pp': 25754, '2pp': 6439, '3pp': 2862}

Coverage ceiling (unknown_score removed), exact:
- A0: 0.548 -> 0.548 (threshold loss +0.000)
- A5: 0.612 -> 0.612 (threshold loss +0.000)
- A7: 0.875 -> 0.875 (threshold loss +0.000)

| stratum | n/replicate | A0 | A5 | A7 |
|---|---|---|---|---|
| direct | 1067 | 1.000 | 0.998 | 0.998 |
| s | 532 | 0.998 | 0.998 | 0.998 |
| direct+head_inflection | 468 | 0.009 | 0.009 | 0.997 |
| s+head_inflection | 233 | 0.010 | 0.010 | 0.996 |
| direct+unknown_constituent | 124 | 0.007 | 0.055 | 0.059 |
| drop_final_vowel | 106 | 0.077 | 0.990 | 0.990 |
| a | 60 | 0.017 | 0.992 | 0.992 |
| s+unknown_constituent | 60 | 0.048 | 0.054 | 0.057 |
| e | 58 | 0.020 | 0.021 | 0.021 |
| direct+head_inflection+unknown_constituent | 51 | 0.018 | 0.019 | 0.093 |
| drop_final_vowel+head_inflection | 44 | 0.001 | 0.010 | 0.992 |
| replace_final_a | 28 | 0.000 | 0.989 | 0.989 |
| s+head_inflection+unknown_constituent | 27 | 0.020 | 0.020 | 0.118 |
| a+head_inflection | 26 | 0.000 | 0.010 | 0.985 |
| e+head_inflection | 25 | 0.000 | 0.000 | 0.017 |
| drop_e_s | 24 | 0.970 | 0.989 | 0.989 |

## Lexicon 2000 stems (160 seeds)

| arm | exact | oracle | unknown | simplex FS | derivation split | abstain |
|---|---|---|---|---|---|---|
| A0 | 0.532±0.010 | 0.533±0.010 | 0.465±0.010 | 0.001±0.002 | 0.030±0.047 | 0.000±0.000 |
| A1 | 0.549±0.010 | 0.550±0.010 | 0.448±0.010 | 0.001±0.002 | 0.030±0.047 | 0.000±0.000 |
| A2 | 0.563±0.010 | 0.565±0.010 | 0.434±0.010 | 0.001±0.002 | 0.034±0.053 | 0.000±0.000 |
| A3 | 0.541±0.010 | 0.542±0.010 | 0.457±0.010 | 0.001±0.002 | 0.030±0.047 | 0.000±0.000 |
| A4 | 0.533±0.010 | 0.534±0.010 | 0.464±0.010 | 0.001±0.002 | 0.031±0.047 | 0.000±0.000 |
| A5 | 0.590±0.010 | 0.592±0.010 | 0.406±0.010 | 0.002±0.003 | 0.035±0.053 | 0.000±0.001 |
| A6 | 0.608±0.010 | 0.610±0.009 | 0.388±0.009 | 0.002±0.003 | 0.035±0.053 | 0.000±0.001 |
| A7 | 0.825±0.007 | 0.829±0.007 | 0.170±0.007 | 0.001±0.001 | 0.035±0.053 | 0.000±0.001 |

- A5 vs A0 paired per 3000 compounds: gain 174.1, loss 1.8, discordant rate 0.059; McNemar n for 80% power: {'1pp': 4604, '2pp': 1151, '3pp': 512}
- A6 vs A0 paired per 3000 compounds: gain 227.8, loss 2.0, discordant rate 0.077; McNemar n for 80% power: {'1pp': 6013, '2pp': 1504, '3pp': 669}
- A7 vs A0 paired per 3000 compounds: gain 880.6, loss 2.2, discordant rate 0.294; McNemar n for 80% power: {'1pp': 23097, '2pp': 5775, '3pp': 2567}

Coverage ceiling (unknown_score removed), exact:
- A0: 0.532 -> 0.555 (threshold loss +0.022)
- A5: 0.590 -> 0.616 (threshold loss +0.027)
- A7: 0.825 -> 0.875 (threshold loss +0.050)

| stratum | n/replicate | A0 | A5 | A7 |
|---|---|---|---|---|
| direct | 1083 | 0.983 | 0.982 | 0.982 |
| s | 534 | 0.913 | 0.912 | 0.913 |
| direct+head_inflection | 461 | 0.010 | 0.010 | 0.944 |
| s+head_inflection | 229 | 0.009 | 0.009 | 0.839 |
| direct+unknown_constituent | 121 | 0.006 | 0.060 | 0.065 |
| drop_final_vowel | 104 | 0.098 | 0.931 | 0.932 |
| e | 59 | 0.030 | 0.030 | 0.030 |
| s+unknown_constituent | 59 | 0.041 | 0.046 | 0.049 |
| a | 58 | 0.031 | 0.901 | 0.903 |
| direct+head_inflection+unknown_constituent | 52 | 0.016 | 0.016 | 0.093 |
| drop_final_vowel+head_inflection | 44 | 0.001 | 0.011 | 0.883 |
| replace_final_a | 28 | 0.000 | 0.927 | 0.928 |
| s+head_inflection+unknown_constituent | 26 | 0.015 | 0.015 | 0.075 |
| a+head_inflection | 25 | 0.000 | 0.011 | 0.830 |
| e+head_inflection | 24 | 0.000 | 0.000 | 0.024 |
| drop_e_s | 24 | 0.825 | 0.842 | 0.843 |

## Lexicon 8000 stems (160 seeds)

| arm | exact | oracle | unknown | simplex FS | derivation split | abstain |
|---|---|---|---|---|---|---|
| A0 | 0.531±0.009 | 0.538±0.008 | 0.454±0.010 | 0.008±0.007 | 0.148±0.090 | 0.002±0.001 |
| A1 | 0.548±0.009 | 0.555±0.009 | 0.436±0.010 | 0.008±0.007 | 0.148±0.090 | 0.002±0.001 |
| A2 | 0.557±0.009 | 0.567±0.008 | 0.422±0.011 | 0.012±0.009 | 0.167±0.100 | 0.003±0.001 |
| A3 | 0.540±0.009 | 0.547±0.009 | 0.445±0.010 | 0.008±0.007 | 0.148±0.090 | 0.002±0.001 |
| A4 | 0.531±0.009 | 0.539±0.008 | 0.451±0.010 | 0.009±0.007 | 0.150±0.090 | 0.002±0.001 |
| A5 | 0.582±0.009 | 0.594±0.009 | 0.392±0.012 | 0.013±0.009 | 0.168±0.100 | 0.003±0.001 |
| A6 | 0.600±0.009 | 0.612±0.009 | 0.374±0.012 | 0.014±0.009 | 0.169±0.100 | 0.003±0.001 |
| A7 | 0.815±0.009 | 0.836±0.007 | 0.157±0.007 | 0.007±0.004 | 0.169±0.100 | 0.003±0.001 |

- A5 vs A0 paired per 3000 compounds: gain 164.9, loss 11.1, discordant rate 0.059; McNemar n for 80% power: {'1pp': 4605, '2pp': 1152, '3pp': 512}
- A6 vs A0 paired per 3000 compounds: gain 217.1, loss 11.8, discordant rate 0.076; McNemar n for 80% power: {'1pp': 5987, '2pp': 1497, '3pp': 666}
- A7 vs A0 paired per 3000 compounds: gain 865.2, loss 13.0, discordant rate 0.293; McNemar n for 80% power: {'1pp': 22978, '2pp': 5745, '3pp': 2554}

Coverage ceiling (unknown_score removed), exact:
- A0: 0.531 -> 0.552 (threshold loss +0.021)
- A5: 0.582 -> 0.606 (threshold loss +0.024)
- A7: 0.815 -> 0.859 (threshold loss +0.044)

| stratum | n/replicate | A0 | A5 | A7 |
|---|---|---|---|---|
| direct | 1083 | 0.974 | 0.969 | 0.968 |
| s | 533 | 0.903 | 0.896 | 0.895 |
| direct+head_inflection | 466 | 0.011 | 0.011 | 0.923 |
| s+head_inflection | 228 | 0.009 | 0.009 | 0.823 |
| direct+unknown_constituent | 119 | 0.012 | 0.077 | 0.086 |
| drop_final_vowel | 104 | 0.178 | 0.920 | 0.920 |
| s+unknown_constituent | 60 | 0.044 | 0.050 | 0.056 |
| a | 59 | 0.053 | 0.889 | 0.891 |
| e | 58 | 0.048 | 0.048 | 0.048 |
| direct+head_inflection+unknown_constituent | 51 | 0.016 | 0.017 | 0.123 |
| drop_final_vowel+head_inflection | 45 | 0.001 | 0.011 | 0.868 |
| replace_final_a | 29 | 0.000 | 0.921 | 0.921 |
| e+head_inflection | 25 | 0.001 | 0.001 | 0.042 |
| s+head_inflection+unknown_constituent | 25 | 0.013 | 0.013 | 0.088 |
| a+head_inflection | 24 | 0.001 | 0.009 | 0.829 |
| drop_e_s | 24 | 0.830 | 0.833 | 0.833 |

## Lexicon 20000 stems (40 seeds)

| arm | exact | oracle | unknown | simplex FS | derivation split | abstain |
|---|---|---|---|---|---|---|
| A0 | 0.523±0.009 | 0.547±0.009 | 0.423±0.011 | 0.034±0.013 | 0.300±0.117 | 0.008±0.002 |
| A1 | 0.539±0.009 | 0.564±0.009 | 0.406±0.012 | 0.034±0.013 | 0.301±0.117 | 0.008±0.002 |
| A2 | 0.536±0.010 | 0.574±0.008 | 0.387±0.013 | 0.046±0.016 | 0.332±0.126 | 0.011±0.002 |
| A3 | 0.531±0.009 | 0.555±0.009 | 0.414±0.011 | 0.034±0.013 | 0.301±0.117 | 0.008±0.002 |
| A4 | 0.522±0.009 | 0.547±0.009 | 0.419±0.011 | 0.036±0.013 | 0.303±0.117 | 0.008±0.002 |
| A5 | 0.559±0.010 | 0.600±0.008 | 0.357±0.014 | 0.049±0.016 | 0.335±0.126 | 0.011±0.002 |
| A6 | 0.575±0.010 | 0.618±0.008 | 0.338±0.014 | 0.051±0.016 | 0.336±0.126 | 0.011±0.002 |
| A7 | 0.774±0.012 | 0.842±0.006 | 0.133±0.006 | 0.031±0.006 | 0.337±0.126 | 0.012±0.002 |

- A5 vs A0 paired per 3000 compounds: gain 147.6, loss 39.2, discordant rate 0.062; McNemar n for 80% power: {'1pp': 4888, '2pp': 1222, '3pp': 544}
- A6 vs A0 paired per 3000 compounds: gain 197.3, loss 41.1, discordant rate 0.079; McNemar n for 80% power: {'1pp': 6237, '2pp': 1560, '3pp': 693}
- A7 vs A0 paired per 3000 compounds: gain 797.6, loss 44.5, discordant rate 0.281; McNemar n for 80% power: {'1pp': 22031, '2pp': 5508, '3pp': 2448}

Coverage ceiling (unknown_score removed), exact:
- A0: 0.523 -> 0.542 (threshold loss +0.019)
- A5: 0.559 -> 0.579 (threshold loss +0.019)
- A7: 0.774 -> 0.808 (threshold loss +0.034)

| stratum | n/replicate | A0 | A5 | A7 |
|---|---|---|---|---|
| direct | 1091 | 0.949 | 0.930 | 0.928 |
| s | 526 | 0.867 | 0.839 | 0.835 |
| direct+head_inflection | 460 | 0.013 | 0.012 | 0.861 |
| s+head_inflection | 225 | 0.009 | 0.009 | 0.761 |
| direct+unknown_constituent | 121 | 0.024 | 0.117 | 0.129 |
| drop_final_vowel | 106 | 0.283 | 0.880 | 0.879 |
| s+unknown_constituent | 61 | 0.054 | 0.056 | 0.070 |
| e | 59 | 0.078 | 0.078 | 0.078 |
| a | 57 | 0.079 | 0.846 | 0.844 |
| direct+head_inflection+unknown_constituent | 53 | 0.019 | 0.019 | 0.159 |
| drop_final_vowel+head_inflection | 44 | 0.006 | 0.015 | 0.818 |
| replace_final_a | 27 | 0.000 | 0.864 | 0.862 |
| e+head_inflection | 26 | 0.003 | 0.003 | 0.088 |
| s+head_inflection+unknown_constituent | 25 | 0.012 | 0.012 | 0.113 |
| a+head_inflection | 24 | 0.000 | 0.009 | 0.742 |
| drop_e_s | 24 | 0.843 | 0.812 | 0.808 |

## Penalty sensitivity, A5 at 2000 stems (10 seeds)

| edit,split | exact | simplex FS | derivation split |
|---|---|---|---|
| edit=0.0,split=1.0 | 0.616±0.008 | 0.002±0.002 | 0.040±0.073 |
| edit=0.0,split=2.0 | 0.595±0.008 | 0.002±0.002 | 0.038±0.071 |
| edit=0.0,split=3.0 | 0.484±0.007 | 0.001±0.001 | 0.018±0.033 |
| edit=0.25,split=1.0 | 0.617±0.008 | 0.002±0.002 | 0.040±0.073 |
| edit=0.25,split=2.0 | 0.594±0.007 | 0.002±0.002 | 0.038±0.070 |
| edit=0.25,split=3.0 | 0.482±0.008 | 0.001±0.001 | 0.016±0.028 |
| edit=0.5,split=1.0 | 0.617±0.008 | 0.002±0.002 | 0.040±0.073 |
| edit=0.5,split=2.0 | 0.593±0.007 | 0.002±0.002 | 0.036±0.067 |
| edit=0.5,split=3.0 | 0.479±0.008 | 0.001±0.001 | 0.015±0.027 |
| edit=1.0,split=1.0 | 0.617±0.008 | 0.002±0.002 | 0.040±0.072 |
| edit=1.0,split=2.0 | 0.590±0.007 | 0.002±0.001 | 0.035±0.064 |
| edit=1.0,split=3.0 | 0.473±0.008 | 0.001±0.001 | 0.014±0.026 |
| edit=1.5,split=1.0 | 0.616±0.007 | 0.002±0.002 | 0.037±0.068 |
| edit=1.5,split=2.0 | 0.586±0.008 | 0.001±0.001 | 0.032±0.058 |
| edit=1.5,split=3.0 | 0.466±0.008 | 0.001±0.001 | 0.014±0.024 |

