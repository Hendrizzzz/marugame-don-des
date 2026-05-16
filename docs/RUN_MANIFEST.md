# Run Manifest

This manifest records the reproducible simulation run represented by the top-level files in `outputs/tables/` and `outputs/figures/`.

## Current Public Output Set

Command:

```bash
python -m marugame_sim.experiments
```

Configuration:

- simulation type: discrete event simulation
- package: SimPy
- replications: 30 per scenario
- base seed: 20260516
- input data: `data/raw/Marugame_TimeStudy_2026-05-15_19_45-21_00 - Marugame_TimeStudy_2026-05-15.csv`
- service-time interpretation: observed CSV service time is total time in system, not station processing time

## Generated Tables

- `outputs/tables/observed_data_summary.csv`
- `outputs/tables/baseline_validation.csv`
- `outputs/tables/replication_results.csv`
- `outputs/tables/scenario_summary.csv`
- `outputs/tables/sensitivity_summary.csv`

## Generated Figures

- `outputs/figures/interarrival_distribution.png`
- `outputs/figures/service_time_distribution.png`
- `outputs/figures/scenario_wait_time_comparison.png`
- `outputs/figures/scenario_throughput_comparison.png`
- `outputs/figures/utilization_comparison.png`

## Scenario Set

- baseline
- added order/noodle-preparation capacity
- added cashier capacity
- 15% reduction in order/noodle-preparation processing time
- 20% higher peak demand
- sensitivity cases for assumed processing times and customer patience

## Reproducibility Note

Run-specific timestamped folders are generated locally under `outputs/runs/`, but these are excluded from the public repository to keep the submission compact. The top-level output tables and figures are the public evidence set.
