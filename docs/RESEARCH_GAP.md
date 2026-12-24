# Research Gap Analysis — Climate-Aware Intelligent Urban Drone Network

**Project:** Tauhiduzzaman Nibir, PSTU CSE. Anything delivery (not only medicine), weather + battery efficiency, Dumki/Patuakhali, Bangladesh. BAPA battery-aware dispatch vs FCFS, SimPy discrete-event simulation, M/M/c charging queue, flood relief, lateral transshipment/backhaul.

**Verified project results used here (no others invented):**
- Flood: mission success 96.25% vs 77% (p=0.029), lost drones 0 vs 3.3, medicine 100% in 8.76 min vs 90.1% in 30.76 min.
- Transshipment: fulfilled orders 40% → 100%, extra delay +0.09 min, BAPA reserve violations 0 vs FCFS 2.0.
- Benchmark: reserve violations delta −2.1, p=1.77×10⁻⁷.

> Citation honesty: only sources found via web search on 2026-12-24 are listed. Items marked **[preprint/unverified]** must be checked on the publisher page before use in a paper. Synthetic-looking aggregator pages (e.g. Freederia) were deliberately excluded.

---

## 1. Weather / temperature / wind effect on UAV battery

### Roßberg, Dibbern & Werner (2025), *Journal of Aviation Technology and Engineering* 14(2), Article 9
- DOI: 10.7771/2159-6670.1311 — https://docs.lib.purdue.edu/cgi/viewcontent.cgi?article=1311&context=jate
- **What they did:** Model-based simulation of wind + ambient temperature effects on multirotor energy supply for delivery and facade-inspection missions in New York City, Miami, and Fairbanks (USA).
- **Finding:** Temperature impacts state-of-charge significantly more than wind; under least-favourable conditions (8 m/s wind, below 273.15 K) no mission was feasible in NYC/Fairbanks.
- **Limitation/gap:** Cold/temperate US locations; single-mission energy model, not fleet dispatching, charging queues, inventory, or flood operations. No hot-humid monsoon setting.

### Kim, Lim & Cho (2018 preprint, submitted to *Computers & Industrial Engineering*) **[preprint/unverified venue]**
- "Drone Flight Scheduling Under Uncertainty on Battery Duration and Air Temperature" — https://www.ie.uh.edu/sites/ie/files/faculty/glim/Drone%20Battery%20RO%202018%20small.pdf
- **What they did:** Regression of battery duration vs air temperature + robust optimisation of drone count/flight paths under uncertain battery duration.
- **Finding cited there:** Battery capacity falls below 20 °C, ~25% reduction at −10 °C; ignoring this risks drones failing to return.
- **Limitation/gap:** Cold-temperature focus, offline robust scheduling, no weather scenarios like heatwave/flood rain penalty, no priority categories, no inventory sharing.

### Optimal Cruise Speeds and Environmental Effects… (2026, Preprints.org) **[preprint, not peer-reviewed]**
- https://www.preprints.org/manuscript/202604.0751
- **What they did:** PX4-Gazebo simulation calibrated with DJI Matrice 100 telemetry; payload, cruise speed, wind, temperature, humidity.
- **Finding:** Headwinds increased energy up to 25%; combined cold–dry + headwind up to 53% for lightweight platforms; optimal cruise 8–10 m/s.
- **Limitation/gap:** Platform energy characterisation, not a delivery-network dispatch/inventory system; cold–dry emphasis.

**Gap summary (weather):** Literature proves weather matters, but mostly cold, wind, or generic urban settings. Hot-humid monsoon heat (39 °C), rain penalty, and flood operation in coastal Bangladesh are rarely the operating scenario, and weather is seldom coupled end-to-end with dispatch policy + charging queue + inventory in one DES.

## 2. Battery-aware drone dispatch / scheduling

### Teodoro & de Souza (2026), *Journal of Internet Services and Applications* 17:1
- DOI in article: 10.5753/jisa.2026.7076 — https://journals-sol.sbc.org.br/index.php/jisa/article/download/7076/4059
- **What they did:** Drone Delivery Location and Scheduling Problem with Recharging Stations (DDLSP-R): facility/recharge-station location, allocation, sequencing, time windows, lateness penalty, MIP + heuristic decomposition.
- **Limitation/gap:** Urban planning/scheduling optimisation; no flood/network-outage demand batching, no lateral inventory transshipment/backhaul, no rural Bangladesh case.

### Multi-UAV Emergency Scheduling Under Demand Accumulation and Payload-Dependent Energy (2026, MDPI *Mathematics* 14(21):3849 — venue from URL, verify before citing)
- https://www.mdpi.com/2227-7390/14/21/3849
- **What they did:** Energy-aware metaheuristic (EDBKA-LS-I), payload-dependent energy calibrated from public flight records, return-energy constraints.
- **Limitation/gap:** Authors themselves abstract battery inventory, charger capacity, and charging queues as fixed turnaround — exactly the resource contention Nibir models with an M/M/c charging queue. No inventory sharing.

### Scheduling battery-powered devices with recharge time constraints — Kumar, Nasiri, Paul & Gopalakrishnan (2026) **[verify venue; found via summary site]**
- https://weekinpapers.com/paper/2610.02447v1
- **What they did:** Complexity/approximation results for single-device scheduling with partial vs complete recharging.
- **Limitation/gap:** Offline deterministic theory, single device, no weather, no multi-drone fleet simulation, no humanitarian context.

**Gap summary (dispatch):** Strong optimisation/theory exists, but usually assumes connectivity, known demand, fixed turnaround or urban e-commerce. A transparent rule-based BAPA policy evaluated in DES against FCFS, with reserve-violation safety as the headline metric, is a different, explainable contribution — especially for a sessional/viva and low-resource deployment.

## 3. Medical / flood-relief drone delivery

### Nisingizwe et al. (2022), *The Lancet Global Health* 10(4): e564–e569
- DOI: 10.1016/S2214-109X(22)00048-1, PMID 35303465 — https://pubmed.ncbi.nlm.nih.gov/35303465/
- **What they did:** Retrospective study of Zipline blood delivery in Rwanda: 12,733 orders, 20 facilities, mean drone time 49.6 min, 79–98 min faster than road estimates, 67% fewer blood expirations at 12 months.
- **Limitation/gap:** Real-world evidence for blood only, centralised hub model, cost-effectiveness not addressed, no dispatch-policy comparison, no weather/battery modelling, no inventory transshipment between facilities, Rwanda not monsoon-flood Bangladesh.

### Truck–Drone Collaborative Delivery of Emergency Supplies Considering Demand Priority Under Flood Disasters (2026, MDPI *Sustainability* — verify authors/venue)
- https://www.mdpi.com/2071-1050/18/18/9419
- **What they did:** Demand-priority scoring (entropy-TOPSIS), bi-objective truck–drone routing, INSGA-II, case study Shangyou County flood, China, 15 demand nodes.
- **Limitation/gap:** Truck-dependent (roads partly usable), routing optimisation focus; no network-outage order batching, no battery-reserve dispatch comparison, no node inventory sharing/backhaul.

### Dong, Gao & Liu (2026), *Drones* (MDPI) — Path Optimization for Multi-Vehicle and Multi-UAV Collaborative Delivery in Flood Rescue
- https://mdpi-res.com/d_attachment/drones/drones-10-00322/article_deploy/drones-10-00322.pdf?version=1777030844
- **What they did:** MILP + heuristic, road feasibility, water-depth vehicle speeds, payload-dependent UAV energy, 2024 Guangdong flood, 135 demand points.
- **Limitation/gap:** Vehicle–UAV synchronisation assumes ground fleet; charging-queue and inventory-stockout dynamics are not the core; China flood case.

### Tang, Huo & Chen (2026), *Applied Sciences* 16:9557
- DOI: 10.3390/app16199557 — https://www.mdpi.com/2076-3417/16/19/9557
- **What they did:** Multi-stage truck–drone location-routing with flood-impact evolution, MPC + salp swarm, 2021 Zhengzhou flood case.
- **Limitation/gap:** Stage-wise routing/location; again truck-based, no outage batching, no lateral transshipment, no BAPA-vs-FCFS safety analysis.

### Ghelichi, Gentili & Mirchandani, *Journal of Humanitarian Logistics and Supply Chain Management* (DOI 10.1108/JHLSCM-04-2023-0036 — verify year/pages)
- https://www.emerald.com/insight/content/doi/10.1108/JHLSCM-04-2023-0036/full/pdf?title=a-simulation-based-performance-evaluation-model-for-decision-support-on-drone-location-and-delivery-scheduling
- **What they did:** Simulation-based performance evaluation for drone aid delivery: demand rates, failures, battery change/recharging, Central Florida case.
- **Limitation/gap:** Closest in spirit (DES decision support), but US hurricane-style context, no monsoon flood + network outage + inventory sharing combination, no Bangladesh rural network.

**Gap summary (relief):** Flood-drone papers are mostly truck–drone routing optimisation in China; medical-drone evidence is hub-and-spoke blood delivery. Drone-only relief when roads **and** mobile network fail, with orders arriving in outage batches and medicine/food/general priority, is under-modelled.

## 4. Lateral transshipment / inventory sharing

### Grahovac & Chakravarty (2001), *Management Science* 47(4): 579–594
- DOI: 10.1287/mnsc.47.4.579.9826 — https://ideas.repec.org/a/inm/ormnsc/v47y2001i4p579-594.html
- **What they did:** Classic model of sharing/lateral transshipment of expensive low-demand items from one central depot to retailers; one-for-one policies.
- **Finding:** Sharing/transshipment often, not always, reduces holding/shipping/waiting cost.
- **Limitation/gap:** Ground carriers, cost objective, no drone battery/backhaul energy, no disaster stockout urgency.

### Feng (2017), *Transportation Research Part E* 104: 17–35
- DOI: 10.1016/j.tre.2017.04.014 — https://pmc.ncbi.nlm.nih.gov/articles/PMC7147519/
- **What they did:** Warehouse capacity sharing via transshipment, nonlinear programming + genetic algorithm, fixed transshipment cost.
- **Limitation/gap:** Warehouse capacity/cost, not emergency fulfilment rate under flood, no vehicle energy reserve.

### Nakandala, Lau & Zhang (2017), *Industrial Management & Data Systems* 117(8): 1632–1649
- DOI: 10.1108/IMDS-08-2016-0325 — https://vlex.co.uk/vid/strategic-hybrid-lateral-transshipment-846727456
- **What they did:** Reactive + proactive hybrid lateral transshipment decision rules, simulation, cost-optimised wholesaler inventory.
- **Limitation/gap:** Commercial wholesalers, cost objective, no drone backhaul on return leg, no battery safety guard.

### Liao et al. (2020), *Sustainability* 12(12): 5081
- https://ideas.repec.Org/a/gam/jsusta/v12y2020i12p5081-d374835.html
- **What they did:** Lateral transshipment in decentralised systems during crises (COVID-19 framing), stochastic model, double-threshold policy.
- **Limitation/gap:** Pricing/decentralised incentives, not physical drone movement, energy, or charging queues.

**Gap summary (inventory):** Transshipment theory is mature for cost, but combining it with drone return-leg backhaul (empty return trip reused), nearest-donor fetch, and a battery-reserve safety guard — measured by fulfilled-order % during hub stockout — is not the standard formulation. Nibir's 40% → 100% fulfilled with only +0.09 min extra delay is the concrete claim.

## 5. Charging queue / rechargeable servers

### Fuentes-Quezada & Pender (2026), arXiv:2602.10628 **[preprint]**
- "Queues with Rechargeable Servers" — https://arxiv.org/html/2602.10628v1
- **What they did:** Erlang-S* queue: drones as servers that enter charging after service with probability p, return at rate γ, customer abandonment; fluid/diffusion limits.
- **Finding:** Server stochasticity causes systematic capacity loss vs fixed-server systems; staffing adjustment is regime-dependent.
- **Limitation/gap:** Analytical queueing theory; no weather-dependent energy, payload, inventory, flood priority, or geographic network simulation.

**Gap summary (charging):** Theory confirms charging unavailability matters. Nibir's contribution is operational: M/M/c charging bays inside a geographic DES where fleet size vs bay count can be sensitivity-tested for a real place (PSTU hub).

## 6. Bangladesh / Patuakhali context

### Rahman & Akter (2024), *Natural Hazards* 120 — coastal flood risk, Patuakhali
- https://ideas.repec.Org/a/spr/nathaz/v120y2024i15d10.1007_s11069-024-06752-5.html
- **What they did:** MCDA/AHP/GIS/remote-sensing flood risk assessment; Patuakhali highly susceptible due to geophysical location; high flood risk score 0.886.
- **Use for Nibir:** Justifies Dumki/Patuakhali as a meaningful case study, not an arbitrary map. It does not propose a delivery system — that is the opening.

---

## Research gap — synthesis

**What existing work already covers**
1. Weather (especially cold/wind) measurably changes UAV battery performance.
2. Battery-constrained dispatch/scheduling can be optimised; reserve-aware rules reduce failures.
3. Medical drones beat roads in Rwanda; flood truck–drone routing improves relief in China cases.
4. Lateral transshipment reduces stockout cost in supply chains.
5. Rechargeable-server queueing theory shows charging creates capacity loss.

**What is missing / weakly covered**
1. **Hot-humid monsoon + flood as the primary operating climate** — heatwave 39 °C, rain penalty, flood multiplier — rather than cold or generic urban weather.
2. **Network-outage demand**: orders cannot arrive continuously when mobile network fails; 30-min batching + medicine > food > general priority is rarely modelled together.
3. **Drone-only relief** when roads are submerged (no truck to synchronise with), in a rural delta setting.
4. **Inventory sharing + return-leg backhaul + battery-aware dispatch combined**: transshipment papers ignore drone energy; drone papers ignore node stockouts. The safety interaction matters — FCFS transshipment raised reserve violations to 2.0, BAPA kept 0.
5. **Rural Bangladesh geography**: PSTU hub, Dumki nodes, coastal flood risk — local context absent from the optimisation literature.
6. **Explainable rule-based policy with statistical validation** (paired seeds, p-values) instead of only metaheuristic objective improvement — important for adoption/viva defence.

## Why Nibir's project is special (contribution statement)

1. **Climate-aware dispatch, proven safer:** BAPA checks round-trip energy + reserve under weather multiplier before takeoff. Benchmark reserve violations fall by 2.1 (p=1.77×10⁻⁷).
2. **Flood relief that survives the scenario:** Under flood conditions BAPA+priority reaches 96.25% mission success vs 77% FCFS (p=0.029), loses 0 drones vs 3.3, and delivers medicine 100% in 8.76 min vs 90.1% in 30.76 min.
3. **Stockout solved by sharing, almost free:** Lateral transshipment + backhaul lifts fulfilled orders 40% → 100% with only +0.09 min extra delay, and BAPA keeps reserve violations at 0 while FCFS rises to 2.0 — sharing without sacrificing safety.
4. **System-level DES, not a single equation:** Poisson demand, payload, weather multiplier, M/M/c charging queue, priority, outage batching, and per-node inventory interact in one SimPy model with a cinematic radar/map dashboard for decision-makers.
5. **Place-based and human:** Dumki/Patuakhali flood reality — roads under water, mobile network down, medicine/food/general needs — turned into measurable engineering trade-offs. Anything delivery, with medicine prioritised when it matters most.

**Honest limits to state in paper/viva:** simulation only (no flight hardware validation), weather multiplier is a modelled penalty not calibrated from local flight telemetry, demand/inventory parameters are scenario assumptions, no cost/regulatory analysis yet, single-hub geography. Naming these limits strengthens, not weakens, the work.

## Suggested paper framing

Title: *Climate-Aware Battery-Efficient Dispatching for Multi-Drone Delivery Under Monsoon Flood and Network Outage: A Discrete-Event Simulation Study in Rural Bangladesh*

Contributions: (1) BAPA reserve-aware dispatch under weather multiplier; (2) flood scenario with outage batching + category priority; (3) lateral transshipment/backhaul with battery safety guard; (4) paired-seed statistical evaluation on a real rural network.
