# DATA_DICTIONARY.md

## Raw Data File

`data/raw/Marugame_TimeStudy_2026-05-15_19_45-21_00 - Marugame_TimeStudy_2026-05-15.csv`

## Dataset Meaning

The CSV contains completed customer records from the Marugame Udon time-study timer app.

The file contains 78 completed customers. The group observed 81 total customers, but 3 customers reneged and do not have completion times, so they do not appear as completed records in the CSV.

## Columns

| Column | Type | Meaning | Notes |
|---|---|---|---|
| Customer ID | string | Timer-generated customer identifier | Example: `C-1` |
| Arrival Time (ms) | number | Time when customer joined the visible queue | Measured from timer start, in milliseconds |
| Completion Time (ms) | number | Time when customer completed the whole service line | Measured from timer start, in milliseconds |
| Inter-Arrival Time (seconds) | number/string | Time since previous logged arrival | First row is `N/A` |
| Service Time (seconds) | number | Timer app exported/rounded total line time from arrival to completion | This is total time in system, not pure station service time |

## Critical Interpretation

`Service Time (seconds)` should be interpreted as:

```text
queue arrival -> completion/payment/exit from service line
```

It includes waiting and the whole service-line process.

It must not be interpreted as:

- noodle-preparation time only
- cashier time only
- total pure processing time with no waiting
- station-level service time

## Current Calculated Metrics

From the current raw CSV:

| Metric | Value |
|---|---:|
| Completed customer rows | 78 |
| Total observed customers including reneged | 81 |
| Manually counted reneged customers | 3 |
| Observed reneging rate | 3.70% |
| Mean interarrival time | 57.38 seconds |
| Median interarrival time | 2.60 seconds |
| Minimum interarrival time | 0.20 seconds |
| Maximum interarrival time | 634.20 seconds |
| Interarrivals under 1 second | 37 of 77 |
| Mean completed total time in system | 377.32 seconds |
| Median completed total time in system | 383.90 seconds |
| Minimum completed total time in system | 85.50 seconds |
| Maximum completed total time in system | 600.40 seconds |

## Data Limitations

- Reneged customers have no leaving times.
- Station-level service times were not measured.
- Staff/resource counts were not formally recorded.
- Initial queue state was not formally recorded.
- The available CSV appears to represent the May 15 dinner peak dataset only.
- Group arrivals or burst logging are visible in the interarrival data.

## Use in Simulation

Use the CSV for:

- observed arrival pattern
- interarrival statistics
- validation target for total time in system
- observed completed count

Do not use the CSV for:

- direct station processing times
- direct bottleneck proof
- direct patience-time estimation
- direct station utilization
