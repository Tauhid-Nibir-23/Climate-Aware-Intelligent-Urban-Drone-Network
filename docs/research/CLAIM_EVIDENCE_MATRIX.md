# Claim-evidence matrix

## Current claims (validated run, seeds 2000-2099, 26 December 2026)

Files are in `results/validated/`; tables are in [VALIDATED_RESULTS.md](VALIDATED_RESULTS.md). All limitations also include: simulation only, uncalibrated wind, rain and temperature, and exact energy prediction unless stated.

| Claim | Experiment | File | Statistics | Limitation | Safe? |
|---|---|---|---|---|---|
| With partial recharge, BAPA+P completes more missions and loses fewer drones than FCFS+P at 8-10 m/s | V1 | `primary_tests.csv` | +18 to +41 points; 3.1 to 3.9 fewer drones; Holm p < 0.001 | 35% threshold only | Yes, stating the threshold |
| BAPA's advantage depends on the recharge rule | V1 | `primary_tests.csv` | Interaction significant in 12 of 12 | Two thresholds only | Yes |
| With full recharge, BAPA+P completes more missions at 9.5 and 10 m/s | V1 | `primary_tests.csv` | +11.1 and +19.5 points; p < 0.001 | Worse at 8 m/s; no difference at 9 | Yes, only with the 8 and 9 m/s results |
| With full recharge, BAPA+P serves far villages worse than FCFS+P | V1 | `primary_tests.csv` | -5.5 to -14.7 points; p < 0.05 | Stand-in coordinates | Yes, must be reported |
| Priority gives most of the medicine speed-up | V2 | `exploratory_tests.csv` | -18.7 min from P; -5.4 min more from BAPA | Exploratory; delivered orders only | Yes, labelled exploratory |
| Planning with real wind avoids drone losses | V2 | `exploratory_tests.csv` | -1.22 drones against climate-blind; on-time -4.0 points | Exploratory; 8 m/s | Yes, with the on-time cost |
| BAPA loses few drones under modest energy error | V4 | `summary.csv` | 0 at 10%; up to 0.10 at 20% and 0.49 at 30% | Independent error per mission | Yes, with the numbers |
| BAPA always beats FCFS | V1, V3 | both test files | Contradicted | | **No** |
| No drones are ever lost | V4 | `summary.csv` | Contradicted at 20-30% error | | **No** |
| Best-fit drone choice improves results | V2 | `exploratory_tests.csv` | No difference | | **No** |
| Inventory sharing, live weather, battery health, real flights, proven flood response | none | | Not tested here | | **No** |

---

> **Superseded.** Everything below comes from seeds 1000-1099 with the original, unsourced coordinates. It is kept as a record; do not quote its values.

Mean ± 95% CI, 100 paired seeds. P = category priority, R = recharge fix, Blind = same check but assumes calm weather.
Files are in `results/corrected/`. p-values are Holm-adjusted paired t-tests (`ablation_tests.csv`, `always_charge_tests.csv`).

## A. Ablation (wind 8 m/s, 35% recharge threshold)

| Policy | Mission success % | Medicine on time % | Medicine time min | Drones lost | Reserve violations | Wh / delivery |
|---|---|---|---|---|---|---|
| FCFS | 72.12 ± 4.40 | 69.00 ± 4.56 | 26.96 ± 3.98 | 3.28 ± 0.19 | 6.10 ± 0.33 | 60.06 ± 2.36 |
| FCFS+P | 76.47 ± 4.12 | 87.04 ± 3.24 | 14.62 ± 1.95 | 2.98 ± 0.21 | 6.38 ± 0.35 | 59.87 ± 2.24 |
| BAPA | 96.20 ± 1.12 | 86.70 ± 3.10 | 23.54 ± 3.01 | 0.00 ± 0.00 | 0.00 ± 0.00 | 54.97 ± 1.25 |
| BAPA+P | 96.00 ± 1.10 | 97.42 ± 1.17 | 10.47 ± 0.97 | 0.00 ± 0.00 | 0.00 ± 0.00 | 54.85 ± 1.21 |
| BAPA+R | 98.47 ± 0.63 | 94.61 ± 1.67 | 18.09 ± 2.02 | 0.00 ± 0.00 | 0.00 ± 0.00 | 56.04 ± 1.35 |
| Blind+P+R | 96.45 ± 1.34 | 98.58 ± 1.02 | 10.98 ± 1.25 | 0.96 ± 0.19 | 5.57 ± 0.43 | 57.66 ± 1.60 |
| BAPA+P+R | 98.45 ± 0.63 | 98.05 ± 1.03 | 9.67 ± 0.70 | 0.00 ± 0.00 | 0.00 ± 0.00 | 56.03 ± 1.35 |

## H. Strongest simple baseline: recharge fully after every flight

| Wind m/s | Policy | Mission success % | Medicine delivered % | Drones lost |
|---|---|---|---|---|
| 6 | FCFS+P | 100.00 ± 0.00 | 100.00 ± 0.00 | 0.00 ± 0.00 |
| 6 | BAPA+P+R | 100.00 ± 0.00 | 100.00 ± 0.00 | 0.00 ± 0.00 |
| 8 | FCFS+P | 100.00 ± 0.00 | 100.00 ± 0.00 | 0.00 ± 0.00 |
| 8 | BAPA+P+R | 98.47 ± 0.63 | 98.28 ± 0.87 | 0.00 ± 0.00 |
| 9 | FCFS+P | 95.90 ± 2.64 | 98.18 ± 1.90 | 0.51 ± 0.20 |
| 9 | BAPA+P+R | 90.47 ± 1.44 | 90.14 ± 1.92 | 0.00 ± 0.00 |
| 10 | FCFS+P | 54.50 ± 5.38 | 75.86 ± 5.38 | 3.23 ± 0.22 |
| 10 | BAPA+P+R | 73.30 ± 1.77 | 72.88 ± 2.52 | 0.00 ± 0.00 |

## Claims the data supports
| Claim | Evidence | Limitation |
|---|---|---|
| Category priority, not BAPA, gives most of the medicine speed-up | A: FCFS to FCFS+P, -12.3 min (p < 0.001) | Synthetic demand mix |
| The reserve check prevents drone loss | A: FCFS+P to BAPA+P, -2.98 drones (p < 0.001) | Exact by design without energy error; see G |
| The recharge rule removes starvation | A: BAPA+P to BAPA+P+R, +2.45 points mission success (p < 0.001) | Remaining failures are orders beyond safe range |
| Planning with real wind matters in strong wind | A: Blind to BAPA, -0.96 drones (p < 0.001); C: 38.4% vs 73.3% mission success at 10 m/s | At 0-4 m/s neither loses drones |
| BAPA tolerates moderate energy-prediction error | G: 0 drones lost at 10% error, 0.13 at 20%, 0.54 at 30% | Independent error per mission |
| There is a crossover in wind speed | H: against always-charge FCFS, BAPA is lower at 8 and 9 m/s but higher at 10 m/s (54.5% vs 73.3%) | Depends on fleet, range and wind model |

## Claims to avoid
| Claim | Why |
|---|---|
| "BAPA always outperforms FCFS" | Always-charge FCFS completes more missions at 8 m/s (100% vs 98.5%) and 9 m/s (95.9% vs 90.5%); BAPA gives up those orders to protect drones |
| "96.25% vs 77%", "100% medicine in 8.76 min" | Old wind model, recharge bug, 10 seeds. Historical only |
| "Transshipment raises fulfilment from 40% to 100%" or any inventory-coordination benefit | Audit issues 8 and 9 |
| "Zero reserve violations" without qualification | Only holds when energy prediction is exact |
| Live weather, predictive inventory, battery health, CADIN or WI-BCD as contributions | Not implemented or tested |
