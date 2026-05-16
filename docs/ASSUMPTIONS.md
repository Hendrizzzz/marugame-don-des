# ASSUMPTIONS.md

## Purpose

This file records assumptions used by the SimPy model. These are not direct observations unless explicitly marked as observed.

The project must distinguish:

- observed data
- calculated metrics
- modeling assumptions
- simulation outputs
- paper claims

## Observed Facts

These are based on the raw CSV and group clarification:

- Observation date/time represented by the available CSV: May 15, 2026, 19:45-21:00.
- Customers were logged when they joined the visible service queue.
- Completion was logged when customers completed the whole service line.
- 81 total customers were observed.
- 78 customers completed service and appear in the CSV.
- 3 customers reneged.
- Reneged customers do not have recorded leaving times.
- The CSV `Service Time (seconds)` column is total time in system, not direct station processing time.

Calculated from the current raw CSV:

- completed customer rows: 78
- observed reneging rate: 3 / 81 = 3.70%
- mean interarrival time: 57.38 seconds
- median interarrival time: 2.60 seconds
- mean completed total time in system: 377.32 seconds
- median completed total time in system: 383.90 seconds
- minimum completed total time in system: 85.50 seconds
- maximum completed total time in system: 600.40 seconds

## System Boundary

The model starts when a customer joins the visible queue.

The model ends when the customer completes payment and exits the service line.

Excluded:

- pre-queue decision behavior
- seating
- dining
- table turnover
- post-payment movement

## Initial System Condition

Default assumption:

- The simulation starts with an empty modeled system.

Risk:

- If there was already a queue at the start of observation, the model may understate early congestion.

Required paper limitation:

- The initial queue state was not formally recorded.

## Service Stages

Modeled stages:

1. order/noodle preparation
2. optional toppings/add-ons
3. cashier/payment

Customers move through these stages in sequence.

## Station Processing Times

Station-level processing times were not directly measured.

The observed CSV total time in system must be used only for baseline validation/calibration.

Default assumed mean processing times:

| Stage | Assumed Mean | Source |
|---|---:|---|
| order/noodle preparation | 49 seconds | calibrated assumption |
| toppings/add-ons | 10 seconds | calibrated assumption |
| cashier/payment | 25 seconds | calibrated assumption |

Default distribution approach:

- Use triangular distributions around each assumed mean.
- Minimum = 55% of assumed mean.
- Mode = assumed mean.
- Maximum = 145% of assumed mean.
- Keep values positive.
- These values are calibrated against observed total time in system, not measured station times.

These assumptions must be tested through sensitivity analysis.

## Optional Toppings/Add-ons

Default assumption:

- 70% of customers pass through toppings/add-ons.
- 30% skip toppings/add-ons.

Source:

- modeling assumption, not directly observed in the CSV.

Sensitivity tests should include lower and higher add-on probabilities.

## Resource Counts

Default baseline assumptions:

| Resource | Count | Source |
|---|---:|---|
| order_prep_staff | 1 | assumption |
| toppings_area | 1 | assumption |
| cashier | 1 | assumption |

These are not formally recorded staff counts.

The paper must describe them as modeling assumptions.

## Reneging and Patience

Observed:

- 3 customers reneged.
- Their leaving times were not recorded.

Default modeling assumption:

- Customers may renege while waiting in queue.
- Customers do not renege while actively being served at a station.
- Default patience threshold: 1100 seconds.

Sensitivity tests:

- 600 seconds
- 1100 seconds
- 1800 seconds

Important limitation:

- Patience time is assumed because reneging leaving times were not measured.

## Balking

Default v1 assumption:

- Balking is not modeled.

Paper rule:

- Do not claim balking is included unless a queue-length-based balking mechanism is implemented and reported separately.

## Arrival Process

Default approach:

- Use empirical interarrival data from completed CSV rows.
- Drop the first `N/A` interarrival value.
- Generate arrivals only through the observed arrival span, then allow the system to drain.
- Use common random streams across scenarios for fair comparison.

Limitation:

- The 3 reneged customers are not represented as rows in the CSV, so completed-customer interarrivals may slightly understate total demand.
- The interarrival data shows burst/group behavior; a simple IID empirical sampler is a course-level approximation.

Alternative for stronger implementation:

- Replay the observed arrival schedule and add 3 manually counted reneged arrivals through documented assumptions.

## Validation Targets

Baseline simulation should be compared against:

- 81 total observed customers
- 78 completed customers
- 3 reneged customers
- 3.70% reneging rate
- 377.32 seconds mean completed total time in system

The model does not need to match perfectly, but large differences must be explained.

## Reporting Wording

Use careful wording:

- "The model estimates likely congestion points under stated assumptions."
- "The observed data supports total service-line time, not station-level timing."
- "Scenario results are simulation-based estimates, not exact operational predictions."

Avoid overstatement:

- "The noodle-preparation station was proven to be the bottleneck."
- "Station-level service times were measured."
- "Balking was modeled."
- "The simulation proves exact reductions."
