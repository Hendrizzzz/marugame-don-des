# Marugame Udon Service-Line Simulation

This repository contains the reproducibility materials for a CS323 Modeling and Simulation project on the Marugame Udon SM Baguio service line. The project uses a Python/SimPy discrete event simulation to evaluate how service-line changes may affect waiting time, total time in system, throughput, utilization, and reneging during a peak observation period.

## System Scope

The modeled process begins when a customer joins the visible service queue and ends when the customer completes payment and exits the service line.

```text
queue entry -> order/noodle preparation -> optional add-ons -> cashier/payment -> exit
```

The model does not include seating, dining time, table turnover, or post-payment movement.

## Data Interpretation

The raw time-study file is stored in `data/raw/`. The column labeled `Service Time (seconds)` is interpreted as total time in system, not as direct station processing time. It represents the elapsed time from queue entry to completion of the service line.

Observed data summary:

- 81 total observed customers
- 78 completed customer records in the CSV
- 3 manually counted reneging cases
- 3.70% observed reneging rate
- 377.32 seconds mean completed total time in system

Because station-level timestamps were not collected, station processing times are documented assumptions calibrated against observed whole-line behavior and tested through sensitivity analysis.

## Repository Structure

```text
data/raw/              raw time-study data
docs/                  model specification and data documentation
outputs/figures/       generated figures used for reporting
outputs/tables/        generated simulation summary tables
src/marugame_sim/      SimPy model and evidence-generation code
tests/                 smoke tests for the pipeline
```

Internal drafts, planning notes, paper revision files, and run-specific scratch outputs are intentionally excluded from the public repository.

## Setup

Install the required Python packages:

```bash
pip install -r requirements.txt
```

The last verified package versions are listed in `requirements-lock.txt`.

## Running the Simulation

From the repository root:

```bash
set PYTHONPATH=src
python -m marugame_sim.experiments
```

On PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m marugame_sim.experiments
```

The command regenerates:

- `outputs/tables/observed_data_summary.csv`
- `outputs/tables/baseline_validation.csv`
- `outputs/tables/replication_results.csv`
- `outputs/tables/scenario_summary.csv`
- `outputs/tables/sensitivity_summary.csv`
- `outputs/figures/interarrival_distribution.png`
- `outputs/figures/service_time_distribution.png`
- `outputs/figures/scenario_wait_time_comparison.png`
- `outputs/figures/scenario_throughput_comparison.png`
- `outputs/figures/utilization_comparison.png`

## Scenarios

The simulation currently evaluates:

1. Baseline configuration
2. Added order/noodle-preparation capacity
3. Added cashier capacity
4. 15% faster order/noodle-preparation processing
5. 20% higher peak demand
6. Sensitivity tests for assumed processing times and customer patience

Each scenario is run for 30 replications using fixed random seeds.

## Validation

The baseline model is compared against observed aggregate behavior:

- observed total customers versus simulated arrivals
- observed completed customers versus simulated served customers
- observed reneging rate versus simulated reneging rate
- observed mean total time in system versus simulated mean total time in system

The validation is intended to support scenario comparison. It is not a claim that the model exactly reproduces every station-level behavior in the restaurant.

## Tests

Run the smoke tests with:

```bash
set PYTHONPATH=src
pytest -q
```

On PowerShell:

```powershell
$env:PYTHONPATH = "src"
pytest -q
```

## Main Limitations

- The dataset covers one observed branch and one peak observation period.
- The 78 completed CSV rows do not include exact leaving times for reneged customers.
- Station-level service times were not directly measured.
- Staff counts by stage were modeled as assumptions.
- The model excludes dining, seating, and table turnover.

Results should therefore be interpreted as scenario estimates under documented assumptions, not exact operational predictions.
