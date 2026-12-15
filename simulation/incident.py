"""Branch a deterministic single-thread SUMO process without serializing vehicle state."""

import json
import os
import sys
import traceback
from math import ceil, floor
from xml.etree import ElementTree as E

import libsumo as sumo
from paired import SHARED_VTYPE
from road import write_xml

EDGES = [f"e{i}" for i in range(60)]


def fork_run(function, *args):
    sys.stdout.flush()
    child = os.fork()
    if not child:
        try:
            function(*args)
        except BaseException:  # noqa: BLE001 - propagate every child failure via exit status
            traceback.print_exc()
            os._exit(1)
        sys.stdout.flush()
        os._exit(0)
    return child


def wait(children):
    failed = [pid for pid in children if os.waitpid(pid, 0)[1]]
    if failed:
        raise RuntimeError(f"Failed branches {failed}")


def intervals(cells):
    groups = []
    for i in cells:
        if not groups or i > groups[-1][1]:
            groups.append([i, i + 1])
        else:
            groups[-1][1] = i + 1
    return groups


def execute(s, plan, rate, seed, duration, policies, request):
    frames, arrivals, limits = [], {}, {}
    state = {
        "rate": rate,
        "seed": seed,
        "duration": duration,
        "stop": None,
        "release": None,
        "trigger": None,
        "vehicle": None,
        "collisions": 0,
        "teleports": 0,
    }
    vehicle, sim = s.vehicle, s.simulation

    def advance(end, record=True):
        now = sim.getTime()
        while now < end:
            s.simulationStep()
            now += 0.5
            state["collisions"] += sim.getCollidingVehiclesNumber()
            state["teleports"] += sim.getStartingTeleportNumber()
            for v in sim.getArrivedIDList():
                arrivals[v] = now - 0.5
            v = state["vehicle"]
            if v and state["release"] is None:
                if state["stop"] is None:
                    if vehicle.isStopped(v):
                        state["stop"] = now
                elif not vehicle.isStopped(v):
                    state["release"] = now
        if not record:
            return
        if now >= 600:
            rows = [
                [
                    s.edge.getLastStepVehicleNumber(e),
                    round(3.6 * s.edge.getLastStepMeanSpeed(e), 2),
                ]
                for e in EDGES
            ]
            frames.append([int(now), rows])
            return rows

    def queue(rows, controlled=False):
        ranges = intervals(
            i for i, (n, v) in enumerate(rows) if v < (54 if controlled else 66) and n >= 12
        )
        candidates = [(a, b) for a, b in ranges if b - a >= 2 and a < 46 and b >= 1]
        return max(candidates, key=lambda pair: pair[1] - pair[0], default=None)

    def regulate(zones):
        current = {}
        for start, end, kmh in zones:
            for i in range(max(start, 0), max(0, end)):
                for v in s.edge.getLastStepVehicleIDs(f"e{i}"):
                    current[v] = kmh
        for v, cap in current.items():
            if limits.get(v) != cap:
                vehicle.setMaxSpeed(v, cap / 3.6)
        for v in limits.keys() - current.keys():
            vehicle.setMaxSpeed(v, 200 / 3.6)
        limits.clear()
        limits.update(current)

    def forecast(t, trial):
        # Executed only in disposable forks. No simulated future state is committed.
        last_jam = 0
        jam_m = 0
        for offset in range(0, 300, 10):
            if offset < 30:
                zones = trial(t + offset)
                for second in range(10):
                    regulate(zones)
                    rows = advance(t + offset + second + 1, record=second == 9)
            else:
                if offset == 30:
                    regulate([])
                rows = advance(t + offset + 10)
            spans = intervals(i for i, (n, v) in enumerate(rows) if n >= 12 and v < 55)
            jam_m = sum((b - a) * 200 for a, b in spans if b - a >= 2)
            if jam_m:
                last_jam = offset + 10
        # Common demand terms cancel. Value progress at the terminal free-flow speed.
        end = t + 300
        terminal = sum(when - end for when in arrivals.values())
        progress = sum(vehicle.getDistance(v) for v in vehicle.getIDList())
        terminal += ((len(plan) - len(arrivals)) * 11995 - progress) / (120 / 3.6)
        assert not state["collisions"] and not state["teleports"]
        return {"score_s": terminal, "last_jam": last_jam, "remaining_m": jam_m}

    def finish(policy=None):
        arm = "incident" if policy is None else policy.name
        commands = []
        start = int(sim.getTime())
        zones = []
        active = policy is not None
        for t in range(start, 9000, 10):
            if active:
                if arm == "V5":
                    policy.forecast = forecast
                updated = policy.update(t, start, frames, state, queue)
                if updated is not None:
                    zones = updated
                    commands.append([t, zones])
                    if not zones:
                        active = getattr(policy, "monitor", False)
                        regulate([])
            if active:
                for second in range(t, t + 10):
                    regulate(zones)
                    advance(second + 1, record=second == t + 9)
            else:
                advance(t + 10)
            if t >= 3900 and len(arrivals) == len(plan):
                break
        assert len(arrivals) == len(plan), (len(arrivals), len(plan))
        assert not state["collisions"] and not state["teleports"], state
        assert state["release"] - state["stop"] == duration, state
        delays = sorted(
            arrivals[v] - request - 11995 * 3.6 / speed for v, (request, speed) in plan.items()
        )
        state.update(
            arm=arm,
            vehicles=len(arrivals),
            delay_h=sum(delays) / 3600,
            p95_s=delays[int(0.95 * len(delays))],
            last_arrival=max(arrivals.values()),
            commands=commands,
        )
        with open(arm + ".json", "w") as out:
            json.dump({"state": state, "frames": frames}, out)

    for end in range(10, request + 1, 10):
        advance(end)
    assert len(vehicle.getLoadedIDList()) + len(arrivals) == len(plan)
    state["request"] = request
    jobs = []
    candidates = [v for i in (43, 42, 41) for v in s.lane.getLastStepVehicleIDs(f"e{i}_0")]
    if not candidates:
        raise RuntimeError("No vehicle in the designated right-lane interval")
    v = candidates[0]
    vehicle.setStop(v, "e44", pos=199, laneIndex=0, duration=duration)
    state["vehicle"] = v
    consecutive = 0
    for end in range(request + 10, request + duration + 91, 10):
        rows = advance(end)
        q = queue(rows)
        consecutive = consecutive + 1 if q and q[1] >= 43 else 0
        if consecutive >= 3 and state["stop"] and state["release"] is None:
            state["trigger"] = end
            # Policies are inactive until release. Share the common prefix.
            while state["release"] is None:
                advance(sim.getTime() + 10)
            for policy in policies:
                jobs.append(fork_run(finish, policy))
            break
    finish()
    wait(jobs)
    s.close()


def traffic(cells):
    # Each 200 m road segment covers 0.6 lane-km.
    distance = 0.6 * len(cells)
    return (
        sum(n for n, v in cells) / distance,
        sum(n * v for n, v in cells) / distance,
    )


class Specialist:
    measured = False

    def __init__(self, speed, flow4):
        self.name = f"specialist-{speed}-{flow4}"
        self.speed = speed
        self.flow4 = flow4
        self.plan = None

    def design(self, t, rows):
        # Adapt detector thresholds to three lanes and SUMO segment snapshots.
        jam = intervals(
            i for i, (n, v) in enumerate(rows) if n >= 12 and v <= 55 and n * v / 0.6 <= 2100
        )
        candidates = [(a, b) for a, b in jam if b - a >= 2 and b < 45 and a >= 5]
        if not candidates:
            return
        a, b = max(candidates, key=lambda p: p[1] - p[0])
        k1, q1 = traffic(rows[b + 2 : b + 10])
        k6, q6 = traffic(rows[a - 10 if a >= 10 else 0 : a - 2])
        sensed, q2 = traffic(rows[a:b])
        head, tail = b / 5, a / 5
        c12 = -18
        k2 = k1 + (q2 - q1) / c12
        if self.measured:
            if sensed <= k1 or q1 <= q2:
                return
            k2 = sensed
            c12 = (q2 - q1) / (k2 - k1)
        k3, q3 = k6, k6 * self.speed
        q4, k4 = self.flow4, self.flow4 / self.speed
        q5 = 2280
        k5 = q5 / 100
        if not (
            k2 > k3
            and k4 > max(k5, k6)
            and q6 > q3
            and q5 > q1
            and k5 > k1
            and q1 >= 100 * k1
            and q5 > q4
        ):
            return
        c23 = (q2 - q3) / (k2 - k3)
        c64 = (q4 - q6) / (k4 - k6)
        c45 = (q5 - q4) / (k5 - k4)
        if c23 <= c12 or c45 >= c64 or c64 >= self.speed:
            return
        # At D the lower-flow approach meets the receding downstream front.
        dt = (head - tail) / (c23 - c12)
        x_d = head + c12 * dt
        x_e = x_d - self.speed * dt
        # At F the two boundaries of the remaining controlled region meet.
        ft = (self.speed - c45) * dt / (c64 - c45)
        x_f = x_e + c64 * ft
        if min(x_e, x_f) < 0 or x_e >= tail or ft <= dt:
            return
        if any(v <= self.speed for n, v in rows[floor(5 * x_e) : a - 1]):
            return
        return {
            "t": t,
            "head": head,
            "tail": tail,
            "x_e": x_e,
            "x_d": x_d,
            "x_f": x_f,
            "dt": dt,
            "ft": ft,
            "c12": c12,
            "c23": c23,
            "c45": c45,
            "c64": c64,
            "states": [(k1, q1), (k2, q2), (k3, q3), (k4, q4), (k5, q5), (k6, q6)],
        }

    def update(self, t, start, frames, state, queue):
        if not self.plan:
            if not state["release"]:
                return None
            if t >= state["release"] + 900:
                return []
            self.plan = self.design(t, frames[-1][1])
            if not self.plan:
                return None
            state["wave_plan"] = self.plan
        return self.zone(t)

    def zone(self, t):
        p = self.plan
        elapsed = (t - p["t"]) / 3600
        if elapsed >= p["ft"]:
            return []
        upstream = p["x_e"] + p["c64"] * elapsed
        if elapsed <= p["dt"]:
            downstream = p["head"] + p["c12"] * elapsed
        else:
            downstream = p["x_d"] + p["c45"] * (elapsed - p["dt"])
        return [(floor(5 * upstream), ceil(5 * downstream), self.speed)]


class Measured(Specialist):
    measured = True


def predict_one(write_fd, forecast, t, candidate):
    with os.fdopen(write_fd, "w") as stream:
        result = forecast(t, candidate.zone if candidate else lambda now: [])
        json.dump(result, stream)


def forecasts(forecast, t, candidates):
    # Each child sends only a scalar objective and two queue indicators.
    children, readers = [], []
    for candidate in candidates:
        read_fd, write_fd = os.pipe()
        children.append(fork_run(predict_one, write_fd, forecast, t, candidate))
        os.close(write_fd)
        readers.append(os.fdopen(read_fd))
    try:
        wait(children)
        return [json.load(stream) for stream in readers]
    finally:
        for stream in readers:
            stream.close()


class Rolling:
    monitor = True

    def __init__(self, name):
        self.name = name
        self.speeds = (60, 65, 70, 75, 80, 85)
        self.last = None
        self.selected = None

    def choose(self, t, frames, state):
        options = []
        for speed in self.speeds:
            candidate = Measured(speed, 1950)
            candidate.plan = candidate.design(t, frames[-1][1])
            if candidate.plan:
                options.append(candidate)
        record = {"t": t, "options": [p.speed for p in options]}
        if not options:
            choice = None
        elif self.name == "V5":
            options = [None] + options
            trials = forecasts(self.forecast, t, options)
            for trial, option in zip(trials, options):
                trial["speed"] = option.speed if option else None
                trial["delta_s"] = trial["score_s"] - trials[0]["score_s"]
            record["trials"] = trials
            feasible = [
                i
                for i, trial in enumerate(trials)
                if (trial["last_jam"], trial["remaining_m"])
                <= (trials[0]["last_jam"], trials[0]["remaining_m"])
            ]
            best = min(feasible, key=lambda i: trials[i]["score_s"])
            choice = options[best]
        else:
            # Pick the mildest limit meeting the 300 s wave-resolution target.
            choice = min(options, key=lambda p: (max(0, p.plan["dt"] * 3600 - 300), -p.speed))
        record["selected"] = choice.speed if choice else None
        if choice:
            record["plan"] = choice.plan
        state.setdefault("decisions", []).append(record)
        return choice

    def update(self, t, start, frames, state, queue):
        if state["release"] is None:
            return None
        if t >= state["release"] + 900:
            self.monitor = False
            return []
        if self.last is None or t - self.last >= 30:
            self.selected = self.choose(t, frames, state)
            if self.selected or self.last is not None:
                self.last = t
        return self.selected.zone(t) if self.selected else []


def recovery(doc, cut):
    release = doc["state"]["release"]
    last = 0
    for t, rows in doc["frames"]:
        if t >= release and any(
            b - a >= 2 for a, b in intervals(i for i, (n, v) in enumerate(rows) if n >= 12 and v < cut)
        ):
            last = t + 10 - release
    return last


def simulate(folder, rate, minutes, request, seed):
    # Isolate temporary branch files. Each candidate forecast uses a forked SUMO state.
    if not hasattr(os, "fork"):
        raise RuntimeError("The incident comparison requires a POSIX system with fork().")
    routes = E.Element("routes")
    E.SubElement(
        routes,
        "vType",
        SHARED_VTYPE
        | {
            "id": "v120g1",
            "tau": "1.38",
            "speedFactor": "1.0",
            "lcSpeedGain": "1",
            "lcAssertive": "1",
            "laneChangeModel": "LC2013",
            "maxSpeed": "55.55555556",
            "actionStepLength": "0.5",
        },
    )
    E.SubElement(routes, "route", id="r", edges=" ".join(EDGES))
    plan = {}
    for start, end, flow in ((0, 3300, rate), (3300, 3900, 3000)):
        for _ in range(12 * round((end - start) * flow / 43200)):
            car = str(len(plan))
            departure = round(start * 2) / 2
            plan[car] = (departure, 120)
            E.SubElement(
                routes,
                "vehicle",
                id=car,
                type="v120g1",
                route="r",
                depart=str(departure),
                departLane="free",
                departSpeed="max",
                departPos="base",
            )
            start += 3600 / flow
    write_xml(folder / "routes.xml", routes)
    original = os.getcwd()
    try:
        os.chdir(folder)
        sumo.start(
            [
                "sumo",
                "-n",
                "road.xml",
                "-r",
                "routes.xml",
                "--no-step-log",
                "--no-warnings",
                "--seed",
                str(seed),
                "--step-length",
                "0.5",
                "--eager-insert",
                "--time-to-teleport",
                "-1",
                "--route-steps",
                "0",
            ]
        )
        first = Specialist(70, 1950)
        first.name = "V1"
        execute(
            sumo,
            plan,
            rate,
            seed,
            minutes * 60,
            [first, Rolling("V4"), Rolling("V5")],
            request,
        )
    finally:
        os.chdir(original)

    def load(arm):
        with (folder / (arm + ".json")).open() as f:
            return json.load(f)

    natural = load("incident")
    ref = natural["state"]
    result = []
    for arm in ["V1", "V4", "V5"]:
        case = load(arm) if ref["trigger"] is not None else natural
        state = case["state"]
        actions = sum(bool(z) for _, z in state["commands"])
        decisions = state.get("decisions", [])
        status = (
            "no_trigger"
            if ref["trigger"] is None
            else "active"
            if actions
            else "declined"
            if any(d["options"] for d in decisions)
            else "no_plan"
        )
        base, controlled = recovery(natural, 55), recovery(case, 55)
        saved = ref["delay_h"] - state["delay_h"]
        result.append(
            {
                "demand_veh_h": rate,
                "incident_duration_min": minutes,
                "request_s": request,
                "strategy_id": arm,
                "first_seed": seed,
                "stop_s": ref["stop"],
                "release_s": ref["release"],
                "vehicles": len(plan),
                "residual_congestion": int(base > 0),
                "activated": int(bool(actions)),
                "status": status,
                "limit_duration_s": 10 * actions,
                "natural_recovery_s": base,
                "controlled_recovery_s": controlled,
                "natural_delay_vehicle_h": round(ref["delay_h"], 7),
                "controlled_delay_vehicle_h": round(state["delay_h"], 7),
                "recovery_time_saved_s": base - controlled,
                "delay_saved_vehicle_h": round(saved, 7),
                "both_improved": int(base > controlled and saved > 0),
                "recovery_saved_at_45_s": recovery(natural, 45) - recovery(case, 45),
                "recovery_saved_at_66_s": recovery(natural, 66) - recovery(case, 66),
                "forecast_trials": sum(len(d.get("trials", [])) for d in decisions),
            }
        )
    return result
