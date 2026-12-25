# Validated results

Confirmation run of 26 December 2026: seeds 2000-2099, 7,600 runs, commit `e5b36e7`, coordinates `data/dumki_nodes_verified.json`. Simulation only; nothing is flight-tested. The plan is in [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md); data and manifest are in `results/validated/`. Tables below are generated from those CSVs. Values are mean ± 95% CI.

P = priority medicine > food > general. R = recharge when an order is infeasible. **V1, V3 and V4 policies do not use R**, as specified. Partial = recharge below 35%; full = recharge after every flight.

## Summary

**Where BAPA is better**
- With partial recharge, BAPA+P beats FCFS+P on mission success, far-village success and drones lost at every primary wind (8 to 10 m/s). Mission success is 18 to 41 points higher.
- It loses fewer drones under both recharge rules at every primary wind.
- With full recharge, it completes more missions at 9.5 m/s (+11 points) and 10 m/s (+19 points).

**Where BAPA is worse or no better**
- With full recharge at 8 m/s, FCFS+P completes more missions (99.25% against 93.90%).
- With full recharge, FCFS+P serves far villages better at all four primary winds (by 5.5 to 15 points).
- With full recharge at 9 m/s, mission success does not differ significantly.
- Without the near-hub nodes (V3, exploratory), BAPA+P with partial recharge completes fewer missions at 6 and 8 m/s and gets less medicine there on time.
- At 10 m/s it reaches fewer than 40% of far-village orders.

**What explains the pattern**
- The advantage depends strongly on the recharge rule: the interaction is significant for all 12 wind and outcome pairs. Recharging fully after every flight removes much of BAPA's advantage.
- Priority, not BAPA, gives most of the medicine speed-up (V2: FCFS to FCFS+P, -18.7 min).
- Best-fit drone choice adds nothing: taking the first feasible drone gives the same results (V2).
- A climate-blind check completes as many missions and gets more medicine on time, but loses 1.22 drones per run against none (V2).

**Read with care**
- Six of the ten destinations are within 1 km of the hub, which raises overall success. See V3.
- "Drones lost: 0" holds only when energy prediction is exact. It fails at 20-30% error (V4).
- Medicine time covers delivered orders only. Use medicine on time %.
- V3's partial-recharge deficit may come from idle drones that never recharge, because BAPA+P there has no R. This was not tested.
- Lebukhali's point is a bridge, the Agro Farm and Pangashia points are stand-ins.

## V1. Matched dispatch and recharge

| Recharge | Wind m/s | Policy | Mission success % | Far villages % | Drones lost | Medicine on time % | Medicine time min | Wh per delivery | Reserve violations |
|---|---|---|---|---|---|---|---|---|---|
| partial | 0 | FCFS+P | 95.38 ± 1.62 | 90.83 ± 1.86 | 1.40 ± 0.21 | 98.78 ± 1.37 | 21.39 ± 0.93 | 38.38 ± 1.12 | 4.99 ± 0.36 |
| partial | 0 | BAPA+P | 99.35 ± 0.49 | 98.79 ± 0.86 | 0.00 ± 0.00 | 98.77 ± 0.82 | 21.64 ± 0.88 | 38.46 ± 0.96 | 0.00 ± 0.00 |
| partial | 4 | FCFS+P | 90.62 ± 2.64 | 84.54 ± 2.89 | 2.03 ± 0.25 | 95.21 ± 2.45 | 23.17 ± 1.57 | 41.03 ± 1.23 | 5.04 ± 0.32 |
| partial | 4 | BAPA+P | 99.03 ± 0.41 | 98.00 ± 0.82 | 0.00 ± 0.00 | 98.89 ± 0.65 | 21.99 ± 0.78 | 40.90 ± 1.06 | 0.00 ± 0.00 |
| partial | 6 | FCFS+P | 86.90 ± 2.76 | 78.07 ± 3.23 | 2.65 ± 0.24 | 93.99 ± 2.47 | 24.99 ± 1.39 | 45.04 ± 1.58 | 5.44 ± 0.33 |
| partial | 6 | BAPA+P | 98.28 ± 0.69 | 96.45 ± 1.36 | 0.00 ± 0.00 | 98.33 ± 0.80 | 23.38 ± 1.01 | 44.81 ± 1.23 | 0.00 ± 0.00 |
| partial | 8 | FCFS+P | 74.78 ± 4.46 | 65.01 ± 4.42 | 3.11 ± 0.19 | 83.73 ± 3.92 | 29.06 ± 2.29 | 54.97 ± 2.12 | 6.56 ± 0.36 |
| partial | 8 | BAPA+P | 92.62 ± 1.12 | 82.93 ± 2.41 | 0.00 ± 0.00 | 91.37 ± 2.00 | 23.65 ± 1.15 | 47.91 ± 1.53 | 0.00 ± 0.00 |
| partial | 9 | FCFS+P | 53.10 ± 4.61 | 41.03 ± 4.58 | 3.74 ± 0.11 | 64.89 ± 4.81 | 31.34 ± 2.80 | 65.95 ± 3.50 | 6.17 ± 0.40 |
| partial | 9 | BAPA+P | 84.88 ± 1.77 | 64.48 ± 3.68 | 0.00 ± 0.00 | 84.89 ± 2.38 | 22.14 ± 0.97 | 45.52 ± 1.66 | 0.00 ± 0.00 |
| partial | 9.5 | FCFS+P | 45.50 ± 4.59 | 32.86 ± 4.58 | 3.78 ± 0.10 | 57.49 ± 5.14 | 34.54 ± 4.28 | 74.54 ± 5.51 | 5.96 ± 0.32 |
| partial | 9.5 | BAPA+P | 79.60 ± 2.02 | 51.61 ± 4.41 | 0.00 ± 0.00 | 78.65 ± 2.78 | 21.57 ± 0.91 | 43.07 ± 2.02 | 0.00 ± 0.00 |
| partial | 10 | FCFS+P | 33.50 ± 3.62 | 21.24 ± 3.49 | 3.94 ± 0.05 | 47.25 ± 5.03 | 31.61 ± 2.85 | 88.05 ± 7.97 | 5.60 ± 0.35 |
| partial | 10 | BAPA+P | 74.45 ± 2.11 | 39.55 ± 4.30 | 0.00 ± 0.00 | 74.38 ± 2.91 | 21.67 ± 1.41 | 41.05 ± 2.12 | 0.00 ± 0.00 |
| full | 0 | FCFS+P | 100.00 ± 0.00 | 100.00 ± 0.00 | 0.00 ± 0.00 | 100.00 ± 0.00 | 20.35 ± 0.65 | 38.73 ± 1.04 | 0.00 ± 0.00 |
| full | 0 | BAPA+P | 100.00 ± 0.00 | 100.00 ± 0.00 | 0.00 ± 0.00 | 100.00 ± 0.00 | 20.35 ± 0.65 | 38.73 ± 1.04 | 0.00 ± 0.00 |
| full | 4 | FCFS+P | 100.00 ± 0.00 | 100.00 ± 0.00 | 0.00 ± 0.00 | 100.00 ± 0.00 | 21.10 ± 0.72 | 41.35 ± 1.15 | 0.00 ± 0.00 |
| full | 4 | BAPA+P | 100.00 ± 0.00 | 100.00 ± 0.00 | 0.00 ± 0.00 | 100.00 ± 0.00 | 21.10 ± 0.72 | 41.35 ± 1.15 | 0.00 ± 0.00 |
| full | 6 | FCFS+P | 100.00 ± 0.00 | 100.00 ± 0.00 | 0.00 ± 0.00 | 99.86 ± 0.19 | 22.22 ± 0.87 | 45.69 ± 1.33 | 0.04 ± 0.05 |
| full | 6 | BAPA+P | 99.90 ± 0.12 | 99.71 ± 0.39 | 0.00 ± 0.00 | 99.77 ± 0.26 | 22.21 ± 0.87 | 45.58 ± 1.34 | 0.00 ± 0.00 |
| full | 8 | FCFS+P | 99.25 ± 0.76 | 98.72 ± 1.02 | 0.16 ± 0.11 | 99.17 ± 0.51 | 25.72 ± 1.21 | 55.21 ± 1.77 | 2.36 ± 0.40 |
| full | 8 | BAPA+P | 93.90 ± 1.06 | 85.36 ± 2.48 | 0.00 ± 0.00 | 92.39 ± 1.83 | 22.78 ± 1.07 | 48.53 ± 1.65 | 0.00 ± 0.00 |
| full | 9 | FCFS+P | 85.62 ± 3.95 | 79.98 ± 4.61 | 1.68 ± 0.29 | 89.63 ± 3.56 | 32.42 ± 2.56 | 66.48 ± 3.00 | 5.00 ± 0.50 |
| full | 9 | BAPA+P | 85.22 ± 1.78 | 65.25 ± 3.72 | 0.00 ± 0.00 | 85.37 ± 2.40 | 21.35 ± 0.91 | 45.75 ± 1.69 | 0.00 ± 0.00 |
| full | 9.5 | FCFS+P | 68.65 ± 5.66 | 59.23 ± 6.08 | 2.82 ± 0.27 | 76.10 ± 5.17 | 33.82 ± 2.37 | 76.54 ± 4.56 | 5.56 ± 0.45 |
| full | 9.5 | BAPA+P | 79.78 ± 2.01 | 51.96 ± 4.42 | 0.00 ± 0.00 | 79.41 ± 2.78 | 20.80 ± 0.79 | 43.24 ± 2.03 | 0.00 ± 0.00 |
| full | 10 | FCFS+P | 55.00 ± 5.82 | 45.06 ± 5.96 | 3.27 ± 0.22 | 67.04 ± 5.78 | 34.82 ± 2.15 | 93.38 ± 8.14 | 5.87 ± 0.43 |
| full | 10 | BAPA+P | 74.45 ± 2.11 | 39.55 ± 4.30 | 0.00 ± 0.00 | 74.88 ± 2.95 | 20.63 ± 0.79 | 41.05 ± 2.12 | 0.00 ± 0.00 |

## Primary tests (confirmatory, one Holm family of 36)

| Wind m/s | Outcome | Contrast | n | Difference [95% CI] | dz | t p (Holm) | Wilcoxon p (Holm) | Result |
|---|---|---|---|---|---|---|---|---|
| 8 | Mission success % | BAPA+P - FCFS+P, partial recharge | 100 | +17.85 [+13.64, +22.06] | +0.84 | <0.001 | <0.001 | **BAPA better** |
| 8 | Mission success % | BAPA+P - FCFS+P, full recharge | 100 | -5.35 [-6.45, -4.25] | -0.97 | <0.001 | <0.001 | **BAPA worse** |
| 8 | Mission success % | interaction: partial minus full | 100 | +23.20 [+18.92, +27.48] | +1.08 | <0.001 | <0.001 | **recharge changes the effect** |
| 8 | Far villages % | BAPA+P - FCFS+P, partial recharge | 100 | +17.92 [+13.68, +22.17] | +0.84 | <0.001 | <0.001 | **BAPA better** |
| 8 | Far villages % | BAPA+P - FCFS+P, full recharge | 100 | -13.36 [-15.75, -10.98] | -1.11 | <0.001 | <0.001 | **BAPA worse** |
| 8 | Far villages % | interaction: partial minus full | 100 | +31.29 [+27.02, +35.55] | +1.45 | <0.001 | <0.001 | **recharge changes the effect** |
| 8 | Drones lost | BAPA+P - FCFS+P, partial recharge | 100 | -3.11 [-3.30, -2.92] | -3.20 | <0.001 | <0.001 | **BAPA better** |
| 8 | Drones lost | BAPA+P - FCFS+P, full recharge | 100 | -0.16 [-0.27, -0.05] | -0.28 | 0.016 | 0.016 | **BAPA better** |
| 8 | Drones lost | interaction: partial minus full | 100 | -2.95 [-3.15, -2.75] | -2.90 | <0.001 | <0.001 | **recharge changes the effect** |
| 9 | Mission success % | BAPA+P - FCFS+P, partial recharge | 100 | +31.77 [+27.85, +35.70] | +1.61 | <0.001 | <0.001 | **BAPA better** |
| 9 | Mission success % | BAPA+P - FCFS+P, full recharge | 100 | -0.40 [-3.49, +2.69] | -0.03 | 0.798 | 0.084 | not significant |
| 9 | Mission success % | interaction: partial minus full | 100 | +32.17 [+28.33, +36.02] | +1.66 | <0.001 | <0.001 | **recharge changes the effect** |
| 9 | Far villages % | BAPA+P - FCFS+P, partial recharge | 100 | +23.46 [+19.33, +27.58] | +1.13 | <0.001 | <0.001 | **BAPA better** |
| 9 | Far villages % | BAPA+P - FCFS+P, full recharge | 100 | -14.73 [-18.62, -10.84] | -0.75 | <0.001 | <0.001 | **BAPA worse** |
| 9 | Far villages % | interaction: partial minus full | 100 | +38.19 [+34.03, +42.35] | +1.82 | <0.001 | <0.001 | **recharge changes the effect** |
| 9 | Drones lost | BAPA+P - FCFS+P, partial recharge | 100 | -3.74 [-3.85, -3.63] | -6.88 | <0.001 | <0.001 | **BAPA better** |
| 9 | Drones lost | BAPA+P - FCFS+P, full recharge | 100 | -1.68 [-1.97, -1.39] | -1.16 | <0.001 | <0.001 | **BAPA better** |
| 9 | Drones lost | interaction: partial minus full | 100 | -2.06 [-2.32, -1.80] | -1.57 | <0.001 | <0.001 | **recharge changes the effect** |
| 9.5 | Mission success % | BAPA+P - FCFS+P, partial recharge | 100 | +34.10 [+30.46, +37.74] | +1.86 | <0.001 | <0.001 | **BAPA better** |
| 9.5 | Mission success % | BAPA+P - FCFS+P, full recharge | 100 | +11.12 [+6.64, +15.61] | +0.49 | <0.001 | <0.001 | **BAPA better** |
| 9.5 | Mission success % | interaction: partial minus full | 100 | +22.98 [+19.13, +26.82] | +1.19 | <0.001 | <0.001 | **recharge changes the effect** |
| 9.5 | Far villages % | BAPA+P - FCFS+P, partial recharge | 100 | +18.75 [+14.72, +22.78] | +0.92 | <0.001 | <0.001 | **BAPA better** |
| 9.5 | Far villages % | BAPA+P - FCFS+P, full recharge | 100 | -7.26 [-11.94, -2.58] | -0.31 | 0.011 | 0.016 | **BAPA worse** |
| 9.5 | Far villages % | interaction: partial minus full | 100 | +26.01 [+21.78, +30.25] | +1.22 | <0.001 | <0.001 | **recharge changes the effect** |
| 9.5 | Drones lost | BAPA+P - FCFS+P, partial recharge | 100 | -3.78 [-3.88, -3.68] | -7.22 | <0.001 | <0.001 | **BAPA better** |
| 9.5 | Drones lost | BAPA+P - FCFS+P, full recharge | 100 | -2.82 [-3.09, -2.55] | -2.08 | <0.001 | <0.001 | **BAPA better** |
| 9.5 | Drones lost | interaction: partial minus full | 100 | -0.96 [-1.20, -0.72] | -0.81 | <0.001 | <0.001 | **recharge changes the effect** |
| 10 | Mission success % | BAPA+P - FCFS+P, partial recharge | 100 | +40.95 [+37.92, +43.98] | +2.68 | <0.001 | <0.001 | **BAPA better** |
| 10 | Mission success % | BAPA+P - FCFS+P, full recharge | 100 | +19.45 [+14.84, +24.06] | +0.84 | <0.001 | <0.001 | **BAPA better** |
| 10 | Mission success % | interaction: partial minus full | 100 | +21.50 [+17.67, +25.33] | +1.11 | <0.001 | <0.001 | **recharge changes the effect** |
| 10 | Far villages % | BAPA+P - FCFS+P, partial recharge | 100 | +18.31 [+14.60, +22.02] | +0.98 | <0.001 | <0.001 | **BAPA better** |
| 10 | Far villages % | BAPA+P - FCFS+P, full recharge | 100 | -5.51 [-9.92, -1.09] | -0.25 | 0.030 | 0.040 | **BAPA worse** |
| 10 | Far villages % | interaction: partial minus full | 100 | +23.82 [+19.57, +28.06] | +1.11 | <0.001 | <0.001 | **recharge changes the effect** |
| 10 | Drones lost | BAPA+P - FCFS+P, partial recharge | 100 | -3.94 [-3.99, -3.89] | -16.51 | <0.001 | <0.001 | **BAPA better** |
| 10 | Drones lost | BAPA+P - FCFS+P, full recharge | 100 | -3.27 [-3.49, -3.05] | -3.00 | <0.001 | <0.001 | **BAPA better** |
| 10 | Drones lost | interaction: partial minus full | 100 | -0.67 [-0.87, -0.47] | -0.68 | <0.001 | <0.001 | **recharge changes the effect** |

## Comparison with seeds 1000-1099

The earlier seeds used the original coordinates, so seeds and locations changed together. No primary contrast reversed direction. Against the earlier results, four of 36 changed significance:

| Wind, recharge | Outcome | Seeds 1000, old coordinates | Confirmation |
|---|---|---|---|
| 8, full | Drones lost | 0.00, not significant | -0.16, significant |
| 9, full | Mission success | -5.42, significant | -0.40, not significant |
| 9.5, full | Mission success | +2.50, not significant | +11.12, significant |
| 10, full | Far villages | -9.89, tests disagree | -5.51, significant |

As an unplanned exploratory check, seeds 1000-1099 were also run with the new coordinates. Only the last row's significance then differs from the confirmation run, so the other three changes come mainly from the coordinates.

## V2. Component ablation (partial recharge, 8 m/s)

| Policy | Mission success % | Far villages % | Drones lost | Medicine on time % | Medicine time min | Wh per delivery | Reserve violations |
|---|---|---|---|---|---|---|---|
| FCFS | 75.90 ± 3.86 | 65.79 ± 4.04 | 3.05 ± 0.21 | 64.95 ± 5.21 | 47.79 ± 5.98 | 54.29 ± 2.02 | 6.44 ± 0.33 |
| FCFS+P | 74.78 ± 4.46 | 65.01 ± 4.42 | 3.11 ± 0.19 | 83.73 ± 3.92 | 29.06 ± 2.29 | 54.97 ± 2.12 | 6.56 ± 0.36 |
| BAPA+P | 92.62 ± 1.12 | 82.93 ± 2.41 | 0.00 ± 0.00 | 91.37 ± 2.00 | 23.65 ± 1.15 | 47.91 ± 1.53 | 0.00 ± 0.00 |
| Blind+P+R | 94.15 ± 2.07 | 89.80 ± 2.65 | 1.22 ± 0.23 | 96.39 ± 1.63 | 26.34 ± 1.28 | 55.21 ± 1.80 | 5.78 ± 0.45 |
| BAPA+P+R | 93.90 ± 1.06 | 85.36 ± 2.48 | 0.00 ± 0.00 | 92.44 ± 1.86 | 22.67 ± 0.97 | 48.53 ± 1.65 | 0.00 ± 0.00 |
| FirstFeasible+P+R | 93.90 ± 1.06 | 85.36 ± 2.48 | 0.00 ± 0.00 | 92.57 ± 1.82 | 22.93 ± 0.95 | 48.53 ± 1.65 | 0.00 ± 0.00 |

Exploratory tests:

| Wind | Recharge | Orders/h | Error | B minus A | Outcome | Difference [95% CI] | t p | Wilcoxon p |
|---|---|---|---|---|---|---|---|---|
| 8 | partial | 8 | 0 | FCFS+P − FCFS | Mission success % | -1.12 [-5.73, +3.48] | 1.000 | 1.000 |
| 8 | partial | 8 | 0 | FCFS+P − FCFS | Medicine on time % | +18.78 [+13.80, +23.76] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | FCFS+P − FCFS | Medicine time min | -18.73 [-24.61, -12.85] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | FCFS+P − FCFS | Drones lost | +0.06 [-0.19, +0.31] | 1.000 | 1.000 |
| 8 | partial | 8 | 0 | BAPA+P − FCFS+P | Mission success % | +17.85 [+13.64, +22.06] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P − FCFS+P | Medicine on time % | +7.64 [+3.80, +11.48] | 0.005 | 0.014 |
| 8 | partial | 8 | 0 | BAPA+P − FCFS+P | Medicine time min | -5.41 [-7.57, -3.26] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -3.11 [-3.30, -2.92] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P+R − BAPA+P | Mission success % | +1.27 [+0.52, +2.03] | 0.031 | 0.004 |
| 8 | partial | 8 | 0 | BAPA+P+R − BAPA+P | Medicine on time % | +1.07 [+0.17, +1.96] | 0.422 | 0.205 |
| 8 | partial | 8 | 0 | BAPA+P+R − BAPA+P | Medicine time min | -0.97 [-1.71, -0.23] | 0.251 | 0.933 |
| 8 | partial | 8 | 0 | BAPA+P+R − BAPA+P | Drones lost | +0.00 [+0.00, +0.00] | 1.000 | 1.000 |
| 8 | partial | 8 | 0 | BAPA+P+R − Blind+P+R | Mission success % | -0.25 [-2.19, +1.69] | 1.000 | 0.577 |
| 8 | partial | 8 | 0 | BAPA+P+R − Blind+P+R | Medicine on time % | -3.95 [-5.88, -2.03] | 0.003 | 0.004 |
| 8 | partial | 8 | 0 | BAPA+P+R − Blind+P+R | Medicine time min | -3.67 [-4.86, -2.48] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P+R − Blind+P+R | Drones lost | -1.22 [-1.45, -0.99] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P+R − FirstFeasible+P+R | Mission success % | +0.00 [+0.00, +0.00] | 1.000 | 1.000 |
| 8 | partial | 8 | 0 | BAPA+P+R − FirstFeasible+P+R | Medicine on time % | -0.13 [-0.48, +0.21] | 1.000 | 1.000 |
| 8 | partial | 8 | 0 | BAPA+P+R − FirstFeasible+P+R | Medicine time min | -0.26 [-0.62, +0.11] | 1.000 | 1.000 |
| 8 | partial | 8 | 0 | BAPA+P+R − FirstFeasible+P+R | Drones lost | +0.00 [+0.00, +0.00] | 1.000 | 1.000 |
| 8 | partial | 8 | 0 | BAPA+P+R − FCFS+P | Mission success % | +19.12 [+14.84, +23.41] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P+R − FCFS+P | Medicine on time % | +8.71 [+4.90, +12.51] | <0.001 | 0.001 |
| 8 | partial | 8 | 0 | BAPA+P+R − FCFS+P | Medicine time min | -6.39 [-8.46, -4.31] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P+R − FCFS+P | Drones lost | -3.11 [-3.30, -2.92] | <0.001 | <0.001 |

## V3. Without near-hub nodes (exploratory)

Not paired with V1, because removing nodes changes the orders drawn.

| Recharge | Wind m/s | Policy | Mission success % | Drones lost | Medicine on time % | Medicine time min | Wh per delivery |
|---|---|---|---|---|---|---|---|
| partial | 6 | FCFS+P | 38.77 ± 3.24 | 3.83 ± 0.08 | 60.11 ± 5.04 | 41.21 ± 3.34 | 86.99 ± 1.69 |
| partial | 6 | BAPA+P | 32.15 ± 2.76 | 0.00 ± 0.00 | 40.32 ± 4.19 | 51.95 ± 5.09 | 83.44 ± 1.55 |
| partial | 8 | FCFS+P | 29.23 ± 2.75 | 3.82 ± 0.08 | 46.54 ± 4.87 | 44.92 ± 3.95 | 107.80 ± 3.04 |
| partial | 8 | BAPA+P | 23.25 ± 1.96 | 0.00 ± 0.00 | 28.11 ± 3.46 | 47.20 ± 4.20 | 97.04 ± 2.13 |
| partial | 9 | FCFS+P | 21.25 ± 2.07 | 3.91 ± 0.06 | 37.73 ± 4.02 | 49.78 ± 4.51 | 132.63 ± 5.63 |
| partial | 9 | BAPA+P | 24.50 ± 2.96 | 0.00 ± 0.00 | 27.18 ± 3.66 | 44.68 ± 5.22 | 104.22 ± 2.04 |
| partial | 10 | FCFS+P | 15.47 ± 2.66 | 3.81 ± 0.12 | 27.34 ± 4.24 | 51.59 ± 5.20 | 225.89 ± 30.69 |
| partial | 10 | BAPA+P | 19.95 ± 2.45 | 0.00 ± 0.00 | 21.64 ± 2.98 | 34.29 ± 3.31 | 113.21 ± 3.10 |
| full | 6 | FCFS+P | 99.35 ± 0.36 | 0.00 ± 0.00 | 97.57 ± 1.17 | 32.85 ± 1.03 | 87.80 ± 0.95 |
| full | 6 | BAPA+P | 99.25 ± 0.38 | 0.00 ± 0.00 | 97.38 ± 1.22 | 32.83 ± 1.01 | 87.65 ± 0.92 |
| full | 8 | FCFS+P | 83.40 ± 2.69 | 0.35 ± 0.18 | 89.93 ± 2.65 | 39.78 ± 2.00 | 106.97 ± 1.81 |
| full | 8 | BAPA+P | 82.95 ± 1.86 | 0.00 ± 0.00 | 81.84 ± 2.94 | 34.38 ± 1.15 | 99.40 ± 1.32 |
| full | 9 | FCFS+P | 50.62 ± 4.69 | 2.14 ± 0.32 | 67.06 ± 5.49 | 52.27 ± 3.80 | 132.88 ± 5.17 |
| full | 9 | BAPA+P | 64.10 ± 2.90 | 0.00 ± 0.00 | 64.97 ± 3.67 | 30.56 ± 1.57 | 105.93 ± 1.56 |
| full | 10 | FCFS+P | 21.27 ± 3.54 | 3.52 ± 0.20 | 33.06 ± 4.72 | 57.04 ± 5.58 | 232.42 ± 30.26 |
| full | 10 | BAPA+P | 38.17 ± 3.96 | 0.00 ± 0.00 | 37.72 ± 4.31 | 27.87 ± 1.85 | 114.48 ± 2.84 |

| Wind | Recharge | Orders/h | Error | B minus A | Outcome | Difference [95% CI] | t p | Wilcoxon p |
|---|---|---|---|---|---|---|---|---|
| 6 | partial | 8 | 0 | BAPA+P − FCFS+P | Mission success % | -6.62 [-10.15, -3.10] | 0.006 | 0.007 |
| 6 | partial | 8 | 0 | BAPA+P − FCFS+P | Medicine on time % | -19.79 [-25.47, -14.11] | <0.001 | <0.001 |
| 6 | partial | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -3.83 [-3.91, -3.75] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P − FCFS+P | Mission success % | -5.97 [-8.44, -3.51] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P − FCFS+P | Medicine on time % | -18.43 [-22.70, -14.16] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -3.82 [-3.90, -3.74] | <0.001 | <0.001 |
| 9 | partial | 8 | 0 | BAPA+P − FCFS+P | Mission success % | +3.25 [-0.21, +6.71] | 0.849 | 1.000 |
| 9 | partial | 8 | 0 | BAPA+P − FCFS+P | Medicine on time % | -10.55 [-15.53, -5.58] | 0.001 | 0.002 |
| 9 | partial | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -3.91 [-3.97, -3.85] | <0.001 | <0.001 |
| 10 | partial | 8 | 0 | BAPA+P − FCFS+P | Mission success % | +4.47 [+2.11, +6.84] | 0.006 | 0.004 |
| 10 | partial | 8 | 0 | BAPA+P − FCFS+P | Medicine on time % | -5.70 [-9.86, -1.54] | 0.132 | 0.250 |
| 10 | partial | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -3.81 [-3.93, -3.69] | <0.001 | <0.001 |
| 6 | full | 8 | 0 | BAPA+P − FCFS+P | Mission success % | -0.10 [-0.24, +0.04] | 1.000 | 1.000 |
| 6 | full | 8 | 0 | BAPA+P − FCFS+P | Medicine on time % | -0.19 [-0.65, +0.26] | 1.000 | 1.000 |
| 6 | full | 8 | 0 | BAPA+P − FCFS+P | Drones lost | +0.00 [+0.00, +0.00] | 1.000 | 1.000 |
| 8 | full | 8 | 0 | BAPA+P − FCFS+P | Mission success % | -0.45 [-2.30, +1.40] | 1.000 | 0.336 |
| 8 | full | 8 | 0 | BAPA+P − FCFS+P | Medicine on time % | -8.09 [-11.19, -4.99] | <0.001 | <0.001 |
| 8 | full | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -0.35 [-0.53, -0.17] | 0.006 | 0.001 |
| 9 | full | 8 | 0 | BAPA+P − FCFS+P | Mission success % | +13.47 [+9.60, +17.35] | <0.001 | <0.001 |
| 9 | full | 8 | 0 | BAPA+P − FCFS+P | Medicine on time % | -2.09 [-7.20, +3.02] | 1.000 | 1.000 |
| 9 | full | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -2.14 [-2.46, -1.82] | <0.001 | <0.001 |
| 10 | full | 8 | 0 | BAPA+P − FCFS+P | Mission success % | +16.90 [+13.60, +20.20] | <0.001 | <0.001 |
| 10 | full | 8 | 0 | BAPA+P − FCFS+P | Medicine on time % | +4.67 [-0.00, +9.34] | 0.702 | 0.317 |
| 10 | full | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -3.52 [-3.72, -3.32] | <0.001 | <0.001 |

Near-hub success in the full network (V1) is in the `near_hub_success_pct` rows of `summary.csv`.

## V4. Energy-prediction error, full recharge (exploratory)

| Wind m/s | Energy error | Policy | Mission success % | Far villages % | Drones lost | Reserve violations |
|---|---|---|---|---|---|---|
| 8 | 0 | FCFS+P | 99.25 ± 0.76 | 98.72 ± 1.02 | 0.16 ± 0.11 | 2.36 ± 0.40 |
| 8 | 0 | BAPA+P | 93.90 ± 1.06 | 85.36 ± 2.48 | 0.00 ± 0.00 | 0.00 ± 0.00 |
| 8 | 0.1 | FCFS+P | 98.97 ± 1.11 | 98.30 ± 1.21 | 0.23 ± 0.13 | 2.57 ± 0.39 |
| 8 | 0.1 | BAPA+P | 93.90 ± 1.06 | 85.36 ± 2.48 | 0.00 ± 0.00 | 0.76 ± 0.18 |
| 8 | 0.2 | FCFS+P | 96.83 ± 1.78 | 94.79 ± 1.87 | 0.68 ± 0.18 | 2.93 ± 0.38 |
| 8 | 0.2 | BAPA+P | 93.65 ± 1.04 | 84.71 ± 2.46 | 0.10 ± 0.06 | 1.43 ± 0.26 |
| 8 | 0.3 | FCFS+P | 94.08 ± 2.41 | 90.61 ± 2.60 | 1.15 ± 0.21 | 3.38 ± 0.37 |
| 8 | 0.3 | BAPA+P | 92.42 ± 1.23 | 82.29 ± 2.67 | 0.49 ± 0.15 | 2.06 ± 0.31 |
| 10 | 0 | FCFS+P | 55.00 ± 5.82 | 45.06 ± 5.96 | 3.27 ± 0.22 | 5.87 ± 0.43 |
| 10 | 0 | BAPA+P | 74.45 ± 2.11 | 39.55 ± 4.30 | 0.00 ± 0.00 | 0.00 ± 0.00 |
| 10 | 0.1 | FCFS+P | 51.62 ± 5.73 | 40.68 ± 5.94 | 3.40 ± 0.18 | 5.51 ± 0.35 |
| 10 | 0.1 | BAPA+P | 74.45 ± 2.11 | 39.55 ± 4.30 | 0.00 ± 0.00 | 0.50 ± 0.14 |
| 10 | 0.2 | FCFS+P | 50.88 ± 5.41 | 39.72 ± 5.55 | 3.51 ± 0.17 | 5.40 ± 0.27 |
| 10 | 0.2 | BAPA+P | 74.28 ± 2.10 | 39.11 ± 4.26 | 0.07 ± 0.05 | 0.97 ± 0.21 |
| 10 | 0.3 | FCFS+P | 52.48 ± 5.27 | 40.87 ± 5.30 | 3.52 ± 0.16 | 5.45 ± 0.26 |
| 10 | 0.3 | BAPA+P | 73.75 ± 2.06 | 37.84 ± 4.13 | 0.28 ± 0.11 | 1.36 ± 0.24 |

| Wind | Recharge | Orders/h | Error | B minus A | Outcome | Difference [95% CI] | t p | Wilcoxon p |
|---|---|---|---|---|---|---|---|---|
| 8 | full | 8 | 0 | BAPA+P − FCFS+P | Mission success % | -5.35 [-6.45, -4.25] | <0.001 | <0.001 |
| 8 | full | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -0.16 [-0.27, -0.05] | 0.077 | 0.047 |
| 8 | full | 8 | 0.1 | BAPA+P − FCFS+P | Mission success % | -5.08 [-6.28, -3.87] | <0.001 | <0.001 |
| 8 | full | 8 | 0.1 | BAPA+P − FCFS+P | Drones lost | -0.23 [-0.36, -0.10] | 0.010 | <0.001 |
| 8 | full | 8 | 0.2 | BAPA+P − FCFS+P | Mission success % | -3.17 [-4.75, -1.60] | 0.002 | <0.001 |
| 8 | full | 8 | 0.2 | BAPA+P − FCFS+P | Drones lost | -0.58 [-0.75, -0.41] | <0.001 | <0.001 |
| 8 | full | 8 | 0.3 | BAPA+P − FCFS+P | Mission success % | -1.65 [-3.52, +0.22] | 0.796 | <0.001 |
| 8 | full | 8 | 0.3 | BAPA+P − FCFS+P | Drones lost | -0.66 [-0.84, -0.48] | <0.001 | <0.001 |
| 10 | full | 8 | 0 | BAPA+P − FCFS+P | Mission success % | +19.45 [+14.84, +24.06] | <0.001 | <0.001 |
| 10 | full | 8 | 0 | BAPA+P − FCFS+P | Drones lost | -3.27 [-3.49, -3.05] | <0.001 | <0.001 |
| 10 | full | 8 | 0.1 | BAPA+P − FCFS+P | Mission success % | +22.82 [+18.33, +27.32] | <0.001 | <0.001 |
| 10 | full | 8 | 0.1 | BAPA+P − FCFS+P | Drones lost | -3.40 [-3.58, -3.22] | <0.001 | <0.001 |
| 10 | full | 8 | 0.2 | BAPA+P − FCFS+P | Mission success % | +23.40 [+19.24, +27.56] | <0.001 | <0.001 |
| 10 | full | 8 | 0.2 | BAPA+P − FCFS+P | Drones lost | -3.44 [-3.62, -3.26] | <0.001 | <0.001 |
| 10 | full | 8 | 0.3 | BAPA+P − FCFS+P | Mission success % | +21.27 [+17.24, +25.31] | <0.001 | <0.001 |
| 10 | full | 8 | 0.3 | BAPA+P − FCFS+P | Drones lost | -3.24 [-3.43, -3.05] | <0.001 | <0.001 |

## V5. Arrival rate, partial recharge, 8 m/s (exploratory)

At 4 orders/h, about a quarter of orders are released after the horizon, so use the released-orders column.

| Orders/h | Policy | Mission success % | Success, released orders % | Drones lost | Medicine on time % | Medicine time min |
|---|---|---|---|---|---|---|
| 4 | FCFS+P | 61.17 ± 3.13 | 80.11 ± 3.37 | 2.51 ± 0.22 | 67.03 ± 3.87 | 23.22 ± 1.29 |
| 4 | BAPA+P+R | 72.28 ± 2.84 | 93.55 ± 1.15 | 0.00 ± 0.00 | 70.50 ± 3.88 | 20.27 ± 0.84 |
| 6 | FCFS+P | 72.40 ± 3.73 | 74.28 ± 3.81 | 3.06 ± 0.21 | 81.99 ± 3.80 | 27.01 ± 2.16 |
| 6 | BAPA+P+R | 91.67 ± 1.62 | 93.76 ± 1.07 | 0.00 ± 0.00 | 90.74 ± 2.39 | 21.10 ± 0.87 |
| 8 | FCFS+P | 74.78 ± 4.46 | 74.78 ± 4.46 | 3.11 ± 0.19 | 83.73 ± 3.92 | 29.06 ± 2.29 |
| 8 | BAPA+P+R | 93.90 ± 1.06 | 93.90 ± 1.06 | 0.00 ± 0.00 | 92.44 ± 1.86 | 22.67 ± 0.97 |
| 10 | FCFS+P | 75.88 ± 4.03 | 75.88 ± 4.03 | 3.19 ± 0.20 | 86.30 ± 3.49 | 30.87 ± 2.09 |
| 10 | BAPA+P+R | 93.90 ± 1.06 | 93.90 ± 1.06 | 0.00 ± 0.00 | 92.51 ± 1.84 | 23.85 ± 1.11 |
| 12 | FCFS+P | 74.33 ± 4.16 | 74.33 ± 4.16 | 3.18 ± 0.21 | 85.72 ± 3.43 | 32.56 ± 2.35 |
| 12 | BAPA+P+R | 93.90 ± 1.06 | 93.90 ± 1.06 | 0.00 ± 0.00 | 92.06 ± 1.81 | 25.62 ± 1.13 |

| Wind | Recharge | Orders/h | Error | B minus A | Outcome | Difference [95% CI] | t p | Wilcoxon p |
|---|---|---|---|---|---|---|---|---|
| 8 | partial | 4 | 0 | BAPA+P+R − FCFS+P | Mission success % | +11.10 [+8.41, +13.79] | <0.001 | <0.001 |
| 8 | partial | 4 | 0 | BAPA+P+R − FCFS+P | Medicine on time % | +3.47 [+0.79, +6.16] | 0.054 | 0.082 |
| 8 | partial | 4 | 0 | BAPA+P+R − FCFS+P | Drones lost | -2.51 [-2.73, -2.29] | <0.001 | <0.001 |
| 8 | partial | 6 | 0 | BAPA+P+R − FCFS+P | Mission success % | +19.27 [+15.52, +23.03] | <0.001 | <0.001 |
| 8 | partial | 6 | 0 | BAPA+P+R − FCFS+P | Medicine on time % | +8.76 [+4.92, +12.59] | <0.001 | <0.001 |
| 8 | partial | 6 | 0 | BAPA+P+R − FCFS+P | Drones lost | -3.06 [-3.27, -2.85] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P+R − FCFS+P | Mission success % | +19.12 [+14.84, +23.41] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P+R − FCFS+P | Medicine on time % | +8.71 [+4.90, +12.51] | <0.001 | <0.001 |
| 8 | partial | 8 | 0 | BAPA+P+R − FCFS+P | Drones lost | -3.11 [-3.30, -2.92] | <0.001 | <0.001 |
| 8 | partial | 10 | 0 | BAPA+P+R − FCFS+P | Mission success % | +18.02 [+14.28, +21.77] | <0.001 | <0.001 |
| 8 | partial | 10 | 0 | BAPA+P+R − FCFS+P | Medicine on time % | +6.21 [+2.89, +9.53] | 0.003 | 0.006 |
| 8 | partial | 10 | 0 | BAPA+P+R − FCFS+P | Drones lost | -3.19 [-3.39, -2.99] | <0.001 | <0.001 |
| 8 | partial | 12 | 0 | BAPA+P+R − FCFS+P | Mission success % | +19.57 [+15.65, +23.50] | <0.001 | <0.001 |
| 8 | partial | 12 | 0 | BAPA+P+R − FCFS+P | Medicine on time % | +6.35 [+2.89, +9.80] | 0.003 | 0.005 |
| 8 | partial | 12 | 0 | BAPA+P+R − FCFS+P | Drones lost | -3.18 [-3.39, -2.97] | <0.001 | <0.001 |
