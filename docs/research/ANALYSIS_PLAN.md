# Analysis plan for the confirmation run

Written 26 December 2026, before any run on seeds 2000-2099. Changes after that run must be listed under "Deviations", with the reason.

## What was already known
This plan is not blind. It was written after seeing results on seeds 1000-1099 with the original coordinates (`results/corrected/`, and a check run of the new runner). With the sourced coordinates, only distances and safe-range shares had been computed, not policy outcomes. The confirmation seeds are new, but the scenario and the hypotheses were shaped by the earlier results.

## Run
- Command: `python results/run_validated_experiments.py` (seeds 2000-2099, `data/dumki_nodes_verified.json`, output in `results/validated/`).
- Run once. No other seeds will be tried.
- It must not start while any node in the coordinate file has status `pending`.
- Base settings: 4 drones, 2 bays, 40 orders at 8/h, 30-minute batches, 30 C, rain penalty 0.18, ground-speed wind model, wind direction uniform per seed, 480-minute horizon.
- P = priority medicine > food > general. R = `recharge_when_infeasible=True`. Partial recharge = threshold 0.35; full = 1.0.

## Experiments
| ID | Experiment | Settings |
|---|---|---|
| V1 | Matched dispatch x recharge (main result) | FCFS+P and BAPA+P, partial and full recharge; wind 0, 4, 6, 8, 9, 9.5, 10 m/s |
| V2 | Component ablation | Partial, 8 m/s: FCFS; FCFS+P; BAPA+P; Blind+P+R; BAPA+P+R; FirstFeasible+P+R |
| V3 | V1 without near-hub nodes (within 1 km of the hub) | Wind 6, 8, 9, 10 |
| V4 | Energy-prediction error, full recharge | Error 0, 0.1, 0.2, 0.3; wind 8 and 10; FCFS+P and BAPA+P |
| V5 | Arrival rate, partial recharge, 8 m/s | 4, 6, 8, 10, 12 orders/h; FCFS+P and BAPA+P+R |

## Outcome definitions
- **Mission success:** delivered and returned, as a share of all orders. Also reported over orders released before the horizon.
- **Far villages:** Lebukhali, Muradia, Pangashia, Angaria.
- **Near-hub group:** nodes within 1.0 km of the hub in the coordinate file used.
- **Medicine time:** from `placed_time_min` to delivery, delivered orders only. Policies that drop hard orders can look faster.
- **Medicine on time % (main medicine outcome):** delivered within the original allowance counted from `placed_time_min`; undelivered counts as late.
- **Wh per delivery:** `total_energy_drawn_wh` divided by delivered orders.
- **Orders beyond safe range:** round trip exceeds 80% of battery capacity in that run's wind.

## Primary analysis (confirmatory)
- Outcomes, V1 at 8, 9, 9.5 and 10 m/s: mission success, far-village success, drones lost.
- Contrasts: (a) BAPA+P minus FCFS+P, partial recharge; (b) the same, full recharge; (c) interaction, a minus b.
- 4 winds x 3 outcomes x 3 contrasts = **36 tests**, paired by seed.
- One Holm correction over all 36, separately for the paired t-test and the Wilcoxon signed-rank test. Alpha 0.05.
- Report mean difference, 95% CI, Cohen's dz, and both adjusted p-values. A result is called significant only if both tests are below 0.05; disagreements are reported.
- If every per-seed difference is zero, p = 1. If they are all equal and non-zero, the t-test is recorded as p = 0 and dz as infinite.
- A seed with no order in a group (for example no far-village order) is dropped from that test; n is reported.

## Exploratory analysis
Everything else: V2-V5 and the V1 winds and outcomes outside the primary set. Holm is applied within each experiment only to limit noise. These results will be labelled exploratory.

## Known limits
- V3 removes nodes before orders are generated, so its demand differs from V1; V1 and V3 are not paired.
- Some coordinates are stand-ins (see the `status` field).
- Wind, rain and temperature effects are not calibrated against flights.
