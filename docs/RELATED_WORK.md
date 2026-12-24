# Related Work

## 1. Zipline Medical Drone Delivery

Nisingizwe et al. (2022) evaluated Zipline's autonomous blood-product drone network in Rwanda (*The Lancet Global Health*) and found that UAV delivery significantly reduced delivery times to rural health facilities compared with road transport. The centralized on-demand model cut blood-product expirations and wastage at health facilities by roughly 67% while allowing clinics to hold smaller local inventories without stockouts. Our simulation adapts this centralized hub-and-spoke emergency medical logistics model to Dumki Upazila and the PSTU campus (`DEPOT-PSTU`).

- Sources: [PubMed (PMID: 35303465)](https://pubmed.ncbi.nlm.nih.gov/35303465/) · [DOI: 10.1016/S2214-109X(22)00048-1](https://doi.org/10.1016/S2214-109X(22)00048-1)

## 2. Battery-Aware Drone Dispatch

Energy-constrained UAV delivery research models payload weight, wind conditions, and battery state-of-charge limits to verify mission feasibility and schedule recharging stops before mid-flight battery depletion. Representative formulations include wind-aware energy-constrained drone delivery in *IEEE Transactions on Intelligent Transportation Systems* (2021) and mission planning with autonomous recharging (arXiv:1703.10049). Following this principle, our `BatteryAwareDispatcher` (BAPA) computes loaded outbound plus empty return energy under the ambient climate multiplier ($\kappa_{\text{climate}}$) and enforces a 20% safety reserve before takeoff.

- Sources: [IEEE TITS DOI: 10.1109/TITS.2020.3044420](https://doi.org/10.1109/TITS.2020.3044420) ([arXiv:2012.08602](https://arxiv.org/abs/2012.08602)) · [arXiv:1703.10049](https://arxiv.org/abs/1703.10049)

## 3. $M/M/c$ Charging Queues & Rechargeable Servers

Classical multi-server $M/M/c$ queueing models analyze charging station congestion when arriving vehicles contend for $c$ finite charging slots and power limits (arXiv:1712.08747). Recent queueing theory extends this to systems with *rechargeable servers* (arXiv:2602.10628), where service units such as delivery drones periodically deplete battery energy and leave active service to recharge. Our SimPy discrete-event engine captures this depot contention directly using a $c$-capacity `simpy.Resource` FIFO charging queue triggered below `recharge_threshold_soc`.

- Sources: [arXiv:1712.08747](https://arxiv.org/abs/1712.08747) · [arXiv:2602.10628](https://arxiv.org/abs/2602.10628)
