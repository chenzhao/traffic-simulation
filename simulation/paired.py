"""Run one matched comparison for experiment 4 or 5."""

import random
from itertools import groupby, product
from statistics import mean, pstdev
from xml.etree import ElementTree as E

import libsumo as s
from road import write_xml

SHARED_VTYPE = {
    "carFollowModel": "Krauss",
    "length": "5",
    "minGap": "2.5",
    "accel": "2.6",
    "decel": "4.5",
    "sigma": "0",
    "speedDev": "0",
}


def simulate(p, g, q, seed, arm):
    routes = E.Element("routes")
    types = list(product((110, 120, 130, 144), (0.5, 1, 2)))
    for v, w in types:
        E.SubElement(
            routes,
            "vType",
            {
                **SHARED_VTYPE,
                "id": f"t{v}_{w}",
                "tau": "1.38",
                "lcSpeedGain": str(w),
                "lcAssertive": "1",
                "laneChangeModel": "LC2013",
                "maxSpeed": "55.55555556",
                "actionStepLength": "0.5",
                "speedFactor": str(v / 120),
            },
        )
    for a in ("m", "r") if g == "ramp" else ("m",):
        E.SubElement(
            routes,
            "route",
            id=a,
            edges=" ".join(
                (["r"] if a == "r" else []) + [f"e{i}" for i in range(40 if a == "r" else 0, 60)]
            ),
        )
    plan = {}
    order = []
    for a, start, dur, rate in [("m", 0, 3300, q), ("m", 3300, 600, 3000)] + (
        [("r", 900, 1200, 900)] if g == "ramp" else []
    ):
        rng = random.Random(seed + start)
        for i in range(12 * round(dur * rate / 43200)):
            if i % 12 == 0:
                rng.shuffle(types)
            v, w = types[i % 12]
            t = round(2 * (start + i * 3600 / rate)) / 2
            vid = a + str(len(plan))
            plan[vid] = (t, v, w)
            order.append((900 + i * 6 if a == "r" and arm == "meter" else t, vid))
    for t, id in sorted(order):
        _, v, w = plan[id]
        E.SubElement(
            routes,
            "vehicle",
            id=id,
            route=id[0],
            type=f"t{v}_{w}",
            depart=str(t),
            departLane="free",
            departSpeed="max",
            departPos="base",
        )
    route = p / (arm + ".xml")
    write_xml(route, routes)
    s.start(
        [
            "sumo",
            "-n",
            str(p / "road.xml"),
            "-r",
            str(route),
            "-a",
            str(p / "loops.xml"),
            "--seed",
            str(seed),
            "--step-length",
            "0.5",
            "--eager-insert",
            "--time-to-teleport",
            "-1",
            "--route-steps",
            "0",
            "--no-step-log",
            "--no-warnings",
            "--error-log",
            str(p / (arm + ".log")),
        ]
    )
    V = s.vehicle
    sim = s.simulation

    def pos(v):
        return int(V.getRoadID(v)[1:]) * 200 + V.getLanePosition(v)

    frames = []
    counts = []
    arr = {}
    speeds = []
    extra = {}
    # Track the same 30 followers, then release the lead vehicle at 930 s.
    for step in range(1, 18001):
        s.simulationStep()
        t = step / 2
        assert not sim.getCollidingVehiclesNumber() and not sim.getStartingTeleportNumber()
        for v in sim.getArrivedIDList():
            arr[v] = t - 0.5
        if t >= 3900 and len(arr) == len(plan):
            break
        if step % 2:
            continue
        if t % 10 == 0 and 900 < t <= 3300:
            counts.append(
                [
                    t,
                    sum(s.inductionloop.getLastIntervalVehicleNumber(str(j)) for j in range(3)),
                ]
            )
            if t <= 1230 or g == "ramp":
                rows = [
                    [
                        s.edge.getLastStepVehicleNumber(f"e{i}"),
                        round(3.6 * s.edge.getLastStepMeanSpeed(f"e{i}"), 3),
                    ]
                    for i in range(25, 55)
                ]
                frames.append([t, rows])
        if g == "ramp" or not 900 <= t <= 1050:
            continue
        if t == 900:
            lead = min(V.getIDList(), key=lambda v: abs(pos(v) - 9000))
            lane = V.getLaneIndex(lead)
            cars = [lead] + sorted(
                [v for v in V.getIDList() if V.getLaneIndex(v) == lane and pos(v) < pos(lead)],
                key=pos,
                reverse=True,
            )[:30]
            assert len(cars) == 31
            extra["cars"] = cars
            V.slowDown(lead, 30 / 3.6, 10)
        if t <= 970:
            speeds.append([round(V.getSpeed(v) * 3.6, 4) for v in cars])
        if t == 910:
            V.setSpeed(lead, 30 / 3.6)
        if t == 930:
            V.setSpeed(lead, -1)
            b = min(
                [v for v in V.getIDList() if V.getLaneIndex(v) == lane and pos(v) < pos(lead)],
                key=lambda v: abs(pos(v) - pos(lead) + 600),
            )
            extra.update(buffer=b)
            cap = V.getSpeed(b)
        if t < 930:
            continue
        if arm == "buffer" and b not in arr:
            if t == 1050:
                V.setMaxSpeed(b, 200 / 3.6)
            else:
                f = V.getLeader(b, 150)
                goal = V.getSpeed(f[0]) + 0.25 * (f[1] - 2 * V.getSpeed(b)) if f and f[0] else 200 / 3.6
                cap = max(2, V.getSpeed(b) - 1, min(cap + 1, goal))
                V.setMaxSpeed(b, cap)
    assert arr.keys() == plan.keys(), (len(arr), len(plan))
    # Use the original request times, including time spent at the ramp gate.
    delay = {v: arr[v] - t - (4995 if v[0] == "r" else 11995) * 3.6 / u for v, (t, u, w) in plan.items()}
    return measure(
        dict(delay=delay, counts=counts, frames=frames, speeds=speeds, arm=arm, **extra),
        g,
    )


def measure(d, g):
    ds = d["delay"]
    m = [v for k, v in ds.items() if k.startswith("m")]
    r = [v for k, v in ds.items() if k.startswith("r")]

    def passed(start, end):
        return sum(n for t, n in d["counts"] if start < t <= end)

    z = {
        "delay_h": sum(ds.values()) / 3600,
        "main_s": mean(m),
        "p95_s": sorted(ds.values())[int(0.95 * len(ds))],
        "vehicles": len(ds),
    }
    if g == "ramp":
        assert len(r) == 300
        z.update(
            ramp_s=mean(r),
            gate_s=299 if d["arm"] == "meter" else 0,
            peak_q=4 * passed(1200, 2100),
            extended_n=passed(1200, 2700),
            main_h=sum(m) / 3600,
            ramp_h=sum(r) / 3600,
        )
    else:
        s = d["speeds"]
        assert len(s) == 71 and all(len(x) == 31 for x in s)
        drop = [v[0] - min(v) for v in zip(*s)]
        z.update(
            lead_drop=drop[0],
            near=mean(drop[1:6]),
            middle=mean(drop[6:16]),
            far=mean(drop[16:]),
            stronger=sum(x > drop[0] for x in drop[1:]),
            speed_sd=mean(pstdev(v) for v in list(zip(*s[30:]))[1:]),
            passed_n=passed(900, 2700),
            max_drop=max(drop[1:]),
            buffer_in_panel=int(d["buffer"] in d["cars"][1:]),
        )
    for cut in (55, 45, 66):
        streak = formed = area = longest = 0
        for t, rows in d["frames"]:
            if g == "phantom" and t <= 930:
                continue
            lengths = [len(list(v)) for k, v in groupby(n >= 12 and u < cut for n, u in rows) if k]
            spans = [x for x in lengths if x >= 2]
            longest = max([longest] + spans)
            area += sum(spans)
            streak = streak + 1 if spans else 0
            formed = max(formed, int(streak >= 3))
        z.update(
            {
                f"jam{cut}": formed,
                f"area{cut}": area / 30,
                f"length{cut}": longest * 0.2,
            }
        )
    return z
