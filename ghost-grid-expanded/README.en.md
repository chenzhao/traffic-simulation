# Gap acceptance, midpoint flow and congestion waves

[中文版](README.md) · [Figures and data](../README_FOR_AI.en.md)

At 6,000–6,400 vehicles per hour, moving from 0% to 30% of drivers accepting smaller gaps reduced average midpoint flow by **813.54 vehicles per hour (13.2%)**. The share of runs producing a wave increased by **90 percentage points**.

| Target share | Mean flow (veh/h) | Wave incidence |
|---:|---:|---:|
| 0% | 6,186.18 | 3% |
| 10% | 5,849.82 | 58% |
| 20% | 5,503.38 | 92% |
| 30% | 5,372.64 | 93% |

[2,240 observations](runs.csv) · [Metadata](metadata.json) · [Data dictionary](../DATA_DICTIONARY.md)

![Midpoint flow across 16 demands and seven shares. Dots flag frequent entry queues.](flow_heatmap.en.svg)

## Figures and data

| Metric | Line chart | Heatmap |
|---|---|---|
|Midpoint flow|[English](flow_profile.en.svg) · [中文](flow_profile.svg) · [CSV](flow_profile.csv)|[English](flow_heatmap.en.svg) · [中文](flow_heatmap.svg) · [CSV](flow.csv)|
|Wave incidence|[English](wave_profile.en.svg) · [中文](wave_profile.svg) · [CSV](wave_profile.csv)|[English](wave_heatmap.en.svg) · [中文](wave_heatmap.svg) · [CSV](wave.csv)|

- **Line charts** assign equal weight to five demands from 6,000 to 6,400 veh/h. Each point covers 100 runs. We averaged the five demands for each seed and resampled 20 seed means with replacement 10,000 times for 95% intervals. The same 20 seeds (201–220) and desired speed sequences pair driver mixes at each demand.
- **Heatmaps** cover 16 demands and seven shares, with 20 runs per cell. Green means higher flow. Red means higher wave incidence. A dot means a persistent [entry queue](backlog.csv) in at least 11 runs.
- **Units.** `aggressive_share_pct` stores percentages (0 to 30). `wave_rate` stores fractions (0 to 1). Flow is measured across all three lanes at 6 km in vehicles per hour.

## Experimental design

- **Road and demand.** The motorway is straight, 12 km long and three lanes wide, with no ramps or incidents. Entry demand ranges from 6,000 to 7,500 vehicles per hour in increments of 100. Vehicles can enter an available lane every 0.5 seconds and exit freely.
- **Driver mix.** Each shuffled block of 80 vehicles contains 20 drivers at each desired speed of 110, 120, 130 and 144 km/h. The share accepting smaller gaps ranges from 0% to 30% in five-percentage-point increments. Each speed group receives the same target share. The final block is truncated to meet demand.
- **Vehicle behavior.** All vehicles use the Intelligent Driver Model (IDM) with a 1 s time headway, maximum acceleration of 1 m/s², normal deceleration of 4.5 m/s², a length of 5 m and a minimum standstill gap of 2.5 m. The LC2013 lane-change model uses `lcSpeedGain=2` throughout. Standard drivers have `lcAssertive=1` and drivers accepting smaller gaps have `lcAssertive=2`. This affects acceptable gaps both ahead and behind. Drivers decide whether to change lanes.
- **Measurement.** SUMO 1.28.0 uses 0.5 s steps. Each run has a 600 s warm-up and a 600 s observation period. Multiplying the three-lane count at 6 km by six gives hourly flow. Persistent entry queue growth requires at least 10 additional waiting vehicles in each five-minute half and at least 3% fewer entries than requested over the entire observation period.
- **Wave detection.** We sample the 2–10 km section every 5 s. A low-speed region spans at least two adjacent 200 m cells, each with at least 12 vehicles and a mean speed below 55 km/h. To count as a wave, the region must remain spatially connected across consecutive samples for at least 60 s. Its upstream tail must move at least 300 m upstream overall, which requires a shift of at least 400 m on this grid.

## Scope and limits

The model changes accepted gaps. Drivers still decide when to change lanes, including in the 0% group. At high demand, vehicles may queue outside the measured road. Read incidence together with throughput and entry backlog. The intervals describe variation across simulated seeds.

See [reproduction instructions](../README_FOR_AI.en.md#reproduce-the-figures) for [figures.py](figures.py).
