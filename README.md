# Climate-Aware Intelligent Urban Drone Network

[![Tests](https://github.com/Tauhid-Nibir-23/Climate-Aware-Intelligent-Urban-Drone-Network/actions/workflows/tests.yml/badge.svg)](https://github.com/Tauhid-Nibir-23/Climate-Aware-Intelligent-Urban-Drone-Network/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**An Integrated Simulation Framework for Battery-Aware Multi-Drone Delivery Optimization**  
*Case Study: Dumki Upazila, Patuakhali, Bangladesh*  
*Course: Simulation and Modeling*

- Paper Report: [Paper Report](docs/PAPER_REPORT.md)
- Research Gap Analysis: [Research Gap Analysis](docs/RESEARCH_GAP.md)
- Literature & Background: [Related Work](docs/RELATED_WORK.md)
- Experimental & Statistical Analysis: [Experimental Analysis](results/EXPERIMENTAL_ANALYSIS.md)
- Parameter Sensitivity (10 seeds, Mean ± 95% CI): [Sensitivity Analysis](results/SENSITIVITY_ANALYSIS.md)

---

> **Current results:** [validated experiments](docs/research/VALIDATED_RESULTS.md). The flood, benchmark and transshipment figures further down come from an earlier model and are kept for reference only.

## Project Overview

This project models and simulates an autonomous multi-drone delivery logistics network serving emergency medical and essential supply needs across Dumki Upazila, Patuakhali, Bangladesh.

The system uses a **Spatial-Temporal Discrete-Event Simulation (DES)** built with **SimPy** and **NetworkX** to evaluate operational trade-offs between:
1. **Baseline Dispatching (`FCFS + Greedy`)**: First-come, first-served assignment without round-trip energy or climate verification.
2. **Proposed Battery-Aware & Payload-Constrained Dispatching (`BAPA`)**: Verifies outbound loaded + inbound empty trip energy under ambient weather multipliers ($\kappa_{\text{climate}}$) and enforces a minimum 20% State-of-Charge (`min_reserve_soc = 0.20`) safety reserve before dispatch.

### Key Modeled Realities
- **Spatial Topology:** Central hub at **PSTU Central Drone Command & Charging Hub (`DEPOT-PSTU`)** serving 10 campus and regional delivery destinations—including **Dumki Upazila Health Complex (`LOC-DUMKI-HOSP`)**, rural clinics, and union council posts.
- **Flight Energy & Climate Derating:** Battery depletion scales with flight distance, package payload ($m_{\text{payload}}$), and ambient temperature/headwind multiplier ($\kappa_{\text{climate}}$: `1.06x` Temperate, `1.18x` Moderate Summer, `1.405x` Extreme Heatwave).
- **Charging Queue (c-server FIFO, SoC-dependent service time):** Shared depot charging bay contention and FIFO queuing delays.

---

## Quick Start (Linux / macOS)

Requires **Python 3.12+** (tested on **Python 3.14.10**).

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install pinned dependencies
pip install -r requirements.txt
```

### Run the Interactive Streamlit Dashboard

```bash
python -m streamlit run app.py
```

*(Windows users can also activate `.venv\Scripts\activate` or use `run.bat` / `run_app.py`.)*

### Run Headless Simulation (CLI)

Execute a deterministic headless simulation and print summary metrics directly to the terminal:

```bash
python -m src.simulation --seed 42
```

Optional CLI flags:

```bash
# Run only BAPA under Extreme Heatwave in high-load conditions and output JSON
python -m src.simulation --seed 42 --policy bapa --weather extreme --fleet-size 3 --requests 35 --arrival-rate 10 --recharge-threshold 0.35 --json

# Run with flood weather scenario
python -m src.simulation --seed 42 --weather flood

# Inspect all CLI flags
python -m src.simulation --help
```

### Reproduce Benchmarks, Sensitivity Sweeps, Flood Relief & Statistical Tests

```bash
python results/run_benchmark_experiments.py
python results/run_sensitivity_analysis.py
python results/run_flood_scenario.py
python results/run_transshipment.py
python results/run_statistical_tests.py
```

---

## Running Tests

Run the automated `pytest` suite (65 unit and regression tests):

```bash
pytest -q
```

For detailed per-test output:

```bash
python -m pytest -v
```

Continuous integration runs `pytest -q` automatically on every push via [`.github/workflows/tests.yml`](.github/workflows/tests.yml).

---

## Benchmark Headline Results (from CSV)

Results below are sourced directly from [`results/benchmark_aggregated.csv`](results/benchmark_aggregated.csv) and [`results/benchmark_per_seed.csv`](results/benchmark_per_seed.csv) ($n = 5$ paired random seeds: `42, 101, 202, 303, 404`; `480.0 min` horizon per run).

### Key Takeaways
- **Zero Mid-Air Losses & Reserve Violations Under BAPA:** Across all 6 regime-weather conditions (30 BAPA runs total), BAPA recorded `0.0` return-leg failures, `0.0` lost drones, and `0.0` reserve violations (vs. up to `1.6` mean lost drones and `3.8` mean reserve violations under FCFS).
- **High-Load Stress + Extreme Heatwave (`1.405x`, 3 drones, 35 orders @ 10/hr):**
  - **Mission Success:** `97.7% ± 3.74` (BAPA) vs. `90.84% ± 12.49` (FCFS)
  - **Delivery Success:** `97.7% ± 3.74` (BAPA) vs. `95.42% ± 10.24` (FCFS)
  - **Mean Delivery Time:** `19.13 ± 7.38 min` (BAPA) vs. `30.44 ± 24.08 min` (FCFS)
  - **Worst Single Seed (`seed=42`, per-seed CSV):** FCFS lost all `3` drones (`68.6%` mission success, `77.1%` delivery success, `8` pending), while BAPA lost `0` drones (`91.4%` mission & delivery success, `3` pending at horizon cutoff).
- **Standard Default + Extreme Heatwave (`1.405x`, 4 drones, 25 orders @ 6/hr):**
  - **Mission Success:** `100.0% ± 0.0` (BAPA) vs. `98.4% ± 2.19` (FCFS, `0.4 ± 0.55` return failures/lost drones)
  - **Mean Charging Wait:** Reduced from `20.08 ± 14.44 min` (FCFS) to `17.74 ± 6.41 min` (BAPA); in Moderate Summer (`1.18x`), reduced from `10.66 ± 14.39 min` to `3.62 ± 4.77 min`.

### Aggregated Multi-Seed Summary (`results/benchmark_aggregated.csv`, Mean ± SD)

| Regime | Weather ($\kappa$) | Policy | Delivery Success (%) | Mission Success (%) | Return Failures | Lost Drones | Reserve Violations | Avg Delivery Time (min) | Total Energy (Wh) | Charging Wait (min) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Standard_Default` | Temperate (`1.06`) | FCFS | `100.0 ± 0.0` | `100.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `0.6 ± 0.89` | `5.1 ± 1.24` | `812.94 ± 38.34` | `6.92 ± 13.09` |
| `Standard_Default` | Temperate (`1.06`) | **BAPA** | `100.0 ± 0.0` | `100.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `4.59 ± 0.43` | `812.94 ± 38.34` | `3.75 ± 6.31` |
| `Standard_Default` | Moderate Summer (`1.18`) | FCFS | `100.0 ± 0.0` | `100.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `1.2 ± 1.1` | `4.87 ± 0.76` | `904.97 ± 42.68` | `10.66 ± 14.39` |
| `Standard_Default` | Moderate Summer (`1.18`) | **BAPA** | `100.0 ± 0.0` | `100.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `4.85 ± 0.71` | `904.97 ± 42.68` | `3.62 ± 4.77` |
| `Standard_Default` | Extreme Heatwave (`1.405`) | FCFS | `100.0 ± 0.0` | `98.4 ± 2.19` | `0.4 ± 0.55` | `0.4 ± 0.55` | `1.6 ± 1.52` | `5.45 ± 1.57` | `1077.53 ± 50.82` | `20.08 ± 14.44` |
| `Standard_Default` | Extreme Heatwave (`1.405`) | **BAPA** | `100.0 ± 0.0` | `100.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `5.42 ± 1.45` | `1077.53 ± 50.82` | `17.74 ± 6.41` |
| `High_Load_Stress` | Temperate (`1.06`) | FCFS | `100.0 ± 0.0` | `100.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `2.8 ± 1.92` | `13.13 ± 3.03` | `1132.44 ± 76.01` | `12.35 ± 8.21` |
| `High_Load_Stress` | Temperate (`1.06`) | **BAPA** | `100.0 ± 0.0` | `100.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `13.54 ± 2.66` | `1132.44 ± 76.01` | `12.54 ± 7.05` |
| `High_Load_Stress` | Moderate Summer (`1.18`) | FCFS | `100.0 ± 0.0` | `99.42 ± 1.3` | `0.2 ± 0.45` | `0.2 ± 0.45` | `2.6 ± 1.82` | `15.79 ± 2.16` | `1260.64 ± 84.61` | `19.56 ± 2.99` |
| `High_Load_Stress` | Moderate Summer (`1.18`) | **BAPA** | `100.0 ± 0.0` | `100.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `15.33 ± 2.5` | `1260.64 ± 84.61` | `11.93 ± 8.85` |
| `High_Load_Stress` | Extreme Heatwave (`1.405`) | FCFS | `95.42 ± 10.24` | `90.84 ± 12.49` | `1.6 ± 0.89` | `1.6 ± 0.89` | `3.8 ± 0.84` | `30.44 ± 24.08` | `1420.95 ± 150.61` | `11.41 ± 10.94` |
| `High_Load_Stress` | Extreme Heatwave (`1.405`) | **BAPA** | `97.7 ± 3.74` | `97.7 ± 3.74` | `0.0 ± 0.0` | `0.0 ± 0.0` | `0.0 ± 0.0` | `19.13 ± 7.38` | `1429.37 ± 129.93` | `11.22 ± 10.57` |

### Flood Relief Scenario (`results/flood_scenario.csv` & `results/flood_scenario_summary.csv`, $n = 10$ Seeds, Mean ± 95% CI)

Models severe monsoon storm conditions (**`Flood` weather**, `1.570x` multiplier from `30°C` + `12 m/s` headwind + `0.18` rain penalty), **30-minute network-outage batch arrivals**, and priority dispatch (**`medicine > food > general`**) across `N = 4` drones, `c = 2` bays, `40` orders (`8.0/hr`), and `480.0 min` horizon:

| Metric | FCFS (Arrival-Order) | BAPA + Priority (`med > food > gen`) | $\Delta$ (BAPA − FCFS) | Paired $t$-test $p$ | Wilcoxon $p$ |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Delivery Success (%) | `85.25 ± 14.14` | **`96.25 ± 5.61`** | `+11.000` | `0.1548` | `0.0938` |
| Mission Success (%) | `77.00 ± 15.10` | **`96.25 ± 5.61`** | `+19.250` | `0.0291` | `0.0117` |
| Lost Drones / Return Failures | `3.30 ± 0.59` | **`0.00 ± 0.00`** | `-3.300` | `4.82e-07` | `0.0020` |
| Reserve Violations | `7.30 ± 1.51` | **`0.00 ± 0.00`** | `-7.300` | `1.69e-06` | `0.0020` |
| Medicine Delivery Rate (%) | `90.10 ± 11.20` | **`100.00 ± 0.00`** | `+9.903` | `0.0766` | `0.0625` |
| Medicine Avg Time (min) | `30.76 ± 21.77` | **`8.76 ± 2.59`** | `-21.998` | `0.0402` | `0.0137` |
| Food Avg Time (min) | `31.96 ± 17.43` | **`16.50 ± 7.18`** | `-15.454` | `0.1044` | `0.1934` |
| General Avg Time (min) | `34.77 ± 17.18` | `33.31 ± 17.44` | `-1.458` | `0.8523` | `0.8457` |

### Inventory & Lateral Transshipment (`results/transshipment.csv` & `results/transshipment_summary.csv`, $n = 10$ Seeds, Mean ± 95% CI)

Evaluates finite per-node stock (`4` per category at `DEPOT-PSTU`, `2` per category at each of the `10` delivery nodes; `30` orders @ `6.0/hr`, Moderate Summer `1.18x`) with **Transshipment OFF** vs. **Transshipment ON** (return-leg backhaul pickups + nearest-node lateral fetches):

| Dispatcher | Mode | Fulfilled Order (%) | Extra Energy vs OFF (Wh) | Avg Delay (min) | Extra Delay vs OFF (min) | Backhaul Pickups | Lateral Fetches | Reserve Violations |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| FCFS | OFF | `40.00 ± 0.00` | `0.00 ± 0.00` | `5.33 ± 0.73` | `0.00 ± 0.00` | `0.00` | `0.00` | `0.80 ± 0.45` |
| FCFS | **ON** | `100.00 ± 0.00` | `+781.63 ± 52.16` | `5.33 ± 0.53` | `-0.01 ± 0.52` | `22.70 ± 0.59` | `0.40 ± 0.50` | `2.00 ± 1.01` |
| BAPA | OFF | `40.00 ± 0.00` | `0.00 ± 0.00` | `5.41 ± 0.86` | `0.00 ± 0.00` | `0.00` | `0.00` | **`0.00 ± 0.00`** |
| BAPA | **ON** | **`100.00 ± 0.00`** | `+782.10 ± 51.58` | `5.49 ± 0.65` | `+0.09 ± 0.69` | `22.30 ± 0.90` | `0.70 ± 0.76` | **`0.00 ± 0.00`** |

---

## Project Structure

```text
.
├── .github/
│   └── workflows/
│       └── tests.yml                  # GitHub Actions CI workflow (runs pytest -q on push/PR)
├── .gitignore                         # Ignores .venv, __pycache__, .pytest_cache, *.pyc
├── pytest.ini                         # Pytest pythonpath and testpaths configuration
├── requirements.txt                   # Pinned direct Python dependencies
├── app.py                             # Streamlit dashboard (Radar, Map, Benchmark, Logs, Docs)
├── run_app.py                         # Cross-platform Python launcher for Streamlit
├── run.bat                            # Windows batch launcher
├── data/
│   ├── dumki_nodes.json               # Original coordinates (source not recorded)
│   ├── dumki_nodes_verified.json      # Coordinates with source and status per node
│   ├── boundaries/README.md           # Note on verified boundary GeoJSON policy
│   └── demo/README.md                 # Note on deterministic synthetic runtime data
├── src/
│   ├── __init__.py                    # Package initialization
│   ├── config.py                      # DroneSpecs physical constants & WeatherScenario definitions
│   ├── models.py                      # Drone, Battery, DeliveryRequest, and DroneStatus models
│   ├── network.py                     # Haversine distance calculator & NetworkX air corridor graph
│   ├── generator.py                   # Reproducible Poisson & batched flood order generators
│   ├── inventory.py                   # Per-node inventory, nearest-donor & backhaul manager
│   ├── algorithms.py                  # FCFSDispatcher vs. BatteryAwareDispatcher (BAPA)
│   ├── simulation.py                  # SimPy DES engine + headless CLI (`python -m src.simulation`)
│   ├── map_view.py                    # Folium Leaflet map builder (OSM, Esri Satellite, Topo)
│   └── radar_view.py                  # HTML5 Canvas 2D live mission radar builder
├── tests/
│   ├── conftest.py                    # Shared pytest fixtures
│   ├── test_algorithms.py             # Dispatcher & spatial network tests
│   ├── test_battery.py                # Battery physics & validation tests
│   ├── test_charging.py               # Charging bay queue & threshold tests
│   ├── test_dispatch.py               # Concurrency lock & dispatch policy tests
│   ├── test_drone.py                  # Drone entity state & telemetry tests
│   ├── test_metrics.py                # Summary metric calculation & mutual exclusivity tests
│   ├── test_simulation.py             # End-to-end DES, return-failure regression & seed tests
│   ├── test_flood.py                  # Flood weather multiplier, 30-min batching & priority tests
│   ├── test_transshipment.py          # Node inventory, lateral fetch & backhaul pickup tests
│   └── test_visuals.py                # Satellite map default & radar FX contract tests
├── results/
│   ├── run_benchmark_experiments.py   # Multi-seed paired experiment runner
│   ├── run_sensitivity_analysis.py    # 10-seed sensitivity sweeps (fleet, bays, arrival rate) + charts
│   ├── run_flood_scenario.py          # Flood relief paired benchmark (30-min batches + priority)
│   ├── run_transshipment.py           # Transshipment ON vs OFF paired benchmark (backhaul + lateral)
│   ├── run_statistical_tests.py       # Paired t-test & Wilcoxon signed-rank analysis
│   ├── stats_utils.py                 # Student-t, 95% CI, and Wilcoxon statistical helpers
│   ├── benchmark_per_seed.csv         # 60 per-seed simulation records
│   ├── benchmark_aggregated.csv       # 12 aggregated (mean/std) summary rows
│   ├── sensitivity_per_seed.csv       # 340 sensitivity sweep records (10 seeds/config)
│   ├── sensitivity_summary.csv        # Aggregated sensitivity metrics (mean, std, 95% CI)
│   ├── flood_scenario.csv             # 20 paired flood relief runs (10 seeds, FCFS vs BAPA+Priority)
│   ├── flood_scenario_summary.csv     # Aggregated flood relief metrics & paired significance
│   ├── transshipment.csv              # 40 transshipment ON vs OFF paired runs (10 seeds)
│   ├── transshipment_summary.csv      # Aggregated transshipment metrics & paired significance
│   ├── sensitivity_analysis.png       # Multi-panel sensitivity chart (±95% CI)
│   ├── sensitivity_analysis.svg       # Vector source of sensitivity chart
│   ├── SENSITIVITY_ANALYSIS.md        # Formatted sensitivity tables & paired tests
│   └── EXPERIMENTAL_ANALYSIS.md       # Experimental analysis, limitations & significance tests
├── docs/
│   ├── PAPER_REPORT.md                # Paper-style research manuscript summary
│   ├── RELATED_WORK.md                # Literature links (Zipline, battery-aware dispatch, charging queues)
│   └── RESEARCH_GAP.md                # Detailed literature & research gap analysis
├── LICENSE                            # MIT License
├── assets/
│   ├── screenshot_radar.png           # 2D Live Mission Radar (Temperate)
│   ├── screenshot_flood_radar.png     # 2D Radar in Flood Relief Mode
│   ├── screenshot_map_satellite.png   # Default Esri Satellite map over PSTU & Dumki
│   ├── screenshot_benchmark.png       # Head-to-head benchmark KPI cards & charts
│   ├── screenshot_benchmark_telemetry.png # Benchmark table & individual drone telemetry
│   ├── screenshot_event_logs.png      # Chronological discrete-event logs (30-min batches)
│   └── screenshot_architecture.png    # System architecture & mathematical formulation tab
├── archive_legacy_heat_explorer/      # Archived legacy prototype (isolated from active code)
└── PROJECT_REPORT.md / VIVA_PREP.md / PRESENTATION_OUTLINE.md / AUDIT_REPORT.md / FINAL_REVIEW_REPORT.md / PHASE_7_4_CHANGELOG.md
```

---

## Dashboard Screenshots

### 2D Live Mission Radar (Temperate)
![2D Live Mission Radar](assets/screenshot_radar.png)

### Flood Relief Radar Mode (Rain, Blue Water Overlay & Red Medicine Pulse)
![Flood Relief Radar Mode](assets/screenshot_flood_radar.png)

### Interactive Satellite Map (PSTU & Dumki Air Corridors)
![Interactive Satellite Map](assets/screenshot_map_satellite.png)

### Head-to-Head Benchmark (FCFS vs. BAPA)
![Head-to-Head Benchmark](assets/screenshot_benchmark.png)

Additional captures: [Benchmark Fleet Telemetry](assets/screenshot_benchmark_telemetry.png) · [Discrete-Event Logs](assets/screenshot_event_logs.png) · [Architecture & Viva Prep](assets/screenshot_architecture.png)
