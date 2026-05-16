"""Configuration for the Marugame Udon SimPy model."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Marugame_TimeStudy_2026-05-15_19_45-21_00 - Marugame_TimeStudy_2026-05-15.csv"
OUTPUT_TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
OUTPUT_FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
OUTPUT_RUNS_DIR = PROJECT_ROOT / "outputs" / "runs"
RUN_MANIFEST_PATH = PROJECT_ROOT / "docs" / "RUN_MANIFEST.md"


TOTAL_OBSERVED_CUSTOMERS = 81
OBSERVED_RENEGED_CUSTOMERS = 3
REPLICATIONS = 30
BASE_SEED = 20260516


@dataclass(frozen=True)
class StageSpec:
    """Assumed station processing-time distribution.

    The means are not directly observed station timings. They are calibrated
    assumptions, with the observed total line time used for validation.
    """

    name: str
    mean_seconds: float
    min_factor: float = 0.55
    max_factor: float = 1.45

    @property
    def min_seconds(self) -> float:
        return max(1.0, self.mean_seconds * self.min_factor)

    @property
    def mode_seconds(self) -> float:
        return self.mean_seconds

    @property
    def max_seconds(self) -> float:
        return max(self.min_seconds, self.mean_seconds * self.max_factor)


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    group: str = "core"
    order_prep_capacity: int = 1
    toppings_capacity: int = 1
    cashier_capacity: int = 1
    order_prep: StageSpec = field(default_factory=lambda: StageSpec("order_prep", 49.0))
    toppings: StageSpec = field(default_factory=lambda: StageSpec("toppings", 10.0))
    cashier: StageSpec = field(default_factory=lambda: StageSpec("cashier", 25.0))
    addon_probability: float = 0.70
    patience_seconds: float = 900.0
    demand_multiplier: float = 1.0
    enabled: bool = True

    @property
    def capacities(self) -> dict[str, int]:
        return {
            "order_prep": self.order_prep_capacity,
            "toppings": self.toppings_capacity,
            "cashier": self.cashier_capacity,
        }

    @property
    def stages(self) -> dict[str, StageSpec]:
        return {
            "order_prep": self.order_prep,
            "toppings": self.toppings,
            "cashier": self.cashier,
        }


BASELINE = Scenario(
    name="baseline",
    description=(
        "Calibrated baseline using assumed station processing times and patience; observed "
        "total line time is used only for validation."
    ),
    patience_seconds=1100.0,
)


SCENARIOS: list[Scenario] = [
    BASELINE,
    replace(
        BASELINE,
        name="add_order_prep_capacity",
        description="Adds one effective order/noodle-preparation capacity unit.",
        order_prep_capacity=2,
    ),
    replace(
        BASELINE,
        name="add_cashier_capacity",
        description="Adds one effective cashier/payment capacity unit.",
        cashier_capacity=2,
    ),
    replace(
        BASELINE,
        name="reduce_order_prep_time_15pct",
        description="Reduces order/noodle-preparation processing time by 15%.",
        order_prep=StageSpec("order_prep", 49.0 * 0.85),
    ),
    replace(
        BASELINE,
        name="peak_demand_plus_20pct",
        description="Increases arrival rate by 20% through shorter interarrival times.",
        demand_multiplier=1.20,
    ),
    replace(
        BASELINE,
        name="sensitivity_processing_low",
        description="Sensitivity: all assumed station processing means reduced by 15%.",
        group="sensitivity",
        order_prep=StageSpec("order_prep", 49.0 * 0.85),
        toppings=StageSpec("toppings", 10.0 * 0.85),
        cashier=StageSpec("cashier", 25.0 * 0.85),
    ),
    replace(
        BASELINE,
        name="sensitivity_processing_high",
        description="Sensitivity: all assumed station processing means increased by 15%.",
        group="sensitivity",
        order_prep=StageSpec("order_prep", 49.0 * 1.15),
        toppings=StageSpec("toppings", 10.0 * 1.15),
        cashier=StageSpec("cashier", 25.0 * 1.15),
    ),
    replace(
        BASELINE,
        name="sensitivity_patience_600",
        description="Sensitivity: shorter customer patience threshold.",
        group="sensitivity",
        patience_seconds=600.0,
    ),
    replace(
        BASELINE,
        name="sensitivity_patience_1800",
        description="Sensitivity: longer customer patience threshold.",
        group="sensitivity",
        patience_seconds=1800.0,
    ),
    replace(
        BASELINE,
        name="sensitivity_cashier_heavy",
        description="Sensitivity: cashier/payment processing is assumed slower.",
        group="sensitivity",
        order_prep=StageSpec("order_prep", 49.0),
        toppings=StageSpec("toppings", 10.0),
        cashier=StageSpec("cashier", 40.0),
    ),
    replace(
        BASELINE,
        name="sensitivity_order_prep_heavy",
        description="Sensitivity: order/noodle-preparation processing is assumed slower.",
        group="sensitivity",
        order_prep=StageSpec("order_prep", 61.25),
        toppings=StageSpec("toppings", 10.0),
        cashier=StageSpec("cashier", 25.0),
    ),
]
