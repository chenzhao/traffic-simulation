# Variable speed limits and recovery after an incident

[中文版](README.md) · [All experiments](../README_FOR_AI.en.md)

Across 75 incidents with congestion after reopening, **SPECIALIST-Dynamic (V4) cleared congestion 60.0 seconds sooner on average than SPECIALIST (V1)**. Compared with uncontrolled recovery, V4 shortened recovery and reduced total delay in 60 cases (80.0%), compared with 53 cases (70.7%) for V1.

| Strategy | Mean recovery time (s) | Time saved (s) | Delay saved (vehicle-hours) | Both improved | Delay increased |
|---|---:|---:|---:|---:|---:|
|Natural recovery|479.9|—|—|—|—|
|V1 · SPECIALIST|445.8|34.1|0.928|53/75|14/75|
|V4 · SPECIALIST-Dynamic|385.8|94.1|1.126|60/75|6/75|

For 5- and 10-minute blockages, both controllers improved both outcomes in all 50 cases with residual congestion. For 20-minute blockages, V1 did so in 3 of 25 cases and V4 in 10 of 25. Neither achieved both gains in the 10 cases with a 20-minute blockage and demand of 5,700 or 6,000 vehicles per hour.

[Paired observations](paired.csv) · [Cohort summary](summary.csv) · [Metadata](metadata.json) · [Data dictionary](../DATA_DICTIONARY.md)

## Which cases count?

The table above uses `residual_congestion`. The same 60 joint improvements for V4 yield **60/90 (66.7%)** over all cases, **60/75 (80.0%)** for residual congestion, and **60/70 (85.7%)** when V4 applied a limit. Only the first two groups hold the set of cases fixed across controllers. The final group depends on the controller's decision.

Recovery time starts when the blocked lane reopens. The recovery chart lists these times by incident command time. Each heatmap shows the untreated baseline in the left panel. The recovery heatmap also gives each policy's actual recovery time in parentheses below the seconds saved. See the [time profiles](recovery_profile.csv) and [demand and duration groups](recovery.csv).

![Mean recovery time saved across six demand levels and three durations.](recovery_heatmap.en.svg)

## Two speed limit strategies

V1, V4 and the uncontrolled baseline share the same traffic state up to reopening. Control can begin only after the lane reopens. SPECIALIST-Dynamic is the name used here for the adaptive version.

- **V1 · SPECIALIST adaptation** executes a single plan using a 70 km/h limit and a fixed wave speed of −18 km/h at the downstream end of the queue.
- **V4 · SPECIALIST-Dynamic** estimates wave speeds from observed densities. It considers limits from 60 to 85 km/h in steps of 5 km/h. It chooses the highest feasible limit expected to dissipate the wave within 300 seconds. If all take longer, it chooses the fastest predicted recovery. It replans every 30 seconds after activation.

## Figures and data

Filter `paired.csv` to `strategy_id` values `V1` and `V4` to reproduce the figures. The 180 selected rows cover 90 incidents. Each pair shares a single uncontrolled baseline.

For recovery time and total delay, each line chart shows the percentage reduction relative to natural recovery. For each incident time, divide the difference in means by the uncontrolled mean across the same 15 cases. The recovery table shows mean recovery time in seconds. The delay table shows mean total vehicle-hours of delay per scenario, including entry waits. Heatmaps show absolute gains in seconds or vehicle-hours.

| Metric | Line chart | Heatmap |
|---|---|---|
|Reduction in recovery time|[English](recovery_profile.en.svg) · [中文](recovery_profile.svg) · [CSV](recovery_profile.csv)|[English](recovery_heatmap.en.svg) · [中文](recovery_heatmap.svg) · [CSV](recovery.csv)|
|Total delay saved|[English](delay_profile.en.svg) · [中文](delay_profile.svg) · [CSV](delay_profile.csv)|[English](delay_heatmap.en.svg) · [中文](delay_heatmap.svg) · [CSV](delay.csv)|
|Share improving both outcomes|[English](joint_profile.en.svg) · [中文](joint_profile.svg) · [CSV](joint_profile.csv)|[English](joint_heatmap.en.svg) · [中文](joint_heatmap.svg) · [CSV](joint.csv)|

- **Line charts** use the incident command time `request_s` in seconds. Each point gives equal weight to 15 cases covering five demand levels from 4,800 to 6,000 vehicles per hour and three blockage durations. Each had residual congestion in the uncontrolled branch after reopening. Both plotted controllers use the same denominator, including cases without any intervention.
- **Heatmaps** cover all 90 cases. The field `demand_veh_h` gives entry demand across three lanes in vehicles per hour, and `incident_duration_min` gives the blockage duration. Each cell covers five command times. The field `n_cases` counts cases. In the [activation table](activation.csv), `n_active` counts cases where the controller applied a speed limit. A gray dash means no activation. A triangle means partial activation across the five times. Cases without intervention contribute zero gains. At 3,000 vehicles per hour there was no residual congestion. With 6,000 vehicles per hour and a 20-minute blockage, V4 found no feasible plan.
- **Gains** equal the uncontrolled outcome minus the controlled outcome. Positive values indicate improvement. The fields `recovery_time_saved_s` and `delay_saved_vehicle_h` report the mean reduction in recovery time in seconds and mean total delay saved in vehicle-hours. The field `n_joint` counts cases with two strictly positive gains in the same case. The field `joint_rate` stores that share from 0 to 1. Figures show percentages. The two mean gains alone cannot determine the share.

## Experimental design

- **Road and drivers.** SUMO 1.28.0 uses a 0.5 s step on a straight, three-lane, 12 km road. All drivers use Krauss car following and LC2013 lane changing, with a desired speed of 120 km/h, a 1.38 s headway, 5 m vehicles, a 2.5 m minimum gap, `sigma=0` and `speedDev=0`.
- **Demand and blockage.** Demand is 3,000, 4,800, 5,200, 5,500, 5,700 or 6,000 vehicles per hour for the first 3,300 s. Departures continue at 3,000 vehicles per hour until about 3,900 s. The simulation runs until every vehicle arrives. The command is issued at 810, 900, 1,130, 1,440 or 1,800 s. A vehicle stops 14–16 s later in the right lane at 8.999 km for 5, 10 or 20 minutes. Recovery from late, long incidents can extend past the change in demand.
- **Measurement.** The full road is sampled every 10 s. Congestion requires two adjacent 200 m cells, each containing at least 12 vehicles at a mean speed below 55 km/h. Recovery runs from reopening to the sample after the last congested observation, or zero if no congestion remains after reopening. Total delay sums time from requested departure to arrival, including entry waiting, minus the time to travel 11,995 m at 120 km/h for each vehicle.
- **Replication.** Three paired seeds per case give 270 tasks across 90 cases. All three outputs within each case matched after removing the seed identifier. Each case counts once. The figures summarize these deterministic scenarios without confidence intervals from duplicate trajectories.

## Scope and limits

Count each combination of demand, blockage duration and command time once. The time of the incident influences which vehicle stops, the traffic state and the time until demand falls. Results apply to this homogeneous driver model and fixed incident location.

Follow the [reproduction instructions](../README_FOR_AI.en.md#reproduce-the-figures) to render both languages with [figures.py](figures.py).
