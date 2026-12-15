# Run SUMO locally

[中文版](README.md) · [Data and figures](../README_FOR_AI.en.md)

From the repository root, use Python 3.13 to create an environment, install SUMO 1.28.0 and its Python bindings, and run small examples of experiments 4 and 5.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r simulation/requirements.txt
python simulation/run.py phantom
python simulation/run.py ramp
```

The runner builds a 12 km motorway with three lanes, departure schedules and detectors in a temporary directory. No GUI is needed. Examples write `output/<experiment>-example.csv`. Add `--full` to run the sweep below and write `output/<experiment>-full.csv`. Successful runs replace the corresponding output file. The published tables stay unchanged.

|Experiment|Default example|With `--full`|
|---|---|---|
|[phantom](paired.py) · experiment 4|5,700 veh/h, seed 201, two arms|3,000, 4,800 and 5,700 veh/h × seeds 201–210 × two arms, 60 rows|
|[ramp](paired.py) · experiment 5|Same as above|Same as above, 60 rows|
|[grid](grid.py) · gap acceptance|6,200 veh/h, 10% accepting smaller gaps, seed 201|16 demands × 7 driver shares × 20 seeds, 2,240 rows|
|[incident](incident.py) · variable speed limits|5,700 veh/h, stop requested at 810 s for 5 minutes|90 scenarios, 270 output rows, 180 used in figures|

With the original network, netconvert may report that the shape of junction n40 is about 94 m from its assigned position. The model specifies road lengths explicitly and preserves this geometry for reproducibility.

## Compare experiments 4 and 5

Match rows by mainline demand `q` and `seed`. Subtract the control value from the intervention value. Each pair uses identical vehicles and request times. System delay `delay_h` sums the time from each original request to exit minus free-flow travel time, including entry waits, in vehicle-hours. A negative difference indicates a time saving.

- **Experiment 4** compares `buffer` with `pulse`. At 900 s one vehicle slows to 30 km/h over 10 s and holds that speed for 20 s. At 930 s the buffer arm smooths the speed of one vehicle about 600 m upstream using its leader's speed and gap. The control recovers freely. Compare follower speed variability `speed_sd` (km/h), sustained congestion `jam55` and total delay. The intervention starts on schedule regardless of whether a wave has formed. This version has no fixed speed cap arm for a single car.
- **Experiment 5** compares `meter` with `free`. A 1 km ramp joins at km 8 with a 400 m acceleration lane. There are 300 ramp requests at 900 veh/h. The gate releases one vehicle every 6 s in the metered arm. The control allows free entry. Compare `delay_h` first, then mean delays on the mainline and ramp (`main_s`, `ramp_s`, in seconds) and peak flow at km 11 (`peak_q`, veh/h). This version has no adaptive ramp metering.

## Reproduce the two published datasets

```sh
python simulation/run.py grid
python simulation/run.py incident
```

The [gap acceptance experiment](../ghost-grid-expanded/README.en.md) uses the columns of [runs.csv](../ghost-grid-expanded/runs.csv). The [incident experiment](../incident-vsl/README.en.md) uses the columns of [paired.csv](../incident-vsl/paired.csv). For the incident figures, select `strategy_id` values `V1` (SPECIALIST) and `V4` (SPECIALIST-Dynamic). The incident experiment needs `fork()` on macOS or Linux to branch from a common simulation state. This compact version runs each scenario with its first seed and skips the two additional determinism checks in the original study. Full sweeps can take a long time.

For example, run `python simulation/run.py ramp --full` for all 60 ramp runs.
