# MODEL_SPEC.md

## Model Title

Mostly Whole-Process Discrete Event Simulation of Marugame Udon SM Baguio Service Line

## Purpose

The model estimates how Marugame Udon SM Baguio's peak-hour service line behaves under observed demand and tests practical changes that may reduce waiting time, reneging, and congestion.

The model is not a perfect digital twin. It is a course-level DES model based on observed customer-flow data and clearly stated assumptions.

## Simulation Type

Discrete Event Simulation using SimPy.

DES is appropriate because the system changes through events:

- customer arrival
- queue entry
- service start
- service completion
- optional add-on selection
- payment
- reneging
- exit

## System Boundary

The simulation starts when a customer joins the visible service queue.

The simulation ends when the customer completes payment and exits the service line.

Excluded from the model:

- entering the mall or restaurant area
- deciding whether to eat before joining the queue
- seating
- dining time
- table turnover
- post-payment behavior

## Observed Data

Raw data source:

`data/raw/Marugame_TimeStudy_2026-05-15_19_45-21_00 - Marugame_TimeStudy_2026-05-15.csv`

Observed facts:

- 81 total customers were observed.
- 78 customers completed the service process and appear in the CSV.
- 3 customers reneged.
- Reneged customers do not have recorded leaving times.
- CSV service time is total time from queue arrival to completion of the whole service line.
- CSV service time is not noodle-preparation-only time.

## Entity

Customer

Each customer may have attributes:

- customer_id
- arrival_time
- has_addons
- patience_time
- service_start_times
- service_end_times
- total_wait_time
- total_time_in_system
- outcome: served or reneged

## Resources

Default resources:

- order_prep_staff: 1
- toppings_area: 1
- cashier: 1

These values are modeling assumptions unless directly verified.

## Process Flow

Baseline customer flow:

customer joins queue
-> order/noodle preparation
-> optional toppings/add-ons
-> cashier/payment
-> exit service line

If the customer exceeds the patience threshold while waiting in a queue, the customer is counted as reneged. Customers are not modeled as abandoning service after they have already started active processing at a station.

## Stage-Time Logic

The CSV column labeled `Service Time (seconds)` is interpreted as total time in system, not direct station processing time.

It measures:

customer queue arrival -> completion/payment/exit from service line

This observed total includes waiting plus actual work at the service stages. Therefore, the model must not directly split the CSV total time into station processing times. Doing so would treat already-included waiting time as work time, and SimPy would add additional queue waiting on top.

Correct use:

- Use observed total time in system as a validation and calibration target.
- Define station processing times as explicit assumptions.
- Run the SimPy model.
- Compare simulated total time in system against the observed total time in system.
- Adjust assumptions only if the baseline is not behaviorally reasonable.

Default assumed mean processing times:

- order/noodle preparation: 49 seconds
- toppings/add-ons: 10 seconds
- cashier/payment: 25 seconds

Default service-time variation:

- station service times are sampled using simple triangular distributions around the assumed means
- each stage uses min = 55% of mean, mode = mean, and max = 145% of mean
- these processing-time values are calibrated assumptions, not direct observations

Default probability of toppings/add-ons:

- has_addons_probability: 0.70

These values are assumptions. They are not directly observed station-level measurements and must be tested using sensitivity analysis.

## Arrival Logic

Use empirical interarrival times from the CSV.

Rules:

- Drop the first `N/A` interarrival value.
- Sample interarrival times with replacement for stochastic simulation.
- Use the observed arrival span as the arrival-generation horizon; completion-tail time is reserved for system drain-down and validation.
- Run multiple replications using fixed seeds.
- Use common random streams across scenarios so capacity and processing-time comparisons see the same baseline demand pattern.
- For peak demand scenarios, use the same interarrival stream but scale interarrival times downward.

## Reneging Logic

Observed data includes 3 reneged customers, but their leaving times were not recorded.

Therefore, customer patience is an assumed parameter.

Default:

- patience_time_seconds: 1100

Calibration target:

- observed reneging rate: 3 / 81 = 3.70%

Sensitivity tests must include lower and higher patience values.

Suggested patience values:

- 600 seconds
- 1100 seconds
- 1800 seconds

## Balking Logic

Balking should not be claimed unless implemented.

Default v1 model:

- no balking

If implemented later, balking must be based on a stated queue-length threshold and reported separately from reneging.

## Scenarios

Minimum scenarios:

1. Baseline
   - order_prep_staff = 1
   - toppings_area = 1
   - cashier = 1
   - arrival multiplier = 1.00

2. Add order/prep capacity
   - order_prep_staff = 2
   - toppings_area = 1
   - cashier = 1

3. Add cashier capacity
   - order_prep_staff = 1
   - toppings_area = 1
   - cashier = 2

4. Reduce order/prep time
   - order/noodle preparation stage time reduced by 15%

5. Peak demand +20%
   - interarrival times multiplied by 0.80

6. Stage-split sensitivity
   - order/prep-heavy split
   - cashier-heavy split
   - balanced split

## Replications

Minimum:

- 30 replications per scenario

Each replication must record:

- scenario name
- replication number
- random seed
- simulation duration
- arrivals
- served
- reneged
- reneging rate
- average wait time
- average time in system
- throughput per hour
- resource utilization

## Metrics

Primary metrics:

- number of customers served
- number of customers reneged
- reneging rate
- average time in system
- average waiting time
- throughput per hour

Secondary metrics:

- wait time per stage
- queue length per stage
- maximum queue length
- resource utilization
- scenario improvement percentage

## Validation

Baseline simulation must be compared against observed data.

Validation table must include:

- observed total customers: 81
- observed completed customers: 78
- observed reneged customers: 3
- observed reneging rate: 3.70%
- observed mean completed total time in system
- simulated average arrivals
- simulated average served
- simulated average reneged
- simulated average reneging rate
- simulated average time in system

The model does not need to match perfectly, but large differences must be explained. The observed mean total time in system must be calculated from the raw CSV by code. The current raw CSV gives an average completed total time in system of approximately 377.32 seconds.

## Research Gap Framing

Do not claim restaurant DES is new.

Use this safer framing:

Previous studies have applied DES to restaurant and cafeteria queueing systems. However, service performance depends strongly on the layout, demand pattern, and operational behavior of a specific branch. Marugame Udon SM Baguio has a cafeteria-style service line where customers pass through order/noodle preparation, optional add-ons, and cashier payment in sequence. This project addresses the local operational gap by using observed peak-hour customer-flow data and simulation-based scenario testing to evaluate practical improvements.

## Limitations

State these clearly:

- Data comes from one observed branch.
- Main dataset contains 78 completed customers.
- Three reneged customers were counted but not timed.
- Station-level service times were not directly measured.
- Stage splits are assumptions.
- Results should be interpreted as scenario estimates, not exact predictions.
- The model excludes seating, dining, and table turnover.

## Required Output Files

Tables:

- `outputs/tables/observed_data_summary.csv`
- `outputs/tables/replication_results.csv`
- `outputs/tables/baseline_validation.csv`
- `outputs/tables/scenario_summary.csv`
- `outputs/tables/sensitivity_summary.csv`

Figures:

- `outputs/figures/interarrival_distribution.png`
- `outputs/figures/service_time_distribution.png`
- `outputs/figures/scenario_wait_time_comparison.png` using average queue waiting time, not total time in system
- `outputs/figures/scenario_throughput_comparison.png`
- `outputs/figures/utilization_comparison.png`

## Final Rule

The paper must be written from generated evidence.

No result should appear in the abstract, methodology, results, or conclusion unless it is supported by:

- raw data,
- runnable code output,
- or a clearly labeled assumption.
