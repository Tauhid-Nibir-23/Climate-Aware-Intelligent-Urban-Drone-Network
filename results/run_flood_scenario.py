"""
Flood Relief Scenario Experiment Runner (Part K)
Compares Baseline FCFS (arrival-order, no battery awareness) vs. Proposed BAPA
(priority-ordered: medicine > food > general + round-trip battery awareness)
under severe flood weather ("Flood Relief (Monsoon Storm)", 1.570x multiplier)
and 30-minute network-outage batch arrivals.

Outputs saved in results/:
- flood_scenario.csv (20 paired per-seed rows across 10 seeds)
- flood_scenario_summary.csv (aggregated Mean, SD, 95% CI, and paired significance)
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
from src.models import Drone
from src.network import DumkiNetwork
from src.simulation import DroneDeliverySimulation
from results.stats_utils import mean_and_ci95, paired_t_test, wilcoxon_signed_rank


SEEDS = [42, 101, 202, 303, 404, 505, 606, 707, 808, 909]

FLOOD_CFG = {
    "weather_key": "Flood Relief (Monsoon Storm)",
    "fleet_size": 4,
    "charging_bays": 2,
    "num_requests": 40,
    "arrival_rate_per_hour": 8.0,
    "batch_interval_min": 30.0,
    "recharge_threshold_soc": 0.35,
    "max_duration_min": 480.0,
}

SUMMARY_METRICS = [
    "delivery_success_rate_pct",
    "mission_success_rate_pct",
    "failed_drones",
    "return_leg_failures",
    "reserve_violations",
    "avg_delivery_time_min",
    "medicine_delivery_rate_pct",
    "medicine_avg_time_min",
    "food_avg_time_min",
    "general_avg_time_min",
    "total_charging_wait_min",
    "total_energy_consumed_wh",
]


def _count_reserve_violations(events_log: List[Dict[str, Any]], min_reserve_soc: float = 0.20) -> int:
    violations = 0
    for ev in events_log:
        if ev["event_type"] in ("RETURNED_TO_DEPOT", "RETURN_FAILED", "MISSION_FAILED"):
            if ev["soc"] < min_reserve_soc - 1e-6:
                violations += 1
    return violations


def _category_stats(requests: List[Any], category: str) -> tuple[int, int, float, float]:
    cat_reqs = [r for r in requests if r.category == category]
    total = len(cat_reqs)
    delivered = [r for r in cat_reqs if r.status == "DELIVERED" and r.delivery_time_min is not None]
    rate = (len(delivered) / total * 100.0) if total > 0 else 0.0
    avg_time = (
        sum(r.delivery_time_min - r.arrival_time_min for r in delivered) / len(delivered)
        if delivered else 0.0
    )
    return total, len(delivered), round(rate, 2), round(avg_time, 2)


def run_flood_experiments() -> tuple[pd.DataFrame, pd.DataFrame]:
    network = DumkiNetwork()
    specs = DroneSpecs()
    weather = WEATHER_SCENARIOS[FLOOD_CFG["weather_key"]]
    rows: List[Dict[str, Any]] = []

    policies = [
        ("Baseline (FCFS + Greedy)", FCFSDispatcher, False),
        ("Proposed (BAPA + Priority)", BatteryAwareDispatcher, True),
    ]

    for seed in SEEDS:
        base_requests = generate_flood_relief_requests(
            network=network,
            num_requests=FLOOD_CFG["num_requests"],
            arrival_rate_per_hour=FLOOD_CFG["arrival_rate_per_hour"],
            batch_interval_min=FLOOD_CFG["batch_interval_min"],
            random_seed=seed,
        )

        for policy_label, dispatcher_cls, prioritize in policies:
            reqs = copy.deepcopy(base_requests)
            fleet = [Drone(drone_id=f"DRONE-{i+1:02d}", specs=specs) for i in range(FLOOD_CFG["fleet_size"])]
            sim = DroneDeliverySimulation(
                network=network,
                drones=fleet,
                requests=reqs,
                dispatcher=dispatcher_cls(),
                weather=weather,
                num_charging_bays=FLOOD_CFG["charging_bays"],
                recharge_threshold_soc=FLOOD_CFG["recharge_threshold_soc"],
                prioritize_by_category=prioritize,
            )
            sim.run(max_duration_min=FLOOD_CFG["max_duration_min"])
            metrics = sim.get_summary_metrics()
            reserve_violations = _count_reserve_violations(sim.events_log, specs.min_reserve_soc)

            med_total, med_deliv, med_rate, med_time = _category_stats(reqs, "medicine")
            food_total, food_deliv, food_rate, food_time = _category_stats(reqs, "food")
            gen_total, gen_deliv, gen_rate, gen_time = _category_stats(reqs, "general")

            rows.append({
                "scenario": "Flood_Relief",
                "weather_scenario": metrics["weather_scenario"],
                "climate_multiplier": weather.climate_multiplier,
                "batch_interval_min": FLOOD_CFG["batch_interval_min"],
                "fleet_size": FLOOD_CFG["fleet_size"],
                "charging_bays": FLOOD_CFG["charging_bays"],
                "seed": seed,
                "algorithm": policy_label,
                "priority_enabled": prioritize,
                "total_orders": metrics["total_orders"],
                "delivered_orders": metrics["delivered_orders"],
                "failed_orders": metrics["failed_orders"],
                "completed_missions": metrics["completed_missions"],
                "failed_missions": metrics["failed_missions"],
                "return_leg_failures": metrics["return_leg_failures"],
                "failed_drones": metrics["failed_drones"],
                "reserve_violations": reserve_violations,
                "delivery_success_rate_pct": metrics["success_rate_pct"],
                "mission_success_rate_pct": metrics["mission_success_rate_pct"],
                "avg_delivery_time_min": metrics["avg_delivery_time_min"],
                "medicine_orders": med_total,
                "medicine_delivered": med_deliv,
                "medicine_delivery_rate_pct": med_rate,
                "medicine_avg_time_min": med_time,
                "food_orders": food_total,
                "food_delivered": food_deliv,
                "food_delivery_rate_pct": food_rate,
                "food_avg_time_min": food_time,
                "general_orders": gen_total,
                "general_delivered": gen_deliv,
                "general_delivery_rate_pct": gen_rate,
                "general_avg_time_min": gen_time,
                "total_charging_wait_min": metrics["total_charging_wait_min"],
                "total_energy_consumed_wh": metrics["total_energy_consumed_wh"],
                "total_distance_km": metrics["total_distance_km"],
                "drone_utilization_pct": metrics["drone_utilization_pct"],
            })

    df_seed = pd.DataFrame(rows)

    summary_rows: List[Dict[str, Any]] = []
    fcfs_df = df_seed[df_seed["algorithm"].str.contains("FCFS")].sort_values("seed").reset_index(drop=True)
    bapa_df = df_seed[df_seed["algorithm"].str.contains("BAPA")].sort_values("seed").reset_index(drop=True)

    for metric in SUMMARY_METRICS:
        s_fcfs = mean_and_ci95(fcfs_df[metric].tolist())
        s_bapa = mean_and_ci95(bapa_df[metric].tolist())
        t_res = paired_t_test(fcfs_df[metric].tolist(), bapa_df[metric].tolist())
        w_res = wilcoxon_signed_rank(fcfs_df[metric].tolist(), bapa_df[metric].tolist())
        summary_rows.append({
            "metric": metric,
            "n_seeds": len(SEEDS),
            "fcfs_mean": round(s_fcfs["mean"], 2),
            "fcfs_std": round(s_fcfs["std"], 2),
            "fcfs_ci95": round(s_fcfs["ci95"], 2),
            "bapa_mean": round(s_bapa["mean"], 2),
            "bapa_std": round(s_bapa["std"], 2),
            "bapa_ci95": round(s_bapa["ci95"], 2),
            "mean_diff_bapa_minus_fcfs": round(float(t_res["mean_diff"]), 3),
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

    df_flood, df_summary = run_flood_experiments()
    flood_csv = results_dir / "flood_scenario.csv"
    summary_csv = results_dir / "flood_scenario_summary.csv"

    df_flood.to_csv(flood_csv, index=False)
    df_summary.to_csv(summary_csv, index=False)

    print(f"Saved {len(df_flood)} flood scenario rows to {flood_csv}")
    print(f"Saved {len(df_summary)} summary rows to {summary_csv}")
    print(df_summary.to_string(index=False))
