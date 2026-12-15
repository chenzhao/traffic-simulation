"""Midpoint flow and propagating waves in the IDM experiment."""

import itertools
import random
from math import ceil
from xml.etree import ElementTree as E

import libsumo as s


# Track overlapping low-speed regions in consecutive five-second samples.
def waves(frames, cut=55):
    active = []
    out = []
    for t, row in frames:
        new = []
        for yes, ii in itertools.groupby(
            range(len(row)), lambda j, row=row: row[j][0] >= 12 and row[j][1] < cut
        ):
            v = list(ii)
            if not yes or len(v) < 2:
                continue
            a, b = v[0] + 10, v[-1] + 11
            prev = [p for p in active if p[-1][1] <= b and p[-1][2] >= a]
            p = (max(prev, key=len) if prev else []) + [(t, a, b)]
            new.append(p)
            out.append(p)
        active = new
    return out


def passing(paths):
    return [p for p in paths if p[-1][0] - p[0][0] >= 60 and p[0][1] - p[-1][1] >= 2]


def simulate(folder, q, p, seed):
    key = str(folder / "run")
    r = E.Element("routes")
    rng = random.Random(seed)
    speeds = [110, 120, 130, 144]
    for v in speeds:
        for w in [1, 2]:
            E.SubElement(
                r,
                "vType",
                id=f"t{v}_{w}",
                carFollowModel="IDM",
                tau="1",
                accel="1",
                decel="4.5",
                length="5",
                minGap="2.5",
                speedDev="0",
                speedFactor=str(v / 120),
                maxSpeed="55.555556",
                lcSpeedGain="2",
                lcAssertive=str(w),
                laneChangeModel="LC2013",
            )
    E.SubElement(r, "route", id="r", edges=" ".join(f"e{i}" for i in range(60)))
    N = (q + 2) // 3
    plan = []
    for i in range(N):
        if i % 80 == 0:
            group = [(v, j) for v in speeds for j in range(20)]
            rng.shuffle(group)
        v, j = group[i % 80]
        w = 2 if j < p * 20 / 100 else 1
        plan.append((v, w))
        E.SubElement(
            r,
            "vehicle",
            id=str(i),
            type=f"t{v}_{w}",
            route="r",
            depart=str(int(i * 7200 / q) * 0.5),
            departLane="free",
            departSpeed="max",
            departPos="base",
        )
    route = key + ".rou.xml"
    E.ElementTree(r).write(route)
    s.start(
        [
            "sumo",
            "-n",
            str(folder / "road.xml"),
            "-r",
            route,
            "-a",
            str(folder / "loops.xml"),
            "--step-length",
            "0.5",
            "--seed",
            str(seed),
            "--time-to-teleport",
            "-1",
            "--no-step-log",
            "--route-steps",
            "0",
            "--eager-insert",
            "--error-log",
            key + ".log",
            "--lanechange-output",
            key + ".lc.xml",
        ]
    )
    V = s.vehicle
    sim = s.simulation
    depart = arr = errors = 0
    frames = []
    through = []
    waiting = {}
    for step in range(1, 2401):
        s.simulationStep()
        t = step * 0.5
        errors += sim.getCollidingVehiclesNumber() + sim.getStartingTeleportNumber()
        depart += sim.getDepartedNumber()
        arr += sim.getArrivedNumber()
        if t in (600, 900, 1200):
            waiting[int(t)] = ceil(q * t / 3600) - depart
        if t >= 590 and t % 5 == 0:
            frames.append(
                [
                    int(t),
                    [
                        [
                            s.edge.getLastStepVehicleNumber(f"e{i}"),
                            round(s.edge.getLastStepMeanSpeed(f"e{i}") * 3.6, 3),
                        ]
                        for i in range(10, 50)
                    ],
                ]
            )
        if t > 600 and t % 10 == 0:
            through.append(sum(s.inductionloop.getLastIntervalVehicleNumber(str(j)) for j in range(3)))
    assert depart == arr + V.getIDCount() and errors == 0

    s.close()  # Flush lane changes before parsing the XML.
    small = total = 0
    for a in E.parse(key + ".lc.xml").findall("change"):
        if not 600 <= float(a.get("time")) < 1200:
            continue
        x = int(a.get("from").split("_")[0][1:]) * 200 + float(a.get("pos"))
        if not 2000 <= x < 10000:
            continue
        total += 1
        g, h = a.get("followerGap"), a.get("followerSecureGap")
        if g not in ("None", None) and h not in ("None", None) and float(h) > 0 and float(g) < float(h):
            small += 1
    sample = [row for row in frames if row[0] >= 600]

    def wave(cut):
        return int(bool(passing(waves(sample, cut))))

    w0, w1, w2 = waiting.values()
    missed = w2 - w0
    requests = N - ceil(q / 6)
    return {
        "demand_veh_h": q,
        "aggressive_share_pct": p,
        "seed": seed,
        "actual_share_pct": round(100 * sum(w == 2 for v, w in plan) / N, 3),
        "flow_veh_h": sum(through) * 6,
        "wave_detected": wave(55),
        "persistent_backlog": int(w1 - w0 >= 10 and w2 - w1 >= 10 and missed >= 0.03 * requests),
        "entered_veh_h": 6 * (requests - missed),
        "waiting_600": w0,
        "waiting_900": w1,
        "waiting_1200": w2,
        "lane_changes": total,
        "small_gap_changes": small,
        "wave_at_45": wave(45),
        "wave_at_60": wave(60),
    }
