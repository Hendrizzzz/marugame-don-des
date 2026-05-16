from pathlib import Path

import pandas as pd

from marugame_sim.config import REPLICATIONS, SCENARIOS
from marugame_sim.experiments import run_all


ROOT = Path(__file__).resolve().parents[1]


def test_observed_summary_core_metrics():
    summary = pd.read_csv(ROOT / "outputs" / "tables" / "observed_data_summary.csv")
    row = summary.iloc[0]
    assert int(row["completed_customer_rows"]) == 78
    assert int(row["total_observed_customers"]) == 81
    assert int(row["observed_reneged_customers"]) == 3
    assert round(float(row["observed_reneging_rate_pct"]), 2) == 3.70
    assert round(float(row["total_time_mean_seconds"]), 2) == 377.32


def test_required_output_files_exist_and_are_nonempty():
    required = [
        "observed_data_summary.csv",
        "replication_results.csv",
        "baseline_validation.csv",
        "scenario_summary.csv",
        "sensitivity_summary.csv",
    ]
    for name in required:
        path = ROOT / "outputs" / "tables" / name
        assert path.exists(), name
        assert path.stat().st_size > 0, name

    figures = [
        "interarrival_distribution.png",
        "service_time_distribution.png",
        "scenario_wait_time_comparison.png",
        "scenario_throughput_comparison.png",
        "utilization_comparison.png",
    ]
    for name in figures:
        path = ROOT / "outputs" / "figures" / name
        assert path.exists(), name
        assert path.stat().st_size > 0, name


def test_replication_results_have_required_columns_and_counts():
    replications = pd.read_csv(ROOT / "outputs" / "tables" / "replication_results.csv")
    required_columns = {
        "scenario",
        "replication",
        "seed",
        "arrivals",
        "served",
        "reneged",
        "reneging_rate_pct",
        "avg_wait_seconds",
        "avg_time_in_system_seconds",
        "throughput_per_hour",
        "avg_resource_utilization_pct",
    }
    assert required_columns.issubset(replications.columns)
    assert (replications.groupby("scenario")["replication"].nunique() >= 30).all()
    assert (replications[["order_prep_users_at_end", "toppings_users_at_end", "cashier_users_at_end"]] == 0).all().all()


def test_baseline_validation_is_calibrated_to_observed_time_and_reneging():
    validation = pd.read_csv(ROOT / "outputs" / "tables" / "baseline_validation.csv")
    by_metric = validation.set_index("metric")
    time_pct_diff = abs(float(by_metric.loc["mean_total_time_in_system_seconds", "pct_difference"]))
    renege_pct_diff = abs(float(by_metric.loc["reneging_rate_pct", "pct_difference"]))
    assert time_pct_diff < 5.0
    assert renege_pct_diff < 10.0


def test_pipeline_regenerates_outputs_with_common_random_arrivals(tmp_path):
    outputs = run_all(
        output_tables_dir=tmp_path / "tables",
        output_figures_dir=tmp_path / "figures",
        output_runs_dir=tmp_path / "runs",
        update_manifest=False,
    )
    for path in outputs.values():
        assert path.exists()
        assert path.stat().st_size > 0

    replications = pd.read_csv(outputs["replication_results"])
    enabled_scenarios = [scenario.name for scenario in SCENARIOS if scenario.enabled]
    assert set(replications["scenario"]) == set(enabled_scenarios)
    assert (replications.groupby("scenario")["replication"].nunique() == REPLICATIONS).all()

    non_peak_core = replications[
        (replications["scenario_group"] == "core")
        & (replications["scenario"] != "peak_demand_plus_20pct")
    ]
    assert (non_peak_core.groupby("replication")["arrivals"].nunique() == 1).all()
    assert (replications[["order_prep_users_at_end", "toppings_users_at_end", "cashier_users_at_end"]] == 0).all().all()
