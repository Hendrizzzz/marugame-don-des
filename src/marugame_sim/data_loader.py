"""Data loading and observed metric calculations."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import OBSERVED_RENEGED_CUSTOMERS, TOTAL_OBSERVED_CUSTOMERS


@dataclass(frozen=True)
class ObservedData:
    raw: pd.DataFrame
    completed: pd.DataFrame
    interarrival_seconds: list[float]
    total_time_seconds: list[float]
    metrics: dict[str, float]


def load_observed_data(path: Path) -> ObservedData:
    raw = pd.read_csv(path)
    required = [
        "Customer ID",
        "Arrival Time (ms)",
        "Completion Time (ms)",
        "Inter-Arrival Time (seconds)",
        "Service Time (seconds)",
    ]
    missing = [col for col in required if col not in raw.columns]
    if missing:
        raise ValueError(f"Missing required CSV columns: {missing}")

    completed = raw.copy()
    for col in ["Arrival Time (ms)", "Completion Time (ms)", "Service Time (seconds)"]:
        completed[col] = pd.to_numeric(completed[col], errors="raise")
    interarrival_raw = completed["Inter-Arrival Time (seconds)"]
    interarrival_numeric = pd.to_numeric(interarrival_raw, errors="coerce")
    invalid_interarrival = interarrival_raw.notna() & interarrival_numeric.isna()
    if invalid_interarrival.any():
        bad_rows = completed.loc[invalid_interarrival, "Customer ID"].astype(str).tolist()
        raise ValueError(f"Invalid interarrival values for customer rows: {bad_rows}")
    completed["Inter-Arrival Time (seconds)"] = interarrival_numeric

    interarrival = completed["Inter-Arrival Time (seconds)"].dropna().astype(float)
    total_time = completed["Service Time (seconds)"].astype(float)
    arrival_s = completed["Arrival Time (ms)"].astype(float) / 1000.0
    completion_s = completed["Completion Time (ms)"].astype(float) / 1000.0

    completed_rows = int(len(completed))
    observed_reneging_rate = OBSERVED_RENEGED_CUSTOMERS / TOTAL_OBSERVED_CUSTOMERS * 100.0
    first_arrival_s = float(arrival_s.iloc[0])
    last_arrival_s = float(arrival_s.iloc[-1])
    last_completion_s = float(completion_s.iloc[-1])
    arrival_span_s = last_arrival_s - first_arrival_s

    metrics = {
        "completed_customer_rows": completed_rows,
        "total_observed_customers": TOTAL_OBSERVED_CUSTOMERS,
        "observed_reneged_customers": OBSERVED_RENEGED_CUSTOMERS,
        "observed_reneging_rate_pct": observed_reneging_rate,
        "first_arrival_seconds": first_arrival_s,
        "last_arrival_seconds": last_arrival_s,
        "last_completion_seconds": last_completion_s,
        "arrival_span_seconds": arrival_span_s,
        "observation_duration_seconds": last_completion_s - first_arrival_s,
        "arrival_horizon_seconds": arrival_span_s,
        "interarrival_count": int(interarrival.count()),
        "interarrival_mean_seconds": float(interarrival.mean()),
        "interarrival_median_seconds": float(interarrival.median()),
        "interarrival_min_seconds": float(interarrival.min()),
        "interarrival_max_seconds": float(interarrival.max()),
        "interarrival_under_1s_count": int((interarrival < 1).sum()),
        "total_time_mean_seconds": float(total_time.mean()),
        "total_time_median_seconds": float(total_time.median()),
        "total_time_min_seconds": float(total_time.min()),
        "total_time_max_seconds": float(total_time.max()),
        "total_time_std_seconds": float(total_time.std(ddof=1)),
        "total_time_q25_seconds": float(total_time.quantile(0.25)),
        "total_time_q75_seconds": float(total_time.quantile(0.75)),
        "missing_reneged_arrival_adjustment_factor": completed_rows / TOTAL_OBSERVED_CUSTOMERS,
    }

    return ObservedData(
        raw=raw,
        completed=completed,
        interarrival_seconds=interarrival.astype(float).tolist(),
        total_time_seconds=total_time.astype(float).tolist(),
        metrics=metrics,
    )


def observed_summary_frame(data: ObservedData) -> pd.DataFrame:
    return pd.DataFrame([data.metrics])
