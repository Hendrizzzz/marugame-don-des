"""SimPy model for the Marugame Udon service line."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import random
from typing import Any

import simpy

from .config import OBSERVED_RENEGED_CUSTOMERS, Scenario, StageSpec, TOTAL_OBSERVED_CUSTOMERS
from .data_loader import ObservedData
from .distributions import sample_empirical_seconds, sample_triangular_seconds


STAGES = ("order_prep", "toppings", "cashier")


@dataclass
class SimulationState:
    arrivals: int = 0
    served: int = 0
    reneged: int = 0
    total_time_in_system: list[float] = field(default_factory=list)
    total_wait_time: list[float] = field(default_factory=list)
    stage_waits: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))
    stage_busy_time: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    stage_service_count: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    max_queue: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    last_event_time: float = 0.0


class MarugameServiceLine:
    def __init__(
        self,
        env: simpy.Environment,
        scenario: Scenario,
        state: SimulationState,
        service_rng: random.Random,
        addon_rng: random.Random,
    ) -> None:
        self.env = env
        self.scenario = scenario
        self.state = state
        self.service_rng = service_rng
        self.addon_rng = addon_rng
        self.resources = {
            stage: simpy.Resource(env, capacity=capacity)
            for stage, capacity in scenario.capacities.items()
        }

    def should_take_addons(self) -> bool:
        return self.addon_rng.random() < self.scenario.addon_probability

    def sample_service_time(self, stage: str) -> float:
        return sample_triangular_seconds(self.service_rng, self.scenario.stages[stage])

    def observe_queues(self) -> None:
        for stage, resource in self.resources.items():
            self.state.max_queue[stage] = max(self.state.max_queue[stage], len(resource.queue))

    def wait_for_resource(self, stage: str, arrival_time: float) -> Any:
        resource = self.resources[stage]
        queue_entry_time = self.env.now
        patience_left = self.scenario.patience_seconds - (self.env.now - arrival_time)
        if patience_left <= 0:
            return None, 0.0

        request = resource.request()
        self.observe_queues()
        result = yield request | self.env.timeout(patience_left)
        if request not in result:
            request.cancel()
            return None, self.env.now - queue_entry_time
        return request, self.env.now - queue_entry_time

    def process_customer(self, customer_id: int) -> Any:
        arrival_time = self.env.now
        total_wait = 0.0

        for stage in self.customer_stages():
            request, wait_time = yield self.env.process(self.wait_for_resource(stage, arrival_time))
            if request is None:
                self.state.reneged += 1
                self.state.last_event_time = max(self.state.last_event_time, self.env.now)
                return

            self.state.stage_waits[stage].append(wait_time)
            total_wait += wait_time

            service_time = self.sample_service_time(stage)
            self.state.stage_busy_time[stage] += service_time
            self.state.stage_service_count[stage] += 1
            try:
                yield self.env.timeout(service_time)
            finally:
                self.resources[stage].release(request)
            self.state.last_event_time = max(self.state.last_event_time, self.env.now)

        self.state.served += 1
        self.state.total_wait_time.append(total_wait)
        self.state.total_time_in_system.append(self.env.now - arrival_time)
        self.state.last_event_time = max(self.state.last_event_time, self.env.now)

    def customer_stages(self) -> list[str]:
        stages = ["order_prep"]
        if self.should_take_addons():
            stages.append("toppings")
        stages.append("cashier")
        return stages


def run_replication(
    scenario: Scenario,
    observed: ObservedData,
    *,
    replication: int,
    seed: int,
) -> dict[str, Any]:
    env = simpy.Environment()
    state = SimulationState()
    arrival_rng = random.Random(seed + 101)
    service_rng = random.Random(seed + 202)
    addon_rng = random.Random(seed + 303)

    model = MarugameServiceLine(env, scenario, state, service_rng, addon_rng)
    horizon = observed.metrics["arrival_horizon_seconds"]
    missing_reneged_adjustment = observed.metrics["missing_reneged_arrival_adjustment_factor"]
    interarrival_scale = missing_reneged_adjustment / scenario.demand_multiplier

    def arrival_generator() -> Any:
        state.arrivals += 1
        env.process(model.process_customer(state.arrivals))
        while True:
            interval = sample_empirical_seconds(
                arrival_rng,
                observed.interarrival_seconds,
                scale=interarrival_scale,
            )
            yield env.timeout(interval)
            if env.now > horizon:
                break
            state.arrivals += 1
            env.process(model.process_customer(state.arrivals))

    def queue_monitor() -> Any:
        while True:
            model.observe_queues()
            yield env.timeout(15.0)

    env.process(arrival_generator())
    env.process(queue_monitor())
    run_until = horizon + scenario.patience_seconds + 1800.0
    env.run(until=run_until)

    run_end = max(horizon, state.last_event_time)
    utilization = {}
    peak_load = {}
    for stage, capacity in scenario.capacities.items():
        busy = state.stage_busy_time[stage]
        utilization[stage] = (busy / (run_end * capacity) * 100.0) if run_end > 0 else 0.0
        peak_load[stage] = (busy / (horizon * capacity) * 100.0) if horizon > 0 else 0.0

    arrivals = state.arrivals
    served = state.served
    reneged = state.reneged
    total_waits = state.total_wait_time
    total_times = state.total_time_in_system
    throughput_per_hour = served / (horizon / 3600.0) if horizon > 0 else 0.0

    result: dict[str, Any] = {
        "scenario": scenario.name,
        "scenario_group": scenario.group,
        "scenario_description": scenario.description,
        "replication": replication,
        "seed": seed,
        "arrival_horizon_seconds": horizon,
        "run_end_seconds": run_end,
        "arrivals": arrivals,
        "served": served,
        "reneged": reneged,
        "reneging_rate_pct": reneged / arrivals * 100.0 if arrivals else 0.0,
        "avg_wait_seconds": _mean(total_waits),
        "avg_time_in_system_seconds": _mean(total_times),
        "throughput_per_hour": throughput_per_hour,
        "avg_resource_utilization_pct": _mean(list(utilization.values())),
        "observed_total_customers": TOTAL_OBSERVED_CUSTOMERS,
        "observed_completed_customers": TOTAL_OBSERVED_CUSTOMERS - OBSERVED_RENEGED_CUSTOMERS,
        "observed_reneged_customers": OBSERVED_RENEGED_CUSTOMERS,
        "observed_total_time_mean_seconds": observed.metrics["total_time_mean_seconds"],
    }

    for stage in STAGES:
        result[f"{stage}_capacity"] = scenario.capacities[stage]
        result[f"{stage}_mean_processing_seconds"] = scenario.stages[stage].mean_seconds
        result[f"{stage}_utilization_pct"] = utilization[stage]
        result[f"{stage}_peak_load_pct"] = peak_load[stage]
        result[f"{stage}_avg_wait_seconds"] = _mean(state.stage_waits[stage])
        result[f"{stage}_max_queue"] = state.max_queue[stage]
        result[f"{stage}_service_count"] = state.stage_service_count[stage]
        result[f"{stage}_users_at_end"] = len(model.resources[stage].users)

    return result


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0
