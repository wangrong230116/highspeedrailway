"""Recompute the final manuscript statistics from the archived CSV records."""
from pathlib import Path
import csv
import json
import math
import statistics
from itertools import groupby

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "ME_APIC_monte_carlo_dataset.csv"
T975_DF199 = 1.971956544249395


def signed_rank_pvalue(differences):
    """Two-sided Wilcoxon normal approximation without continuity correction."""
    ordered = sorted((abs(d), d) for d in differences if d != 0)
    count = len(ordered)
    if not count:
        return None

    ranked = 0
    positive = 0.0
    tie_correction = 0
    for _, group in groupby(ordered, key=lambda pair: pair[0]):
        tied = list(group)
        size = len(tied)
        average_rank = ranked + (size + 1) / 2
        positive += average_rank * sum(d > 0 for _, d in tied)
        tie_correction += size**3 - size
        ranked += size
    center = count * (count + 1) / 4
    variance = (count * (count + 1) * (2 * count + 1) - tie_correction / 2) / 24
    return math.erfc(abs(positive - center) / math.sqrt(2 * variance))


def calibrated_sweep():
    """Summarize the separate near-30% ATR comparison in Section V-A."""
    with (BASE / "data" / "resource_sweep_96.csv").open(encoding="utf-8-sig", newline="") as f:
        runs = list(csv.DictReader(f))
    with (BASE / "data" / "sweep_passive_baselines.csv").open(encoding="utf-8-sig", newline="") as f:
        baselines = {float(r["speed_kmh"]): float(r["std_force_N"]) for r in csv.DictReader(f)}
    speed = 350
    target_atr = 30.0
    points = {}
    for ctrl in ("ME-APIC", "E-APIC"):
        candidates = [r for r in runs if r["controller"] == ctrl and float(r["speed_kmh"]) == speed]
        selected = min(candidates, key=lambda r: (
            abs(float(r["ATR_percent"]) - target_atr),
            float(r["trigger_sigma"]),
            float(r["deadline_s"]),
        ))
        points[ctrl] = {
            "ATR_percent": float(selected["ATR_percent"]),
            "force_improvement_percent": 100 * (baselines[speed] - float(selected["std_force_N"])) / baselines[speed],
            "trigger_multiplier": float(selected["trigger_sigma"]),
            "restart_deadline_ms": 1000 * float(selected["deadline_s"]),
        }
    return {
        "scope": "Separate calibrated resource sweep in Section V-A",
        "retained_modes": 9,
        "state_dimension": 18,
        "rho": 0.012907490610006619,
        "run_count": len(runs),
        "comparison_speed_kmh": speed,
        "target_ATR_percent": target_atr,
        "passive_reference_std_force_N": baselines[speed],
        "comparison_points": points,
    }


def recompute():
    with DATA.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    grouped = {}
    for row in rows:
        key = (float(row["speed_kmh"]), int(row["trial"]), row["controller"])
        if key in grouped:
            raise ValueError(f"Duplicate controller record: {key}")
        grouped[key] = row
    results = []
    for speed in sorted({k[0] for k in grouped}):
        trials = sorted({k[1] for k in grouped if k[0] == speed})
        if len(trials) != 200:
            raise ValueError("The fixed Student-t quantile requires exactly 200 paired trials.")
        controls = ("Continuous", "T-APIC", "E-APIC", "ME-APIC")
        for trial in trials:
            seeds = {grouped[speed, trial, c]["scenario_seed"] for c in ("Passive",) + controls}
            if len(seeds) != 1:
                raise ValueError(f"Unpaired scenario seeds at speed/trial {speed}/{trial}")
        def mean(column, control):
            return statistics.mean(float(grouped[speed, t, control][column]) for t in trials)
        for control in controls:
            gain = [
                100 * (float(grouped[speed, t, "Passive"]["std_force_N"]) -
                       float(grouped[speed, t, control]["std_force_N"])) /
                       float(grouped[speed, t, "Passive"]["std_force_N"])
                for t in trials
            ]
            avg = statistics.mean(gain)
            sd = statistics.stdev(gain)
            half = T975_DF199 * sd / math.sqrt(len(trials))
            resource = {}
            for col in ("mechanical_work_J", "effort_N2s"):
                paired = [
                    100 * (1 - float(grouped[speed, t, control][col]) /
                           float(grouped[speed, t, "Continuous"][col]))
                    for t in trials
                ]
                resource[col] = {
                    "mean": mean(col, control),
                    "mean_paired_reduction_percent": statistics.mean(paired),
                    "ratio_of_means_reduction_percent":
                        100 * (1 - mean(col, control) / mean(col, "Continuous")),
                }
            mean_positive_work = statistics.mean(
                0.5 * (float(grouped[speed, t, control]["mechanical_work_J"])
                       + float(grouped[speed, t, control]["signed_mechanical_work_J"]))
                for t in trials
            )
            results.append({
                "speed_kmh": speed,
                "controller": control,
                "n_paired_trials": len(trials),
                "passive_mean_std_force_N": mean("std_force_N", "Passive"),
                "controller_mean_std_force_N": mean("std_force_N", control),
                "mean_paired_gain_percent": avg,
                "student_t_95ci_percent": [avg - half, avg + half],
                "paired_effect_dz": avg / sd if sd else None,
                "wilcoxon_p_two_sided": signed_rank_pvalue(gain),
                "mean_positive_mechanical_work_J": mean_positive_work,
                "win_percent": 100 * sum(x > 0 for x in gain) / len(gain),
                "mean_ATR_percent": mean("ATR_percent", control),
                "resource_metrics": resource,
            })
    return {
        "scope": "Archived paired single-span uncertainty study (Table VIII)",
        "nominal_design": {
            "retained_modes": 16,
            "state_dimension": 32,
            "cumulative_residue_percent": 95.51,
            "cutoff_hz": 14.23,
            "force_limit_N": 80,
            "ME_APIC_rho": 3,
        },
        "record_count": len(rows),
        "underlying_speed_trial_scenarios": len({(k[0], k[1]) for k in grouped}),
        "aggregation": "Trial-wise percentages first, then arithmetic mean.",
        "t_quantile_0_975_df199": T975_DF199,
        "monte_carlo_summary": results,
        "calibrated_nine_mode_sweep": calibrated_sweep(),
    }

if __name__ == "__main__":
    result = recompute()
    output = BASE / "summary.json"
    with output.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(output)
    for row in result["monte_carlo_summary"]:
        if row["controller"] == "ME-APIC":
            print(row["speed_kmh"], "km/h:",
                  "force gain =", row["mean_paired_gain_percent"],
                  "work reduction =", row["resource_metrics"]["mechanical_work_J"]["mean_paired_reduction_percent"])
