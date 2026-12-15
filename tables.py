"""Rebuild all derived CSVs from the two observation tables. Standard library only."""
import csv
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
GAP = ROOT / "ghost-grid-expanded"
VSL = ROOT / "incident-vsl"


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def group(rows, *fields):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in fields)].append(row)
    for key in sorted(groups, key=lambda t: tuple(int(v) if v.isdigit() else v for v in t)):
        yield dict(zip(fields, key)), groups[key]


def average(rows, field):
    return round(mean(float(r[field]) for r in rows), 9)


def count(rows, field):
    return sum(int(r[field]) for r in rows)


def gap_tables(rows):
    tables = {name: [] for name in ("flow", "wave", "backlog", "flow_profile", "wave_profile")}
    for key, cell in group(rows, "demand_veh_h", "aggressive_share_pct"):
        base = dict(**key, n_runs=len(cell))
        waves = count(cell, "wave_detected")
        tables["flow"].append(dict(**base, flow_veh_h=average(cell, "flow_veh_h")))
        tables["wave"].append(dict(**base, n_wave=waves, wave_rate=waves / len(cell)))
        tables["backlog"].append(dict(**base, n_backlog=count(cell, "persistent_backlog")))

    # Draw the same 20 seed indices for every share and both outcomes.
    rng = random.Random(20261215)
    samples = [rng.choices(range(20), k=20) for _ in range(10_000)]
    subset = [r for r in rows if 6000 <= int(r["demand_veh_h"]) <= 6400]
    for key, runs in group(subset, "aggressive_share_pct"):
        seeds = [g for _, g in group(runs, "seed")]
        for table, source, field in [("flow_profile", "flow_veh_h", "flow_veh_h"),
                                     ("wave_profile", "wave_detected", "wave_rate")]:
            points = [average(g, source) for g in seeds]
            distribution = sorted(sum(points[i] for i in draw) / len(draw) for draw in samples)
            tables[table].append(dict(**key, n_seeds=len(seeds), n_runs=len(runs), **{
                field: round(mean(points), 9),
                field + "_low": round(distribution[249], 9),
                field + "_high": round(distribution[9749], 9),
            }))
    return tables


def gains(rows):
    n_joint = count(rows, "both_improved")
    return dict(recovery_time_saved_s=average(rows, "recovery_time_saved_s"),
                delay_saved_vehicle_h=average(rows, "delay_saved_vehicle_h"),
                n_joint=n_joint, joint_rate=n_joint / len(rows))


def incident_tables(rows):
    residual = [r for r in rows if r["residual_congestion"] == "1"]
    active = [r for r in rows if r["activated"] == "1"]
    tables = defaultdict(list)
    for cohort, subset in [("all", rows), ("residual_congestion", residual), ("activated", active)]:
        for key, cases in group(subset, "strategy_id"):
            tables["summary"].append(dict(
                **key, cohort=cohort, n_cases=len(cases), n_active=count(cases, "activated"),
                **gains(cases),
                n_delay_increased=sum(float(r["delay_saved_vehicle_h"]) < 0 for r in cases),
                n_recovery_slower=sum(float(r["recovery_time_saved_s"]) < 0 for r in cases)))
    for suffix, cohort, subset, dims in [
        ("", "all", rows, ("demand_veh_h", "incident_duration_min")),
        ("_profile", "residual_congestion", residual, ("request_s",)),
    ]:
        for key, cases in group(subset, *dims, "strategy_id"):
            base = dict(**key, cohort=cohort, n_cases=len(cases))
            result = gains(cases)
            for field in ("natural_recovery_s", "controlled_recovery_s"):
                result[field] = average(cases, field)
            for name, fields in [("recovery", ["recovery_time_saved_s", "natural_recovery_s", "controlled_recovery_s"]),
                                 ("delay", ["delay_saved_vehicle_h"]),
                                 ("joint", ["n_joint", "joint_rate"])]:
                record = {**base, **{k: result[k] for k in fields}}
                if suffix and name in ("recovery", "delay"):
                    # Compare matched means so the recovery percentages agree with the table.
                    if name == "delay":
                        for column in ("natural_delay_vehicle_h", "controlled_delay_vehicle_h"):
                            record[column] = average(cases, column)
                    unit = "recovery_s" if name == "recovery" else "delay_vehicle_h"
                    record[name + "_saved_pct"] = round(
                        100 * (1 - record["controlled_" + unit] / record["natural_" + unit]), 9)
                tables[name + suffix].append(record)
            if not suffix:
                tables["activation"].append(dict(**base, n_active=count(cases, "activated")))
    return tables


def derived():
    for folder, source, build in [(GAP, "runs.csv", gap_tables), (VSL, "paired.csv", incident_tables)]:
        for name, records in build(read(folder / source)).items():
            yield folder / (name + ".csv"), records


if __name__ == "__main__":
    for path, rows in derived():
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        print(path.relative_to(ROOT), len(rows))
