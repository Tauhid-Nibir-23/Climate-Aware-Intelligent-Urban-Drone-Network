"""
Lateral Transshipment & Backhaul Experiment Runner (Part L)
Compares Transshipment OFF vs. Transshipment ON (nearest-node lateral fetch +
return-leg backhaul pickup) for both BatteryAwareDispatcher (BAPA) and FCFSDispatcher
under finite per-node initial stock (medicine, food, general).

Outputs saved in results/:
- transshipment.csv (40 paired rows: 10 seeds x 2 dispatchers x ON/OFF)
- transshipment_summary.csv (aggregated Mean ± 95% CI + ON vs. OFF paired significance)
"""
from __future__ import annotations
import copy
from pathlib import Path
import sys
from typing import Any, Dict, List
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.algorithms import BatteryAwareDispatcher, FCFSDispatcher
from src.config import WEATHER_SCENARIOS, DroneSpecs
from src.generator import generate_flood_relief_requests
from src.inventory import InventoryManager
from src.models import Drone
from src.network import DumkiNetwork
from src.simulation import DroneDeliverySimulation
from results.stats_utils import mean_and_ci95, paired_t_test, wilcoxon_signed_rank


SEEDS = [42, 101, 202, 303, 404, 505, 606, 707, 808, 909]

EXP_CFG = {
    "weather_key": "Moderate Summer",
    "fleet_size": 4,
    "charging_bays": 2,
    "num_requests": 30,
    "arrival_rate_per_hour": 6.0,
    "recharge_threshold_soc": 0.50,
    "max_duration_min": 480.0,
    "hub_initial_stock": {"medicine": 4, "food": 4, "general": 4},
    "node_initial_stock": {"medicine": 2, "food": 2, "general": 2},
    "hub_restock_threshold": 1,
    "unit_weight_kg": 1.0,
}

METRICS = [
    "fulfilled_order_pct",
    "mission_success_rate_pct",
    "total_energy_consumed_wh",
    "extra_energy_wh",
    "avg_delay_min",
    "extra_delay_min",
    "lateral_transshipments",
    "backhaul_pickups",
    "stockout_unfulfilled_orders",
    "failed_drones",
    "reserve_violations",
]


def _count_reserve_violations(events_log: List[Dict[str, Any]], min_reserve_soc: float = 0.20) -> int:
    violations = 0
    for ev in events_log:
        if ev["event_type"] in ("RETURNED_TO_DEPOT", "RETURN_FAILED", "MISSION_FAILED"):
            if ev["soc"] < min_reserve_soc - 1e-6:
                violations += 1
    return violations


def run_transshipment_experiments() -> tuple[pd.DataFrame, pd.DataFrame]:
    network = DumkiNetwork()
    specs = DroneSpecs()
    weather = WEATHER_SCENARIOS[EXP_CFG["weather_key"]]
    rows: List[Dict[str, Any]] = []

    dispatchers = [
        ("FCFS", FCFSDispatcher),
        ("BAPA", BatteryAwareDispatcher),
    ]

    for seed in SEEDS:
        base_requests = generate_flood_relief_requests(
            network=network,
            num_requests=EXP_CFG["num_requests"],
            arrival_rate_per_hour=EXP_CFG["arrival_rate_per_hour"],
            batch_interval_min=None,
            random_seed=seed,
        )

        for disp_label, dispatcher_cls in dispatchers:
            baseline_energy = 0.0
            baseline_delay = 0.0
            for transshipment_on in (False, True):
                inv = InventoryManager.from_network(
                    network=network,
                    hub_initial_stock=EXP_CFG["hub_initial_stock"],
                    node_initial_stock=EXP_CFG["node_initial_stock"],
                    enable_transshipment=transshipment_on,
                    hub_restock_threshold=EXP_CFG["hub_restock_threshold"],
                    unit_weight_kg=EXP_CFG["unit_weight_kg"],
                )
                fleet = [Drone(drone_id=f"DRONE-{i+1:02d}", specs=specs) for i in range(EXP_CFG["fleet_size"])]
                sim = DroneDeliverySimulation(
                    network=network,
                    drones=fleet,
                    requests=copy.deepcopy(base_requests),
                    dispatcher=dispatcher_cls(),
                    weather=weather,
                    num_charging_bays=EXP_CFG["charging_bays"],
                    recharge_threshold_soc=EXP_CFG["recharge_threshold_soc"],
                    prioritize_by_category=(disp_label == "BAPA"),
                    inventory_manager=inv,
                )
                sim.run(max_duration_min=EXP_CFG["max_duration_min"])
                metrics = sim.get_summary_metrics()
                reserve_violations = _count_reserve_violations(sim.events_log, specs.min_reserve_soc)

                if not transshipment_on:
                    baseline_energy = metrics["total_energy_consumed_wh"]
                    baseline_delay = metrics["avg_delivery_time_min"]

                extra_energy = round(metrics["total_energy_consumed_wh"] - baseline_energy, 2)
                extra_delay = round(metrics["avg_delivery_time_min"] - baseline_delay, 2)

                rows.append({
                    "seed": seed,
                    "dispatcher": disp_label,
                    "transshipment_mode": "ON" if transshipment_on else "OFF",
                    "transshipment_enabled": transshipment_on,
                    "weather_scenario": metrics["weather_scenario"],
                    "climate_multiplier": weather.climate_multiplier,
                    "total_orders": metrics["total_orders"],
                    "delivered_orders": metrics["delivered_orders"],
                    "fulfilled_order_pct": metrics["success_rate_pct"],
                    "completed_missions": metrics["completed_missions"],
                    "mission_success_rate_pct": metrics["mission_success_rate_pct"],
                    "stockout_unfulfilled_orders": len(sim.pending_orders),
                    "lateral_transshipments": inv.lateral_transshipments,
                    "backhaul_pickups": inv.backhaul_pickups,
                    "total_energy_consumed_wh": metrics["total_energy_consumed_wh"],
                    "extra_energy_wh": extra_energy,
                    "avg_delay_min": metrics["avg_delivery_time_min"],
                    "extra_delay_min": extra_delay,
                    "total_distance_km": metrics["total_distance_km"],
                    "total_charging_wait_min": metrics["total_charging_wait_min"],
                    "failed_drones": metrics["failed_drones"],
                    "reserve_violations": reserve_violations,
                })

    df_seed = pd.DataFrame(rows)

    summary_rows: List[Dict[str, Any]] = []
    for disp_label in ("FCFS", "BAPA"):
        sub = df_seed[df_seed["dispatcher"] == disp_label]
        off_df = sub[sub["transshipment_mode"] == "OFF"].sort_values("seed").reset_index(drop=True)
        on_df = sub[sub["transshipment_mode"] == "ON"].sort_values("seed").reset_index(drop=True)

        for metric in METRICS:
            s_off = mean_and_ci95(off_df[metric].tolist())
            s_on = mean_and_ci95(on_df[metric].tolist())
            t_res = paired_t_test(off_df[metric].tolist(), on_df[metric].tolist())
            w_res = wilcoxon_signed_rank(off_df[metric].tolist(), on_df[metric].tolist())
            summary_rows.append({
                "dispatcher": disp_label,
                "metric": metric,
                "n_seeds": len(SEEDS),
                "off_mean": round(s_off["mean"], 2),
                "off_ci95": round(s_off["ci95"], 2),
                "on_mean": round(s_on["mean"], 2),
                "on_ci95": round(s_on["ci95"], 2),
                "diff_on_minus_off": round(float(t_res["mean_diff"]), 3),
                "t_stat": round(float(t_res["t_stat"]), 3) if t_res["t_stat"] is not None else None,
                "t_p_value": t_res["p_value"],
                "wilcoxon_w": round(float(w_res["w_stat"]), 2) if w_res["w_stat"] is not None else None,
                "wilcoxon_p_value": w_res["p_value"],
            })

    df_summary = pd.DataFrame(summary_rows)
    return df_seed, df_summary


if __name__ == "__main__":
    results_dir = Path(__file__).resolve().parent
    results_dir.mkdir(parents=True, exist_ok=True)

    df_trans, df_summary = run_transshipment_experiments()
    trans_csv = results_dir / "transshipment.csv"
    summary_csv = results_dir / "transshipment_summary.csv"

    df_trans.to_csv(trans_csv, index=False)
    df_summary.to_csv(summary_csv, index=False)

    print(f"Saved {len(df_trans)} transshipment rows to {trans_csv}")
    print(f"Saved {len(df_summary)} summary rows to {summary_csv}")
    print(df_summary.to_string(index=False))
