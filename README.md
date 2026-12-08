# ME-APIC data for the revised manuscript

This repository accompanies *Resource-Aware Active Pantograph Control for High-Speed Railways: A Modal-Energy-Triggered Intermittent Strategy*.

## Paired uncertainty study (Table VIII)

The nominal controller in the revised manuscript retains **16 second-order modes**, giving **32 displacement and velocity state components**. The retained basis captures 95.51% of the cumulative actuator-to-contact dynamic residue, with a cutoff of 14.23 Hz. Closed-loop time-domain performance is evaluated on the full finite-element plant.

- [`ME_APIC_monte_carlo_dataset.csv`](ME_APIC_monte_carlo_dataset.csv) contains the archived trial summaries used for Table VIII.
- [`summary.json`](summary.json) contains the recomputed statistics for the active controllers and the metadata for each study.
- Pair the five strategies by `speed_kmh` and `trial`. The common `scenario_seed` identifies the shared uncertainty realization. The 2,000 records comprise 200 paired scenarios per speed at 300 and 350 km/h, with five controller records per scenario.

| Speed | ME-APIC mean force-SD improvement vs Passive | 95% CI | Mean ATR | Mean paired absolute mechanical-work reduction vs continuous LQR |
| --- | ---: | ---: | ---: | ---: |
| 300 km/h | 1.246% | 1.228% to 1.265% | 22.71% | 70.58% |
| 350 km/h | 0.756% | 0.742% to 0.769% | 23.01% | 70.30% |

Force improvement is computed per trial as `100 * (std_force_N_passive - std_force_N_controller) / std_force_N_passive`. The mean and Student-t interval use these paired percentages. The Wilcoxon p-value uses a two-sided normal approximation without continuity correction. Absolute mechanical-work reduction is computed per trial as `100 * (1 - J_P_controller / J_P_continuous)` and then averaged. The mechanical quantities use the central 90% of the same single-span traversal in each pair.

At 350 km/h, the displayed mean force standard deviations are 170.09 N for Passive and 168.80 N for ME-APIC, giving the abstract's approximate reduction of 1.29 N. The mean of the unrounded paired differences is about 1.28479 N.

## Separate calibrated sweep (Section V-A)

[`data/resource_sweep_96.csv`](data/resource_sweep_96.csv) and [`data/sweep_passive_baselines.csv`](data/sweep_passive_baselines.csv) document the calibrated threshold/deadline comparison near 30% ATR. This separate 96-run sweep uses **9 retained modes** and an **18-component state**. The matching rule selects the closest ATR to 30% at 350 km/h for each trigger, with ties resolved by the lower trigger multiplier and then the shorter deadline.

The previous nine-mode Monte Carlo release is preserved in [the historical repository snapshot](https://github.com/wangrong230116/highspeedrailway/tree/a30b1968e5c657c68fcc449e713521775c1e8b67).

## Recompute the archived summaries

From the repository root, run

```sh
python tools/recompute_paired_summary.py
```

The script uses the Python standard library and regenerates `summary.json` from the CSV files. The archive provides per-trial simulation summaries and the inputs needed for these statistical comparisons.
