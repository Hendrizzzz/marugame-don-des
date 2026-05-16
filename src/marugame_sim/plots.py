"""Figure generation for the evidence pipeline."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from .data_loader import ObservedData


SCENARIO_ORDER = [
    "baseline",
    "add_order_prep_capacity",
    "add_cashier_capacity",
    "reduce_order_prep_time_15pct",
    "peak_demand_plus_20pct",
]

SCENARIO_LABELS = {
    "baseline": "Baseline",
    "add_order_prep_capacity": "Add order/prep capacity",
    "add_cashier_capacity": "Add cashier capacity",
    "reduce_order_prep_time_15pct": "Reduce order/prep time 15%",
    "peak_demand_plus_20pct": "Peak demand +20%",
}

RESOURCE_LABELS = {
    "Order Prep": "Order/prep",
    "Toppings": "Toppings/add-ons",
    "Cashier": "Cashier",
}


def write_figures(observed: ObservedData, scenario_summary: pd.DataFrame, output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    paths = [
        _interarrival_distribution(observed, output_dir / "interarrival_distribution.png"),
        _service_time_distribution(observed, output_dir / "service_time_distribution.png"),
        _scenario_bar(
            scenario_summary,
            "avg_wait_seconds_mean",
            "Average Queue Waiting Time by Scenario",
            "Seconds",
            output_dir / "scenario_wait_time_comparison.png",
        ),
        _scenario_bar(
            scenario_summary,
            "throughput_per_hour_mean",
            "Throughput by Scenario",
            "Served customers per hour",
            output_dir / "scenario_throughput_comparison.png",
        ),
        _utilization_comparison(scenario_summary, output_dir / "utilization_comparison.png"),
    ]
    return paths


def _interarrival_distribution(observed: ObservedData, path: Path) -> Path:
    plt.figure(figsize=(9, 5))
    sns.histplot(observed.interarrival_seconds, bins=20, kde=False, color="#3366AA")
    plt.axvline(observed.metrics["interarrival_mean_seconds"], color="red", linestyle="--", label="Mean")
    plt.title("Observed Interarrival Time Distribution")
    plt.xlabel("Interarrival time (seconds)")
    plt.ylabel("Frequency")
    plt.legend()
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
    return path


def _service_time_distribution(observed: ObservedData, path: Path) -> Path:
    plt.figure(figsize=(9, 5))
    sns.histplot(observed.total_time_seconds, bins=16, kde=False, color="#228866")
    plt.axvline(observed.metrics["total_time_mean_seconds"], color="red", linestyle="--", label="Mean")
    plt.title("Observed Total Service-Line Time Distribution")
    plt.xlabel("Total time in system (seconds)")
    plt.ylabel("Frequency")
    plt.legend()
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
    return path


def _scenario_bar(
    summary: pd.DataFrame,
    metric: str,
    title: str,
    ylabel: str,
    path: Path,
) -> Path:
    core = summary[summary["scenario_group"] == "core"].copy()
    core["scenario"] = pd.Categorical(core["scenario"], categories=SCENARIO_ORDER, ordered=True)
    core = core.sort_values("scenario")
    scenario_key = core["scenario"].astype(str)
    core["scenario_label"] = scenario_key.map(SCENARIO_LABELS).fillna(scenario_key)
    plt.figure(figsize=(11, 5))
    x_positions = range(len(core))
    y_values = core[metric].astype(float).to_list()
    std_col = metric.replace("_mean", "_std")
    y_errors = core[std_col].astype(float).to_list() if std_col in core.columns else None
    plt.bar(x_positions, y_values, color="#4477AA")
    if y_errors is not None:
        plt.errorbar(x_positions, y_values, yerr=y_errors, fmt="none", color="#333333", capsize=4)
    plt.title(title)
    plt.xlabel("Scenario")
    plt.ylabel(ylabel)
    plt.xticks(list(x_positions), core["scenario_label"].to_list(), rotation=22, ha="right")
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
    return path


def _utilization_comparison(summary: pd.DataFrame, path: Path) -> Path:
    core = summary[summary["scenario_group"] == "core"].copy()
    core["scenario"] = pd.Categorical(core["scenario"], categories=SCENARIO_ORDER, ordered=True)
    core = core.sort_values("scenario")
    scenario_key = core["scenario"].astype(str)
    core["scenario_label"] = scenario_key.map(SCENARIO_LABELS).fillna(scenario_key)
    util_cols = [
        "order_prep_utilization_pct_mean",
        "toppings_utilization_pct_mean",
        "cashier_utilization_pct_mean",
    ]
    melted = core.melt(
        id_vars=["scenario_label"],
        value_vars=util_cols,
        var_name="resource",
        value_name="utilization_pct",
    )
    resource_labels = (
        melted["resource"]
        .str.replace("_utilization_pct_mean", "", regex=False)
        .str.replace("_", " ")
        .str.title()
        .map(RESOURCE_LABELS)
    )
    melted["resource"] = resource_labels.fillna(melted["resource"])
    plt.figure(figsize=(11, 5))
    sns.barplot(data=melted, x="scenario_label", y="utilization_pct", hue="resource")
    plt.title("Resource Utilization by Scenario")
    plt.xlabel("Scenario")
    plt.ylabel("Utilization (%)")
    plt.xticks(rotation=25, ha="right")
    plt.legend(title="Resource")
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
    return path
