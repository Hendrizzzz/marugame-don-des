"""Analysis helpers for output tables."""

from __future__ import annotations

import pandas as pd

from .data_loader import ObservedData


def build_baseline_validation(observed: ObservedData, replication_results: pd.DataFrame) -> pd.DataFrame:
    baseline = replication_results[replication_results["scenario"] == "baseline"]
    if baseline.empty:
        raise ValueError("No baseline rows found in replication results")

    rows = [
        _validation_row(
            "total_customers_or_arrivals",
            observed.metrics["total_observed_customers"],
            baseline["arrivals"].mean(),
            "Observed total includes 3 manually counted reneged customers.",
        ),
        _validation_row(
            "completed_or_served_customers",
            observed.metrics["completed_customer_rows"],
            baseline["served"].mean(),
            "Completed CSV rows compared with simulated served customers.",
        ),
        _validation_row(
            "reneged_customers",
            observed.metrics["observed_reneged_customers"],
            baseline["reneged"].mean(),
            "Observed reneged customers were counted but not timed.",
        ),
        _validation_row(
            "reneging_rate_pct",
            observed.metrics["observed_reneging_rate_pct"],
            baseline["reneging_rate_pct"].mean(),
            "Customer patience is assumed, not directly measured.",
        ),
        _validation_row(
            "mean_total_time_in_system_seconds",
            observed.metrics["total_time_mean_seconds"],
            baseline["avg_time_in_system_seconds"].mean(),
            "CSV total time is used as validation target, not station service input.",
        ),
    ]
    return pd.DataFrame(rows)


def summarize_scenarios(replication_results: pd.DataFrame) -> pd.DataFrame:
    metrics = [
        "arrivals",
        "served",
        "reneged",
        "reneging_rate_pct",
        "avg_wait_seconds",
        "avg_time_in_system_seconds",
        "throughput_per_hour",
        "avg_resource_utilization_pct",
        "order_prep_utilization_pct",
        "toppings_utilization_pct",
        "cashier_utilization_pct",
        "order_prep_avg_wait_seconds",
        "toppings_avg_wait_seconds",
        "cashier_avg_wait_seconds",
    ]
    grouped = replication_results.groupby(["scenario", "scenario_group", "scenario_description"], dropna=False)
    rows = []
    for keys, group in grouped:
        row = {
            "scenario": keys[0],
            "scenario_group": keys[1],
            "scenario_description": keys[2],
            "replications": int(len(group)),
        }
        for metric in metrics:
            row[f"{metric}_mean"] = float(group[metric].mean())
            std = float(group[metric].std(ddof=1)) if len(group) > 1 else 0.0
            row[f"{metric}_std"] = std
            row[f"{metric}_ci95_half_width"] = 1.96 * std / (len(group) ** 0.5) if len(group) > 1 else 0.0
        rows.append(row)
    summary = pd.DataFrame(rows)
    baseline_time = summary.loc[
        summary["scenario"] == "baseline", "avg_time_in_system_seconds_mean"
    ]
    baseline_served = summary.loc[summary["scenario"] == "baseline", "served_mean"]
    if not baseline_time.empty:
        base_time = float(baseline_time.iloc[0])
        summary["time_in_system_change_vs_baseline_pct"] = (
            (summary["avg_time_in_system_seconds_mean"] - base_time) / base_time * 100.0
        )
    if not baseline_served.empty:
        base_served = float(baseline_served.iloc[0])
        summary["served_change_vs_baseline_pct"] = (
            (summary["served_mean"] - base_served) / base_served * 100.0
            if base_served
            else 0.0
        )
    return summary.sort_values(["scenario_group", "scenario"]).reset_index(drop=True)


def build_sensitivity_summary(scenario_summary: pd.DataFrame) -> pd.DataFrame:
    sensitivity = scenario_summary[scenario_summary["scenario_group"] == "sensitivity"].copy()
    if sensitivity.empty:
        return pd.DataFrame(
            columns=[
                "scenario",
                "assumption_tested",
                "served_mean",
                "reneging_rate_pct_mean",
                "avg_time_in_system_seconds_mean",
                "interpretation",
            ]
        )
    sensitivity["assumption_tested"] = sensitivity["scenario_description"]
    sensitivity["interpretation"] = sensitivity.apply(_interpret_sensitivity, axis=1)
    cols = [
        "scenario",
        "assumption_tested",
        "served_mean",
        "served_std",
        "reneging_rate_pct_mean",
        "reneging_rate_pct_std",
        "avg_time_in_system_seconds_mean",
        "avg_time_in_system_seconds_std",
        "interpretation",
    ]
    return sensitivity[cols].reset_index(drop=True)


def _validation_row(metric: str, observed: float, simulated: float, note: str) -> dict[str, float | str]:
    difference = simulated - observed
    pct_difference = difference / observed * 100.0 if observed else 0.0
    return {
        "metric": metric,
        "observed_value": observed,
        "simulated_baseline_mean": simulated,
        "difference": difference,
        "pct_difference": pct_difference,
        "note": note,
    }


def _interpret_sensitivity(row: pd.Series) -> str:
    if row["avg_time_in_system_seconds_mean"] > 0:
        return (
            "Shows how scenario results change when unobserved assumptions are varied; "
            "treat as robustness evidence, not direct observation."
        )
    return "No completed customers in this sensitivity run; assumption creates severe congestion."
