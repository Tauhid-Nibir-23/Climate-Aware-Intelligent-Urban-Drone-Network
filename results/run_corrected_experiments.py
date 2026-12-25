"""
Corrected experiments for the paper. Run from the repository root:

    python results/run_corrected_experiments.py            # 100 seeds
    python results/run_corrected_experiments.py --seeds 5  # quick check

Writes only to results/corrected/ and never touches archived results.
Every policy sees the same orders, wind direction and energy errors for a given seed.
"""
from __future__ import annotations
import argparse, copy, hashlib, json, math, platform, random, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.algorithms import BatteryAwareDispatcher, FCFSDispatcher
from src.config import DroneSpecs, WeatherScenario
from src.generator import generate_flood_relief_requests
from src.models import Drone
from src.network import DumkiNetwork
from src.physics import round_trip_energy_wh
from src.simulation import DroneDeliverySimulation
from results.stats_utils import mean_and_ci95, paired_t_test, wilcoxon_signed_rank

OUT = ROOT / "results" / "corrected"
FIRST_SEED = 1000   # disjoint from the seeds used while the engine was developed (42..909)
BASE = dict(wind=8.0, temp=30.0, rain=0.18, fleet=4, bays=2, orders=40, rate=8.0, batch=30.0,
            threshold=0.35, horizon=480.0, err=0.0)
CALM = WeatherScenario("Calm", 25.0, 0.0, "assumed by the climate-blind policy")
NET, SPECS = DumkiNetwork(), DroneSpecs()


class ClimateBlind(BatteryAwareDispatcher):
    """Same reserve check, but plans for calm weather."""
    def select_drone_for_request(self, request, fleet, network, weather):
        return super().select_drone_for_request(request, fleet, network, CALM)


POLICIES = {  # name: (dispatcher, category priority, recharge fix)
    "FCFS": (FCFSDispatcher, False, False),
    "FCFS+P": (FCFSDispatcher, True, False),
    "BAPA": (BatteryAwareDispatcher, False, False),
    "BAPA+P": (BatteryAwareDispatcher, True, False),
    "BAPA+R": (BatteryAwareDispatcher, False, True),
    "Blind+P+R": (ClimateBlind, True, True),
    "BAPA+P+R": (BatteryAwareDispatcher, True, True),
}
MAIN = ["FCFS+P", "Blind+P+R", "BAPA+P+R"]
EXPERIMENTS = {  # name: (parameter, values, policies)
    "A_ablation": ("wind", [8.0], list(POLICIES)),
    "B_recharge_threshold": ("threshold", [0.35, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0], MAIN),
    "C_wind": ("wind", [0.0, 2.0, 4.0, 6.0, 8.0, 10.0], MAIN),
    "D_fleet": ("fleet", [2, 3, 4, 6, 8], MAIN),
    "E_bays": ("bays", [1, 2, 3, 4], MAIN),
    "F_arrival_rate": ("rate", [4.0, 6.0, 8.0, 10.0, 12.0], MAIN),
    "G_energy_error": ("err", [0.0, 0.05, 0.1, 0.2, 0.3], MAIN),
    # Strongest simple alternative: recharge to 100% after every flight (threshold = 1.0)
    "H_wind_always_charge": ("wind", [0.0, 4.0, 6.0, 8.0, 9.0, 10.0], MAIN),
}
OVERRIDES = {"H_wind_always_charge": {"threshold": 1.0}}
METRICS = ["mission_success_pct", "delivered_pct", "on_time_pct", "med_delivered_pct", "med_on_time_pct",
           "med_time_min", "avg_time_min", "wh_per_delivery", "lost_drones", "reserve_violations", "charge_wait_min"]
TESTED = ["mission_success_pct", "med_on_time_pct", "med_time_min", "wh_per_delivery", "lost_drones", "reserve_violations"]


def run_one(job):
    exp, param, value, policy, seed = job
    c = {**BASE, **OVERRIDES.get(exp, {}), param: value}
    dispatcher, priority, fix = POLICIES[policy]
    weather = WeatherScenario("Flood", c["temp"], c["wind"], "", rain_penalty=c["rain"], wind_model="ground_speed",
                              wind_from_deg=random.Random(f"wind-{seed}").uniform(0, 360))
    reqs = generate_flood_relief_requests(NET, c["orders"], c["rate"], batch_interval_min=c["batch"], random_seed=seed)
    sim = DroneDeliverySimulation(NET, [Drone(f"D{i+1}", SPECS) for i in range(c["fleet"])], reqs, dispatcher(), weather,
                                  num_charging_bays=c["bays"], recharge_threshold_soc=c["threshold"],
                                  prioritize_by_category=priority, recharge_when_infeasible=fix,
                                  energy_error_sd=c["err"], energy_error_seed=seed)
    sim.run(c["horizon"])
    m = sim.get_summary_metrics()
    done = [r for r in reqs if r.status == "DELIVERED"]
    med = [r for r in reqs if r.category == "medicine"]; mdone = [r for r in med if r.status == "DELIVERED"]
    ok = lambda rs: sum(r.delivery_time_min <= r.urgency_deadline_min for r in rs)
    mean = lambda rs: sum(r.delivery_time_min - r.arrival_time_min for r in rs) / len(rs) if rs else math.nan
    pct = lambda a, b: 100.0 * a / b if b else math.nan
    usable = SPECS.battery_capacity_wh * (1 - SPECS.min_reserve_soc)
    return {"experiment": exp, "param": param, "value": value, "policy": policy, "seed": seed,
            "mission_success_pct": pct(len(sim.completed_missions), len(reqs)),
            "delivered_pct": pct(len(done), len(reqs)), "on_time_pct": pct(ok(done), len(reqs)),
            "med_delivered_pct": pct(len(mdone), len(med)), "med_on_time_pct": pct(ok(mdone), len(med)),
            "med_time_min": mean(mdone), "avg_time_min": mean(done),
            "wh_per_delivery": m["total_energy_consumed_wh"] / len(done) if done else math.nan,
            "lost_drones": m["failed_drones"],
            "reserve_violations": sum(e["event_type"] in ("RETURNED_TO_DEPOT", "RETURN_FAILED", "MISSION_FAILED")
                                      and e["soc"] < SPECS.min_reserve_soc - 1e-3 for e in sim.events_log),
            "charge_wait_min": m["total_charging_wait_min"],
            "orders_beyond_safe_range": sum(round_trip_energy_wh(NET, weather, SPECS, r.destination_node, r.package_weight_kg) > usable for r in reqs)}


ABLATION_PAIRS = [("FCFS", "FCFS+P"), ("FCFS+P", "BAPA+P"), ("BAPA", "BAPA+R"), ("BAPA+R", "BAPA+P+R"), ("BAPA+P", "BAPA+P+R"),
                  ("Blind+P+R", "BAPA+P+R"), ("FCFS+P", "BAPA+P+R")]


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); out = [1.0] * len(ps); running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i])); out[i] = running
    return out


def compare(df, pairs):
    """Paired tests; Holm correction over the whole family of tests per test type."""
    rows = []
    for a, b in pairs:
        for m in TESTED:
            j = pd.concat([df[df.policy == p].set_index("seed")[m] for p in (a, b)], axis=1, keys=["a", "b"]).dropna()
            d = j.b - j.a; t = paired_t_test(j.a.tolist(), j.b.tolist()); w = wilcoxon_signed_rank(j.a.tolist(), j.b.tolist())
            ci = mean_and_ci95(d.tolist())["ci95"]
            rows.append({"A": a, "B": b, "metric": m, "n": len(d), "diff_B_minus_A": round(d.mean(), 3), "ci95": round(ci, 3),
                         "cohen_dz": round(d.mean() / d.std(), 2) if d.std() > 0 else 0.0,
                         "t_p": t["p_value"] if t["p_value"] is not None else 1.0,
                         "wilcoxon_p": w["p_value"] if w["p_value"] is not None else 1.0})
    out = pd.DataFrame(rows)
    out["t_p_holm"], out["wilcoxon_p_holm"] = holm(out.t_p.tolist()), holm(out.wilcoxon_p.tolist())
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=100)
    seeds = list(range(FIRST_SEED, FIRST_SEED + ap.parse_args().seeds)); OUT.mkdir(exist_ok=True)
    jobs = [(e, p, v, pol, s) for e, (p, vs, pols) in EXPERIMENTS.items() for v in vs for pol in pols for s in seeds]
    with ProcessPoolExecutor() as ex:
        df = pd.DataFrame(ex.map(run_one, jobs, chunksize=50))
    df.to_csv(OUT / "per_seed.csv", index=False, lineterminator="\n")
    rows = []
    for key, g in df.groupby(["experiment", "param", "value", "policy"], sort=False):
        for m in METRICS + ["orders_beyond_safe_range"]:
            x = g[m].dropna(); s = mean_and_ci95(x.tolist())
            rows.append({**dict(zip(["experiment", "param", "value", "policy"], key)), "metric": m, "n": len(x),
                         "mean": round(s["mean"], 3), "sd": round(s["std"], 3), "ci95": round(s["ci95"], 3)})
    summary = pd.DataFrame(rows); summary.to_csv(OUT / "summary.csv", index=False, lineterminator="\n")
    h = [compare(df[(df.experiment == "H_wind_always_charge") & (df.value == v)], [("FCFS+P", "BAPA+P+R"), ("Blind+P+R", "BAPA+P+R")]).assign(wind=v)
         for v in (8.0, 9.0, 10.0)]
    pd.concat(h).to_csv(OUT / "always_charge_tests.csv", index=False, lineterminator="\n")
    compare(df[df.experiment == "A_ablation"], ABLATION_PAIRS).to_csv(OUT / "ablation_tests.csv", index=False, lineterminator="\n")
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    (OUT / "manifest.json").write_text(json.dumps({
        "git_commit": git("rev-parse", "HEAD"), "src_modified_since_commit": bool(git("status", "--porcelain", "src")),
        "python": platform.python_version(), "packages": {p: version(p) for p in ("simpy", "networkx", "pandas", "numpy")},
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "base_config": BASE, "overrides": OVERRIDES,
        "wind_direction": "uniform 0-360 deg, drawn once per seed", "seeds": [seeds[0], seeds[-1]], "runs": len(df),
        "sha256": {f: hashlib.sha256((OUT / f).read_bytes()).hexdigest() for f in ("per_seed.csv", "summary.csv", "ablation_tests.csv", "always_charge_tests.csv")},
    }, indent=2) + "\n")
    show = ["mission_success_pct", "med_on_time_pct", "med_time_min", "wh_per_delivery", "lost_drones", "reserve_violations", "orders_beyond_safe_range"]
    for e in EXPERIMENTS:
        t = summary[summary.experiment == e].pivot_table(index=["value", "policy"], columns="metric", values="mean", sort=False)[show]
        print(f"\n{e}\n{t.to_string()}")


if __name__ == "__main__":
    main()
