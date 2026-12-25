# Climate-Aware Battery-Efficient Dispatching for Multi-Drone Delivery Under Monsoon Flood and Network Outage: A Discrete-Event Simulation Study in Rural Bangladesh

**Author:** Tauhiduzzaman Nibir, Department of CSE, Patuakhali Science and Technology University (PSTU), Bangladesh

> **Out of date (26 December 2026).** The results, abstract and conclusions below use an earlier model and unsourced coordinates. Do not quote them; see [validated results](research/VALIDATED_RESULTS.md).

## Abstract
Rural coastal Bangladesh faces recurring monsoon floods that submerge roads and disrupt mobile networks, delaying delivery of medicine, food, and essential goods. This paper presents a climate-aware multi-drone delivery simulation for Dumki Upazila, Patuakhali, with a central hub at PSTU serving 10 delivery nodes. We propose BAPA, a battery-aware and payload-constrained dispatching policy that verifies round-trip energy feasibility under a weather-dependent climate multiplier before takeoff, and compare it against a first-come-first-served (FCFS) greedy baseline in a SimPy discrete-event simulation with Poisson demand, M/M/c charging queues, category priority, network-outage order batching, and per-node inventory with lateral transshipment and return-leg backhaul. Under flood conditions, BAPA with priority achieves 96.25% mission success versus 77.00% for FCFS (p=0.029), loses no drones versus 3.3, and delivers medicine with 100% success in 8.76 min versus 90.1% in 30.76 min. Lateral transshipment raises fulfilled orders from 40% to 100% during hub stockout with only +0.09 min extra delay, while BAPA keeps reserve violations at zero. Results suggest climate-aware, reserve-safe dispatching combined with inventory sharing can substantially improve drone relief reliability in flood-prone rural regions.

**Keywords:** drone delivery; discrete-event simulation; battery-aware dispatching; flood relief; lateral transshipment; Bangladesh

## 1. Introduction
Drone delivery is proven for medical logistics in Rwanda, where Zipline reduced blood delivery time and wastage [1]. However, most weather-aware UAV research focuses on cold climates or urban e-commerce, and flood-relief research largely assumes truck–drone collaboration. In Dumki, Patuakhali — a coastal area with high flood susceptibility — floods can remove both road access and mobile connectivity. This work asks: can a battery-efficient, weather-aware drone network deliver anything (medicine prioritised, then food, then general goods) reliably under monsoon flood and network outage?

Contributions: (1) BAPA reserve-aware dispatch under a climate multiplier; (2) flood scenario with 30-min outage batching and category priority; (3) lateral transshipment and return-leg backhaul with a battery safety guard; (4) paired-seed statistical evaluation on a real rural network.

## 2. Related Work
Temperature affects UAV state-of-charge more than wind in US delivery missions [2], and cold reduces battery capacity, risking failed returns [3]. Battery-constrained scheduling and recharge-station location have been optimised for urban delivery [4], while emergency multi-UAV scheduling often abstracts charging queues away. Flood truck–drone routing improves relief in China cases but depends on usable roads. Lateral transshipment is mature for cost reduction in supply chains [5], but rarely combined with drone energy and backhaul. Rechargeable-server queueing theory shows charging unavailability causes capacity loss. The gap is a system-level, drone-only, hot-humid monsoon/flood model with outage batching, priority, inventory sharing, and charging queues together.

## 3. System Model and Mathematical Formulation
The hub is PSTU Central Drone Command & Charging Hub (DEPOT-PSTU); 10 nodes include Dumki Upazila Health Complex, rural clinics, and union council posts. Distances use the Haversine formula.

Flight power depends on payload and climate:
P_flight(m) = (P_base + α·m) × κ_climate,
κ_climate = 1 + 0.015·max(0, T−28) + 0.030·v_headwind + rain_penalty.

Scenarios: Temperate κ=1.060, Extreme Heatwave (39°C) κ=1.405, Flood Relief (Monsoon Storm) κ=1.570.

BAPA dispatch condition (reserve-safe takeoff):
SoC ≥ SoC_trip + SoC_reserve,
where SoC_trip is predicted round-trip consumption under κ_climate and payload. FCFS dispatches the first idle drone without this check.

Charging is a c-server first-in, first-out queue: c bays, with charging time determined by each drone's remaining battery. Queue wait W_q grows when more drones need charging than there are bays.

Flood outage batching: orders arriving during network outage are released in 30-min batches,
t_batch = ceil(max(ε, t_raw)/30) × 30,
and dispatched by priority medicine > food > general.

Lateral transshipment: when hub stock is zero, the nearest donor node j* = argmin d(hub, j) supplies the item; backhaul reuses the empty return leg with minimum detour, subject to the BAPA reserve guard.

## 4. Methodology
SimPy discrete-event simulation; Poisson order arrivals; paired seeds (10 seeds: 42, 101, …, 909) so FCFS and BAPA face identical demand; paired t-test and Wilcoxon signed-rank tests; sensitivity sweeps over fleet size (2–8), charging bays (1–4), and arrival rate (2–12 orders/hr), reported as mean ± 95% CI. The system includes a Streamlit dashboard with cinematic radar, satellite map, benchmark, event logs, and viva/architecture views. 39 automated tests pass; benchmark CSV invariance is verified after each change.

## 5. Results
Benchmark: BAPA reduces reserve violations by 2.1 versus FCFS (p=1.77×10⁻⁷); return-leg failures also fall significantly.

Flood scenario (κ=1.570, 40 orders, 30-min batches): mission success 96.25±5.61% (BAPA+priority) vs 77.00±15.10% (FCFS), p=0.029; lost drones 0.00 vs 3.30; reserve violations 0.00 vs 7.30; medicine delivery 100% in 8.76±2.59 min vs 90.10% in 30.76±21.77 min. Priority gradient: medicine 8.76 min < food 16.50 min < general 33.31 min.

Transshipment (hub stock limited): fulfilled orders 40.00% (OFF) → 100.00% (ON), Wilcoxon p=0.002; extra delay only +0.09 min for BAPA; reserve violations BAPA 0.00 vs FCFS 2.00 — sharing is safe only with reserve-aware dispatch.

## 6. Discussion
Three lessons emerge. First, weather ignorance is dangerous: FCFS loses drones in flood because it dispatches without energy feasibility. Second, priority plus batching converts network outage from chaos into a manageable queue, protecting medicine delivery time. Third, inventory sharing is almost free when backhaul reuses empty return trips, but it must be guarded by battery reserve checks.

Limitations: simulation only, no flight-hardware validation; climate multiplier is modelled, not calibrated from local telemetry; demand and inventory parameters are scenario assumptions; no cost or regulatory analysis; single-hub geography. Future work: calibrate κ from real flight logs, multi-hub networks, LoRa mesh communication modelling, solar charging constraints, and reinforcement-learning dispatch comparison.

## 7. Conclusion
A climate-aware, battery-efficient drone network with reserve-safe dispatch, flood priority batching, and lateral transshipment can deliver essential goods reliably when roads and networks fail. For Dumki-like flood-prone rural regions, the combination — not any single component — is the contribution.

## References
[1] Nisingizwe et al., The Lancet Global Health, 2022. DOI:10.1016/S2214-109X(22)00048-1
[2] Roßberg, Dibbern & Werner, J. Aviation Technology and Engineering, 2025. DOI:10.7771/2159-6670.1311
[3] Kim, Lim & Cho, drone scheduling under battery/temperature uncertainty, 2018 preprint (verify venue).
[4] Teodoro & de Souza, J. Internet Services and Applications, 2026. DOI:10.5753/jisa.2026.7076
[5] Grahovac & Chakravarty, Management Science, 2001. DOI:10.1287/mnsc.47.4.579.9826
Full related-work notes with links and verification flags: drone-research-gap-2026-12-24.md
