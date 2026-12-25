"""
Validated experiments V1-V5. The analysis is fixed in docs/research/ANALYSIS_PLAN.md.

    python results/run_validated_experiments.py                      # seeds 2000-2099, sourced coordinates
    python results/run_validated_experiments.py --seed-start 1000 \\
        --nodes data/dumki_nodes.json --out /tmp/check               # check against the corrected runner

Refuses to write into a folder that already holds files, and refuses a coordinate file with
"pending" nodes unless --allow-pending is given. Every policy sees the same orders, wind
direction and energy errors for a given seed.
"""
from __future__ import annotations
import argparse, hashlib, json, math, platform, random, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.algorithms import BatteryAwareDispatcher, FCFSDispatcher
from src.config import WeatherScenario
from src.generator import generate_flood_relief_requests
from src.models import Drone
from src.network import DumkiNetwork
from src.physics import round_trip_energy_wh
from src.simulation import DroneDeliverySimulation
from results.run_corrected_experiments import BASE, SPECS, ClimateBlind, holm
from results.stats_utils import mean_and_ci95, paired_t_test, wilcoxon_signed_rank

NODES = ROOT / "data" / "dumki_nodes_verified.json"
RECHARGE = {"partial": 0.35, "full": 1.0}   # recharge_threshold_soc
NEAR_HUB_KM = 1.0
FAR = {"LOC-LEBUKHALI", "LOC-MURADIA", "LOC-PANGASHIA", "LOC-ANGARIA"}


class FirstFeasible(BatteryAwareDispatcher):
    """Same reserve check as BAPA, but takes the first drone that passes instead of the best fit."""
    def select_drone_for_request(self, request, fleet, network, weather):
        for drone in fleet:
            if super().select_drone_for_request(request, [drone], network, weather):
                return drone
        return None


POLICIES = {  # name: (dispatcher, category priority P, recharge_when_infeasible R)
    "FCFS": (FCFSDispatcher, False, False),
    "FCFS+P": (FCFSDispatcher, True, False),
    "BAPA+P": (BatteryAwareDispatcher, True, False),
    "Blind+P+R": (ClimateBlind, True, True),
    "BAPA+P+R": (BatteryAwareDispatcher, True, True),
    "FirstFeasible+P+R": (FirstFeasible, True, True),
}
MATCHED = ["FCFS+P", "BAPA+P"]


def conditions():
    """Yields (experiment, settings, policy); settings override BASE."""
    for recharge in RECHARGE:
        for wind in (0.0, 4.0, 6.0, 8.0, 9.0, 9.5, 10.0):
            for p in MATCHED:
                yield "V1_dispatch_x_recharge", {"wind": wind, "recharge": recharge}, p
    for p in POLICIES:
        yield "V2_ablation", {"wind": 8.0, "recharge": "partial"}, p
    for recharge in RECHARGE:
        for wind in (6.0, 8.0, 9.0, 10.0):
            for p in MATCHED:
                yield "V3_without_near_hub", {"wind": wind, "recharge": recharge}, p
    for wind in (8.0, 10.0):
        for err in (0.0, 0.1, 0.2, 0.3):
            for p in MATCHED:
                yield "V4_energy_error", {"wind": wind, "recharge": "full", "err": err}, p
    for rate in (4.0, 6.0, 8.0, 10.0, 12.0):
        for p in ("FCFS+P", "BAPA+P+R"):
            yield "V5_arrival_rate", {"wind": 8.0, "recharge": "partial", "rate": rate}, p


KEYS = ["experiment", "wind", "recharge", "rate", "err", "policy"]
METRICS = ["mission_success_pct", "mission_success_arrived_pct", "far_success_pct", "near_hub_success_pct",
           "outside_near_hub_success_pct", "campus_success_pct", "non_campus_success_pct",
           "med_delivered_pct", "med_on_time_pct", "med_time_min", "wh_per_delivery_drawn",
           "lost_drones", "reserve_violations", "orders_beyond_safe_range"]

# Primary family: 4 winds x 3 outcomes x 3 contrasts = 36 tests
PRIMARY_WINDS = [8.0, 9.0, 9.5, 10.0]
PRIMARY_METRICS = ["mission_success_pct", "far_success_pct", "lost_drones"]
EXPLORATORY_METRICS = ["mission_success_pct", "far_success_pct", "near_hub_success_pct", "med_delivered_pct",
                       "med_on_time_pct", "med_time_min", "wh_per_delivery_drawn", "lost_drones", "reserve_violations"]
ABLATION_PAIRS = [("FCFS", "FCFS+P"), ("FCFS+P", "BAPA+P"), ("BAPA+P", "BAPA+P+R"), ("Blind+P+R", "BAPA+P+R"),
                  ("FirstFeasible+P+R", "BAPA+P+R"), ("FCFS+P", "BAPA+P+R")]


@lru_cache(maxsize=None)
def load_network(nodes_file: str, without_near_hub: bool):
    """Returns (network, near-hub node ids). The reduced network exists in memory only."""
    net = DumkiNetwork(nodes_file=nodes_file)
    depot = net.get_depot_id()
    near = frozenset(n for n in net.delivery_nodes if net.get_distance_km(depot, n) <= NEAR_HUB_KM)
    if without_near_hub:
        for n in near:
            del net.delivery_nodes[n], net.all_nodes[n]
            net.graph.remove_node(n)
    return net, near


def run_one(job):
    exp, settings, policy, seed, nodes_file = job
    c = {**BASE, "recharge": "partial", **settings}
    net, near = load_network(nodes_file, exp == "V3_without_near_hub")
    dispatcher, priority, fix = POLICIES[policy]
    weather = WeatherScenario("Flood", c["temp"], c["wind"], "", rain_penalty=c["rain"], wind_model="ground_speed",
                              wind_from_deg=random.Random(f"wind-{seed}").uniform(0, 360))
    reqs = generate_flood_relief_requests(net, c["orders"], c["rate"], batch_interval_min=c["batch"], random_seed=seed)
    sim = DroneDeliverySimulation(net, [Drone(f"D{i+1}", SPECS) for i in range(c["fleet"])], reqs, dispatcher(), weather,
                                  num_charging_bays=c["bays"], recharge_threshold_soc=RECHARGE[c["recharge"]],
                                  prioritize_by_category=priority, recharge_when_infeasible=fix,
                                  energy_error_sd=c["err"], energy_error_seed=seed)
    sim.run(c["horizon"])

    def share(orders, good):
        orders = list(orders)
        return 100.0 * sum(map(good, orders)) / len(orders) if orders else math.nan

    completed = lambda r: r.mission_status == "COMPLETED"
    delivered = lambda r: r.status == "DELIVERED"
    # Deadline = ordering time + the allowance originally drawn at batch release
    on_time = lambda r: delivered(r) and (r.delivery_time_min - r.placed_time_min
                                          <= r.urgency_deadline_min - r.arrival_time_min)
    campus = lambda r: r.destination_node.startswith("LOC-PSTU-")
    med = [r for r in reqs if r.category == "medicine"]
    med_times = [r.delivery_time_min - r.placed_time_min for r in med if delivered(r)]
    n_delivered = sum(map(delivered, reqs))
    usable = SPECS.battery_capacity_wh * (1 - SPECS.min_reserve_soc)
    return {
        "experiment": exp, "wind": c["wind"], "recharge": c["recharge"], "rate": c["rate"], "err": c["err"],
        "policy": policy, "seed": seed,
        "mission_success_pct": share(reqs, completed),
        "mission_success_arrived_pct": share((r for r in reqs if r.arrival_time_min < c["horizon"]), completed),
        "far_success_pct": share((r for r in reqs if r.destination_node in FAR), completed),
        "near_hub_success_pct": share((r for r in reqs if r.destination_node in near), completed),
        "outside_near_hub_success_pct": share((r for r in reqs if r.destination_node not in near), completed),
        "campus_success_pct": share(filter(campus, reqs), completed),
        "non_campus_success_pct": share((r for r in reqs if not campus(r)), completed),
        "med_delivered_pct": share(med, delivered),
        "med_on_time_pct": share(med, on_time),
        "med_time_min": sum(med_times) / len(med_times) if med_times else math.nan,
        "wh_per_delivery_drawn": sum(d.total_energy_drawn_wh for d in sim.drones) / n_delivered if n_delivered else math.nan,
        "lost_drones": sim.get_summary_metrics()["failed_drones"],
        "reserve_violations": sum(e["event_type"] in ("RETURNED_TO_DEPOT", "RETURN_FAILED", "MISSION_FAILED")
                                  and e["soc"] < SPECS.min_reserve_soc - 1e-3 for e in sim.events_log),
        "orders_beyond_safe_range": sum(round_trip_energy_wh(net, weather, SPECS, r.destination_node, r.package_weight_kg) > usable
                                        for r in reqs),
    }


def test_row(diff: pd.Series) -> dict:
    """Paired tests of per-seed differences against zero."""
    d = diff.dropna().tolist()
    zero = [0.0] * len(d)
    t, w, s = paired_t_test(zero, d), wilcoxon_signed_rank(zero, d), mean_and_ci95(d)
    if t["p_value"] is not None:
        t_p, dz = t["p_value"], s["mean"] / s["std"]
    else:  # all differences equal: no evidence if zero, t-test undefined (limit p = 0) otherwise
        t_p, dz = (1.0, 0.0) if abs(s["mean"]) < 1e-12 else (0.0, math.copysign(math.inf, s["mean"]))
    return {"n": len(d), "mean_diff": s["mean"], "ci95_low": s["ci95_low"], "ci95_high": s["ci95_high"], "cohen_dz": dz,
            "t_p": t_p, "wilcoxon_p": 1.0 if w["p_value"] is None else w["p_value"]}


def add_holm(rows: list) -> pd.DataFrame:
    """Holm correction over all given rows, separately for each test type."""
    out = pd.DataFrame(rows)
    for col in ("t_p", "wilcoxon_p"):
        out[col + "_holm"] = holm(out[col].tolist())
    return out


def series(df, exp, policy, metric, **where):
    mask = (df.experiment == exp) & (df.policy == policy)
    for k, v in where.items():
        mask &= df[k] == v
    return df[mask].set_index("seed")[metric].sort_index()


def primary_tests(df) -> pd.DataFrame:
    rows = []
    for wind in PRIMARY_WINDS:
        for metric in PRIMARY_METRICS:
            gain = {r: series(df, "V1_dispatch_x_recharge", "BAPA+P", metric, wind=wind, recharge=r)
                    - series(df, "V1_dispatch_x_recharge", "FCFS+P", metric, wind=wind, recharge=r) for r in RECHARGE}
            for name, diff in (("BAPA+P - FCFS+P, partial recharge", gain["partial"]),
                               ("BAPA+P - FCFS+P, full recharge", gain["full"]),
                               ("interaction: partial minus full", gain["partial"] - gain["full"])):
                rows.append({"wind": wind, "metric": metric, "contrast": name, **test_row(diff)})
    assert len(rows) == 36
    return add_holm(rows)


def exploratory_tests(df) -> pd.DataFrame:
    """All other policy contrasts (B minus A). Holm within each experiment; exploratory only."""
    parts = []
    for exp, g in df.groupby("experiment", sort=False):
        pairs = {"V2_ablation": ABLATION_PAIRS, "V5_arrival_rate": [("FCFS+P", "BAPA+P+R")]}.get(exp, [("FCFS+P", "BAPA+P")])
        rows = []
        for (wind, recharge, rate, err), _ in g.groupby(["wind", "recharge", "rate", "err"], sort=False):
            where = dict(wind=wind, recharge=recharge, rate=rate, err=err)
            for a, b in pairs:
                for metric in EXPLORATORY_METRICS:
                    if exp.startswith("V1") and wind in PRIMARY_WINDS and metric in PRIMARY_METRICS:
                        continue  # already in the primary family
                    diff = series(df, exp, b, metric, **where) - series(df, exp, a, metric, **where)
                    if diff.count() >= 2:
                        rows.append({"experiment": exp, **where, "A": a, "B": b, "metric": metric, **test_row(diff)})
        parts.append(add_holm(rows))
    return pd.concat(parts, ignore_index=True)


def summarise(df) -> pd.DataFrame:
    rows = []
    for key, g in df.groupby(KEYS, sort=False):
        for m in METRICS:
            x = g[m].dropna().tolist()
            if x:
                s = mean_and_ci95(x)
                rows.append({**dict(zip(KEYS, key)), "metric": m, "n": len(x), "mean": s["mean"], "sd": s["std"], "ci95": s["ci95"]})
    return pd.DataFrame(rows)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed-start", type=int, default=2000)
    ap.add_argument("--seeds", type=int, default=100)
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "validated")
    ap.add_argument("--nodes", type=Path, default=NODES, help="coordinate file (default: %(default)s)")
    ap.add_argument("--allow-pending", action="store_true", help="permit unsourced coordinates; never for the confirmation run")
    args = ap.parse_args()
    if args.seeds < 2:
        ap.error("--seeds must be at least 2")
    if args.out.exists() and any(args.out.iterdir()):
        ap.error(f"{args.out} already contains files; results are never overwritten")
    nodes = json.loads(args.nodes.read_text(encoding="utf-8"))
    pending = [n["id"] for n in nodes["depots"] + nodes["delivery_nodes"] if n.get("status") == "pending"]
    if pending and not args.allow_pending:
        ap.error(f"coordinates still pending for {', '.join(pending)}")

    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    provenance = {  # captured before the run
        "git_commit": git("rev-parse", "HEAD"),
        "src_or_data_modified": bool(git("status", "--porcelain", "src", "data")),
        "runner_modified": bool(git("status", "--porcelain", "results/run_validated_experiments.py",
                                    "results/run_corrected_experiments.py", "results/stats_utils.py")),
    }
    seeds = range(args.seed_start, args.seed_start + args.seeds)
    nodes_file = str(args.nodes.resolve())
    jobs = [(e, s, p, seed, nodes_file) for e, s, p in conditions() for seed in seeds]
    with ProcessPoolExecutor() as ex:
        df = pd.DataFrame(ex.map(run_one, jobs, chunksize=50))

    args.out.mkdir(parents=True, exist_ok=True)
    outputs = {"per_seed.csv": df, "summary.csv": summarise(df), "primary_tests.csv": primary_tests(df),
               "exploratory_tests.csv": exploratory_tests(df)}
    for name, table in outputs.items():
        table.to_csv(args.out / name, index=False, lineterminator="\n")
    (args.out / "manifest.json").write_text(json.dumps({
        **provenance, "python": platform.python_version(),
        "packages": {p: version(p) for p in ("simpy", "networkx", "pandas", "numpy")},
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "base_config": BASE, "recharge_thresholds": RECHARGE, "conditions": len(jobs) // args.seeds, "runs": len(df),
        "wind_direction": "uniform 0-360 deg, drawn once per seed", "seeds": [seeds[0], seeds[-1]],
        "nodes_file": args.nodes.name, "nodes_sha256": sha256(args.nodes), "pending_nodes": pending,
        "near_hub_nodes": sorted(load_network(nodes_file, False)[1]), "far_nodes": sorted(FAR),
        "sha256": {name: sha256(args.out / name) for name in outputs},
    }, indent=2) + "\n", encoding="utf-8")
    print(f"{len(df)} runs written to {args.out}")


if __name__ == "__main__":
    main()
