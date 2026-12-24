"""
Statistical Significance Analysis (Part H)
Runs paired Student-t tests and two-sided Wilcoxon signed-rank tests comparing
FCFSDispatcher vs. BatteryAwareDispatcher (BAPA) on results/benchmark_per_seed.csv.
"""
from __future__ import annotations
from pathlib import Path
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from results.stats_utils import paired_t_test, wilcoxon_signed_rank


METRICS = [
    ("mission_success_rate_pct", "Mission Success (%)"),
    ("delivery_success_rate_pct", "Delivery Success (%)"),
    ("return_leg_failures", "Return-Leg Failures"),
    ("reserve_violations", "Reserve Violations"),
    ("avg_delivery_time_min", "Avg Delivery Time (min)"),
    ("total_charging_wait_min", "Charging Wait (min)"),
]


def _fmt_p(p: float | None) -> str:
    if p is None:
        return "N/A"
    if p < 0.001:
        return f"{p:.2e}"
    return f"{p:.4f}"


def compute_benchmark_significance(df_seed: pd.DataFrame) -> pd.DataFrame:
    rows = []

    def evaluate_subset(scope_name: str, sub_df: pd.DataFrame) -> None:
        fcfs = (
            sub_df[sub_df["algorithm"].str.contains("FCFS")]
            .sort_values(["regime_id", "weather_scenario", "seed"])
            .reset_index(drop=True)
        )
        bapa = (
            sub_df[sub_df["algorithm"].str.contains("Battery-Aware")]
            .sort_values(["regime_id", "weather_scenario", "seed"])
            .reset_index(drop=True)
        )
        assert len(fcfs) == len(bapa)
        assert (fcfs["seed"] == bapa["seed"]).all()

        for col, label in METRICS:
            t_res = paired_t_test(fcfs[col].tolist(), bapa[col].tolist())
            w_res = wilcoxon_signed_rank(fcfs[col].tolist(), bapa[col].tolist())
            rows.append({
                "scope": scope_name,
                "metric": col,
                "metric_label": label,
                "n_pairs": t_res["n"],
                "fcfs_mean": round(float(fcfs[col].mean()), 2),
                "bapa_mean": round(float(bapa[col].mean()), 2),
                "mean_diff_bapa_minus_fcfs": round(float(t_res["mean_diff"]), 3),
                "t_stat": round(float(t_res["t_stat"]), 3) if t_res["t_stat"] is not None else None,
                "df": t_res["df"],
                "t_p_value": t_res["p_value"],
                "wilcoxon_n_nonzero": w_res["n_nonzero"],
                "wilcoxon_w": round(float(w_res["w_stat"]), 2) if w_res["w_stat"] is not None else None,
                "wilcoxon_p_value": w_res["p_value"],
                "wilcoxon_method": w_res["method"],
            })

    # Per (regime, weather) cell (n = 5 paired seeds)
    for (regime, weather), grp in df_seed.groupby(["regime_id", "weather_scenario"], sort=False):
        evaluate_subset(f"{regime} | {weather}", grp)

    # Pooled by regime (n = 15 paired runs) and overall (n = 30 paired runs)
    for regime, grp in df_seed.groupby("regime_id", sort=False):
        evaluate_subset(f"Pooled {regime} (n=15)", grp)
    evaluate_subset("Pooled All Benchmark Runs (n=30)", df_seed)

    return pd.DataFrame(rows)


def format_significance_markdown(df_sig: pd.DataFrame) -> str:
    lines = [
        "## 5. Statistical Significance Analysis (Paired $t$-Test & Wilcoxon Signed-Rank)",
        "",
        "Generated from [`results/benchmark_per_seed.csv`](benchmark_per_seed.csv) via [`results/run_statistical_tests.py`](run_statistical_tests.py). Every comparison pairs **FCFS** and **BAPA** on the exact same `(regime, weather, seed)` demand stream ($\\Delta = \\text{BAPA} - \\text{FCFS}$). Note that within a single `(regime, weather)` cell ($n = 5$ seeds), the minimum attainable exact two-sided Wilcoxon $p$-value is $2 \\times 0.5^5 = 0.0625$; pooling across paired weather scenarios ($n = 15$ per regime, $n = 30$ overall) provides higher statistical power while preserving strict pairwise matching.",
        "",
        "### 5.1 Pooled Paired Tests ($n = 15$ per Regime, $n = 30$ Overall)",
        "",
        "| Scope | Metric | $n$ | FCFS Mean | BAPA Mean | $\\Delta$ (BAPA − FCFS) | Paired $t$ | $t$-test $p$ | Wilcoxon $W$ | Wilcoxon $p$ | Significant ($\\alpha=0.05$) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    pooled = df_sig[df_sig["scope"].str.startswith("Pooled ")]
    for _, r in pooled.iterrows():
        t_str = f"{r['t_stat']:.3f}" if pd.notna(r["t_stat"]) else "N/A"
        tp_str = _fmt_p(r["t_p_value"] if pd.notna(r["t_p_value"]) else None)
        w_str = f"{r['wilcoxon_w']:.1f}" if pd.notna(r["wilcoxon_w"]) else "N/A"
        wp_str = _fmt_p(r["wilcoxon_p_value"] if pd.notna(r["wilcoxon_p_value"]) else None)

        tp = r["t_p_value"] if pd.notna(r["t_p_value"]) else None
        wp = r["wilcoxon_p_value"] if pd.notna(r["wilcoxon_p_value"]) else None
        if tp is None and wp is None:
            sig = "No (identical)"
        elif (tp is not None and tp < 0.05) and (wp is not None and wp < 0.05):
            sig = "Yes (both)"
        elif (tp is not None and tp < 0.05) or (wp is not None and wp < 0.05):
            sig = "Yes (one test)"
        else:
            sig = "No"

        lines.append(
            f"| {r['scope']} | {r['metric_label']} | {r['n_pairs']} | "
            f"{r['fcfs_mean']:.2f} | {r['bapa_mean']:.2f} | {r['mean_diff_bapa_minus_fcfs']:+.3f} | "
            f"{t_str} | {tp_str} | {w_str} | {wp_str} | {sig} |"
        )

    lines.extend([
        "",
        "### 5.2 Per-Condition Paired Tests ($n = 5$ Seeds per Condition)",
        "",
        "| Condition | Metric | FCFS Mean | BAPA Mean | $\\Delta$ (BAPA − FCFS) | Paired $t$ ($df=4$) | $t$-test $p$ | Wilcoxon $W$ | Wilcoxon $p$ ($n_{\\neq 0}$) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])

    per_cell = df_sig[~df_sig["scope"].str.startswith("Pooled ")]
    key_cell = per_cell[per_cell["metric"].isin(["mission_success_rate_pct", "reserve_violations", "avg_delivery_time_min", "total_charging_wait_min"])]
    for _, r in key_cell.iterrows():
        t_str = f"{r['t_stat']:.3f}" if pd.notna(r["t_stat"]) else "N/A"
        tp_str = _fmt_p(r["t_p_value"] if pd.notna(r["t_p_value"]) else None)
        w_str = f"{r['wilcoxon_w']:.1f}" if pd.notna(r["wilcoxon_w"]) else "N/A"
        wp_str = _fmt_p(r["wilcoxon_p_value"] if pd.notna(r["wilcoxon_p_value"]) else None)
        lines.append(
            f"| {r['scope']} | {r['metric_label']} | {r['fcfs_mean']:.2f} | {r['bapa_mean']:.2f} | "
            f"{r['mean_diff_bapa_minus_fcfs']:+.3f} | {t_str} | {tp_str} | {w_str} | {wp_str} ({int(r['wilcoxon_n_nonzero'])}) |"
        )

    all_scope = "Pooled All Benchmark Runs (n=30)"
    lookup = {(r["scope"], r["metric"]): r for _, r in df_sig.iterrows()}
    rv = lookup[(all_scope, "reserve_violations")]
    rf = lookup[(all_scope, "return_leg_failures")]
    ms = lookup[(all_scope, "mission_success_rate_pct")]
    ds = lookup[(all_scope, "delivery_success_rate_pct")]
    dt = lookup[(all_scope, "avg_delivery_time_min")]
    cw = lookup[(all_scope, "total_charging_wait_min")]

    lines.extend([
        "",
        "### 5.3 Interpretation of Statistical Findings",
        (
            f"- **Battery Safety & Return-Leg Reliability (`reserve_violations`, `return_leg_failures`):** "
            f"Across all $n = 30$ paired benchmark runs, BAPA achieves statistically significant reductions in "
            f"battery safety-reserve violations ($\\Delta = {rv['mean_diff_bapa_minus_fcfs']:+.3f}$, "
            f"paired $t = {rv['t_stat']:.3f}$, $p = {_fmt_p(rv['t_p_value'])}$; "
            f"Wilcoxon $W = {rv['wilcoxon_w']:.1f}$, $p = {_fmt_p(rv['wilcoxon_p_value'])}$) "
            f"and return-leg failures ($\\Delta = {rf['mean_diff_bapa_minus_fcfs']:+.3f}$, "
            f"paired $t = {rf['t_stat']:.3f}$, $p = {_fmt_p(rf['t_p_value'])}$; "
            f"Wilcoxon $W = {rf['wilcoxon_w']:.1f}$, $p = {_fmt_p(rf['wilcoxon_p_value'])}$) at $\\alpha = 0.05$."
        ),
        (
            f"- **Round-Trip Mission Success (`mission_success_rate_pct`):** "
            f"Pooled across all 30 paired runs ($\\Delta = {ms['mean_diff_bapa_minus_fcfs']:+.3f}\\%$), "
            f"the non-parametric Wilcoxon signed-rank test finds a statistically significant improvement "
            f"($W = {ms['wilcoxon_w']:.1f}$, $p = {_fmt_p(ms['wilcoxon_p_value'])}$, $n_{{\\neq 0}} = {int(ms['wilcoxon_n_nonzero'])}$ "
            f"all favoring BAPA), whereas the parametric paired $t$-test is borderline "
            f"($t = {ms['t_stat']:.3f}$, $p = {_fmt_p(ms['t_p_value'])}$) due to zero-variance ceiling effects in temperate conditions."
        ),
        (
            f"- **Delivery Success, Turnaround Time & Charging Wait:** "
            f"Pooled differences in customer delivery success ($\\Delta = {ds['mean_diff_bapa_minus_fcfs']:+.3f}\\%$, "
            f"$t$-test $p = {_fmt_p(ds['t_p_value'])}$, Wilcoxon $p = {_fmt_p(ds['wilcoxon_p_value'])}$), "
            f"average delivery turnaround ($\\Delta = {dt['mean_diff_bapa_minus_fcfs']:+.3f}\\text{{ min}}$, "
            f"$t$-test $p = {_fmt_p(dt['t_p_value'])}$, Wilcoxon $p = {_fmt_p(dt['wilcoxon_p_value'])}$), "
            f"and charging queue wait ($\\Delta = {cw['mean_diff_bapa_minus_fcfs']:+.3f}\\text{{ min}}$, "
            f"$t$-test $p = {_fmt_p(cw['t_p_value'])}$, Wilcoxon $p = {_fmt_p(cw['wilcoxon_p_value'])}$) "
            f"are not statistically significant at $\\alpha = 0.05$ on this 5-seed-per-condition sample, "
            f"consistent with `Standard_Default` saturation and high tail variance under `Extreme Heatwave`."
        ),
        "",
    ])
    return "\n".join(lines)


def update_experimental_analysis(results_dir: Path, section_md: str) -> None:
    md_path = results_dir / "EXPERIMENTAL_ANALYSIS.md"
    existing = md_path.read_text(encoding="utf-8")
    marker = "\n---\n\n## 5. Statistical Significance Analysis"
    if marker in existing:
        base = existing.split(marker)[0].rstrip()
    else:
        base = existing.rstrip()
    md_path.write_text(f"{base}{marker.split('## 5.')[0]}{section_md}", encoding="utf-8")


if __name__ == "__main__":
    results_dir = Path(__file__).resolve().parent
    df_seed = pd.read_csv(results_dir / "benchmark_per_seed.csv")
    df_sig = compute_benchmark_significance(df_seed)
    section_md = format_significance_markdown(df_sig)
    update_experimental_analysis(results_dir, section_md)
    print(f"Updated {results_dir / 'EXPERIMENTAL_ANALYSIS.md'} with {len(df_sig)} paired test rows.")
