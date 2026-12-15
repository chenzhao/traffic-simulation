"""Read-only repository checks. Run with Python 3.13, no third-party packages."""
import csv
import json
import math
import re
from itertools import product
from xml.etree import ElementTree as ET

from tables import ROOT, GAP, VSL, derived, group


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_table(path, spec, fields):
    keys = set()
    rows = []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == spec["columns"], f"{path}: header mismatch")
        for line, row in enumerate(reader, 2):
            where = f"{path.name}:{line}"
            require(None not in row and all(row.values()), f"{where}: malformed or empty value")
            key = tuple(row[k] for k in spec["primary_key"])
            require(key not in keys, f"{where}: duplicate key {key}")
            keys.add(key)
            for k, v in row.items():
                field = fields[k]
                convert = {"integer": int, "number": float, "string": str}[field["type"]]
                value = convert(v)
                if convert != str:
                    require(math.isfinite(value) and
                            field.get("minimum", -math.inf) <= value <= field.get("maximum", math.inf),
                            f"{where}: invalid {k}={v}")
                if "enum" in field:
                    require(value in field["enum"], f"{where}: unexpected {k}={v}")
            rows.append(row)
    require(len(rows) == spec["rows"], f"{path}: unexpected row count")
    return rows


def check_incident(rows, info):
    design = info["design"]
    dims = ("demand_veh_h", "incident_duration_min", "request_s")
    cases = set(product(*(design[k] for k in dims)))
    require(len(cases) == design["case_count"], "Incident design size")
    baseline = ("first_seed", "stop_s", "release_s", "vehicles", "natural_recovery_s",
                "natural_delay_vehicle_h", "residual_congestion")
    for key, records in group(rows, *dims):
        case = tuple(int(key[k]) for k in dims)
        require(case in cases, f"Unknown case {case}")
        cases.remove(case)
        require({r["strategy_id"] for r in records} == set(info["strategies"]), f"Arms {key}")
        require(len({tuple(r[k] for k in baseline) for r in records}) == 1, f"Pairing {key}")
        for r in records:
            label = f"{key} {r['strategy_id']}"
            require(float(r["release_s"]) - float(r["stop_s"]) == 60 * case[1], label)
            require(float(r["stop_s"]) >= case[2] and int(r["vehicles"]) > 0, label)
            active = bool(int(r["activated"]))
            require(active == (r["status"] == "active") == (float(r["limit_duration_s"]) > 0),
                    f"Activation {label}")
            require(int(r["residual_congestion"]) == (float(r["natural_recovery_s"]) > 0),
                    f"Residual population {label}")
            time = float(r["recovery_time_saved_s"])
            delay = float(r["delay_saved_vehicle_h"])
            require(time == float(r["natural_recovery_s"]) - float(r["controlled_recovery_s"]),
                    f"Recovery gain {label}")
            delta = float(r["natural_delay_vehicle_h"]) - float(r["controlled_delay_vehicle_h"])
            require(abs(delay - delta) <= 1.51e-7, f"Delay gain {label}")
            require(active or time == delay == 0, f"Inactive gains {label}")
            require(int(r["both_improved"]) == (time > 0 and delay > 0), f"Joint outcome {label}")
    require(not cases, "Missing incident cases")


def check_gap(rows, info):
    design = info["design"]
    expected = set(product(design["demand_veh_h"], design["aggressive_share_pct"], design["seeds"]))
    require(len(expected) == design["run_count"], "Gap acceptance design size")
    for r in rows:
        key = tuple(int(r[k]) for k in ("demand_veh_h", "aggressive_share_pct", "seed"))
        require(key in expected, f"Unexpected run {key}")
        expected.remove(key)
        q, share, _ = key
        require(abs(float(r["actual_share_pct"]) - share) < 1, f"Driver mix {key}")
        start, mid, end = [int(r[f"waiting_{t}"]) for t in (600, 900, 1200)]
        requests = (q + 2) // 3 - math.ceil(q / 6)
        backlog = mid - start >= 10 and end - mid >= 10 and end - start >= 0.03 * requests
        require(int(r["persistent_backlog"]) == backlog, f"Backlog {key}")
        require(int(r["entered_veh_h"]) == 6 * (requests + start - end), f"Entry flow {key}")
        require(int(r["flow_veh_h"]) % 6 == 0, f"Midpoint flow {key}")
        require(int(r["small_gap_changes"]) <= int(r["lane_changes"]), f"Lane changes {key}")
    require(not expected, "Missing gap acceptance runs")


def check_figures(folder, meta):
    expected = set()
    for fig in meta["figures"].values():
        require(set(fig["sources"]) <= meta["tables"].keys(), "Unknown figure input")
        for lang in ("zh", "en"):
            spec = fig[lang]
            path = folder / spec["file"]
            expected.add(path)
            svg = ET.parse(path).getroot()
            require(svg.get("lang") == lang and not svg.findall(".//{*}image"), path)
            for tag, text in [("title", spec["title"]),
                              ("desc", spec["description"] + " CSV: " + ", ".join(fig["sources"]))]:
                nodes = svg.findall("{*}" + tag)
                require(len(nodes) == 1 and nodes[0].text == text, f"{path}: {tag}")
    require(expected == set(folder.glob("*.svg")), f"{folder}: unlisted figures")
    return len(expected)


def check_links():
    docs = [*ROOT.glob("*.md"), *ROOT.glob("*/*.md")]
    for doc in docs:
        for link in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
            if "://" in link:
                continue
            name, _, fragment = link.partition("#")
            dest = doc.parent / name if name else doc
            require(dest.is_file(), f"{doc.name}: broken link {link}")
            if fragment:
                titles = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf-8"), re.M)
                require(fragment in {t.lower().replace(" ", "-") for t in titles}, link)


def main():
    catalog = load_json(ROOT / "catalog.json")
    require((ROOT / catalog["dictionary"]).is_file(), "Missing data dictionary")
    data = {}
    figures = 0
    for entry in catalog["experiments"]:
        folder = ROOT / entry["id"]
        meta = load_json(ROOT / entry["metadata"])
        require(meta["experiment_id"] == entry["id"] and meta["name"] == entry["name"]
                and meta["schema_version"] == catalog["schema_version"], "Catalog mismatch")
        require(all((ROOT / p).is_file() for p in entry["readme"].values()), "Missing README")
        require({p.name for p in folder.glob("*.csv")} == set(meta["tables"]), folder)
        for name, spec in meta["tables"].items():
            data[folder / name] = check_table(folder / name, spec, meta["fields"])
        source = folder / meta["observations"]
        require(source == ROOT / entry["observations"] and len(data[source]) == entry["rows"], source)
        {VSL: check_incident, GAP: check_gap}[folder](data[source], meta)
        figures += check_figures(folder, meta)
        print(f"{entry['id']}: {len(data[source])} observations verified")
    for path, rebuilt in derived():
        actual = data[path]
        require(len(actual) == len(rebuilt), path)
        for line, (stored, row) in enumerate(zip(actual, rebuilt), 2):
            require(stored == {k: str(v) for k, v in row.items()},
                    f"{path.name}:{line}: aggregate mismatch. Check inputs before rebuilding.")
    check_links()
    print(f"OK: {len(data)} CSVs, {figures} SVGs, metadata, derived values and document links")


if __name__ == "__main__":
    main()
