# Audit and corrected baseline (25 December 2026)

Baseline commit: `24cba55` (main). Work branch: `research/corrected-engine`. Simulation only; nothing here is flight-tested.

## What was reproduced
- All 39 original tests pass. The flood, transshipment, benchmark and sensitivity CSVs regenerate byte for byte, before and after the engine changes, because every fix is opt-in.
- `requirements.txt` installs in a fresh environment and the dashboard starts without errors. The missing `folium` / `streamlit-folium` noted in `FINAL_REVIEW_REPORT.md` has already been fixed.

## Issues
| # | Finding | Evidence | Status |
|---|---|---|---|
| 1 | BAPA leaves drones idle above the recharge threshold but below what far villages need | Seed 404: 30/40 delivered, 4 drones idle at 45-60% | Fixed: `recharge_when_infeasible=True`; regression test |
| 2 | Wind never changed ground speed; flood headwind (12 m/s) equalled airspeed (12 m/s) | `src/config.py` | Fixed: `wind_model="ground_speed"` in `src/physics.py`; tests |
| 3 | Flood comparison mixed dispatch policy with priority | `results/run_flood_scenario.py` | Fixed by ablation (experiment A) |
| 4 | BAPA plans with the exact energy the simulator later draws, so zero violations is guaranteed by design | `src/algorithms.py` | Tested with energy error (experiment G) |
| 5 | FCFS picks the first idle drone, not the nearest | `src/algorithms.py` | Docstring corrected; `docs/PAPER_REPORT.md` still says "nearest" |
| 6 | Charging is a c-server FIFO queue with SoC-dependent service, not M/M/c | `_charge_to_full` | README and app wording corrected; older reports still say M/M/c |
| 7 | Benchmark n=30 is 5 seeds x 6 conditions, not 30 independent samples | `run_statistical_tests.py` | Replaced by 100 seeds per condition |
| 8 | **Transshipment logic is unrealistic:** 94.7% of missions fly an item to a village that already stocks it, and 67.0% of backhauls remove the same item just delivered | `results/check_transshipment_logic.py` | **Open. Needs a modelling decision** |
| 9 | "40% to 100% fulfilled" is stock arithmetic (12 hub units / 30 orders vs 72 total units) | `run_transshipment.py` | Open, with #8 |
| 10 | Re-running `run_benchmark_experiments.py` deletes the statistics section of `EXPERIMENTAL_ANALYSIS.md` | git diff after a re-run | Open; re-run `run_statistical_tests.py` or restore with git |

## Corrected setup
`results/run_corrected_experiments.py`, 100 paired seeds (1000-1099), 12,100 runs. Seeds were fixed before running and all results are reported.
Default: 4 drones, 2 bays, 40 orders at 8/h, 30-minute outage batches, 30 C, rain penalty 0.18, wind 8 m/s from a random direction per seed, 35% recharge threshold.

The 8 m/s wind is an assumption (the repository's next-strongest scenario). The old 12 m/s cannot be flown at 12 m/s airspeed. Experiment C covers 0-10 m/s.

## Model limitations to state in the paper
Constant airspeed; steady uniform wind without gusts; rain and temperature penalties not calibrated; power independent of heading; battery loss is only detected at the end of a leg; orders never expire; battery ageing not modelled; one hub.
