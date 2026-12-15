# Traffic simulation data and figures · README for AI

[Home](README.en.md) · [中文](README_FOR_AI.md) · [Data dictionary](DATA_DICTIONARY.md) · [Machine-readable catalog](catalog.json) · [Reproduction](#reproduce-the-figures)

Two SUMO experiments on a 12 km, three-lane road. Each study includes observations, summaries, bilingual vector figures and the code to reproduce the analysis. The driver models and congestion definitions differ between studies.

## Can speed limits clear a queue sooner and reduce total delay?

In the same 75 cases with congestion after reopening, mean recovery time was **479.9 s without additional limits, 445.8 s with SPECIALIST (V1) and 385.8 s with SPECIALIST-Dynamic (V4)**. Relative to uncontrolled recovery, V4 cut recovery time by 94.1 s and saved 1.126 vehicle-hours of total delay per case on average.

| Cases included | SPECIALIST (V1) | SPECIALIST-Dynamic (V4) |
|---|---:|---:|
| All 90 cases | 53/90 (58.9%) | 60/90 (66.7%) |
| Residual congestion | 53/75 (70.7%) | 60/75 (80.0%) |
| Speed limit applied | 53/74 (71.6%) | 60/70 (85.7%) |

Both outcomes improved when the same case had faster recovery and less total delay than its uncontrolled baseline. The first two rows use matched cases. The last row includes only cases in which each controller applied a limit.

![Joint success by demand and blockage duration. Both plotted strategies improve both outcomes after 5 or 10 minutes with residual congestion.](incident-vsl/joint_heatmap.en.svg)

[Study and definitions](incident-vsl/README.en.md) · [Full paired data](incident-vsl/paired.csv) · [Three populations](incident-vsl/summary.csv) · [Metadata](incident-vsl/metadata.json)

To reproduce the charts, select `strategy_id` values `V1` and `V4`. This gives 180 paired rows across 90 distinct incidents.

Line charts use the 75 cases with residual congestion. Heatmaps cover all 90. [Activation counts](incident-vsl/activation.csv) distinguish inactive cells from interventions with zero gain.

For recovery time and total delay, each line chart shows the percentage reduction relative to natural recovery. For each incident time, divide the difference in means by the uncontrolled mean across the same 15 cases. The recovery table shows mean recovery time in seconds. The delay table shows mean total vehicle-hours of delay per scenario, including entry waits. Heatmaps show absolute gains in seconds or vehicle-hours.

| Metric | Line chart | Heatmap |
|---|---|---|
|Reduction in recovery time|[English](incident-vsl/recovery_profile.en.svg) · [中文](incident-vsl/recovery_profile.svg) · [CSV](incident-vsl/recovery_profile.csv)|[English](incident-vsl/recovery_heatmap.en.svg) · [中文](incident-vsl/recovery_heatmap.svg) · [CSV](incident-vsl/recovery.csv)|
|Total delay saved|[English](incident-vsl/delay_profile.en.svg) · [中文](incident-vsl/delay_profile.svg) · [CSV](incident-vsl/delay_profile.csv)|[English](incident-vsl/delay_heatmap.en.svg) · [中文](incident-vsl/delay_heatmap.svg) · [CSV](incident-vsl/delay.csv)|
|Share improving both outcomes|[English](incident-vsl/joint_profile.en.svg) · [中文](incident-vsl/joint_profile.svg) · [CSV](incident-vsl/joint_profile.csv)|[English](incident-vsl/joint_heatmap.en.svg) · [中文](incident-vsl/joint_heatmap.svg) · [CSV](incident-vsl/joint.csv)|

## How does accepting smaller gaps affect traffic?

At **6,000–6,400 vehicles per hour**, raising the target share of drivers accepting smaller gaps from 0% to 30% reduced mean midpoint flow from **6,186 to 5,373 vehicles per hour**. Wave incidence rose from **3% to 93%**. At higher demand, persistent entry queues can reduce observed flow and wave incidence together.

![Wave incidence by driver mix, with 95% confidence intervals.](ghost-grid-expanded/wave_profile.en.svg)

[Study and definitions](ghost-grid-expanded/README.en.md) · [2,240 runs](ghost-grid-expanded/runs.csv) · [Entry queues](ghost-grid-expanded/backlog.csv) · [Metadata](ghost-grid-expanded/metadata.json)

| Metric | Line chart | Heatmap |
|---|---|---|
| Midpoint flow | [English](ghost-grid-expanded/flow_profile.en.svg) · [中文](ghost-grid-expanded/flow_profile.svg) · [CSV](ghost-grid-expanded/flow_profile.csv) | [English](ghost-grid-expanded/flow_heatmap.en.svg) · [中文](ghost-grid-expanded/flow_heatmap.svg) · [CSV](ghost-grid-expanded/flow.csv) |
| Congestion wave incidence | [English](ghost-grid-expanded/wave_profile.en.svg) · [中文](ghost-grid-expanded/wave_profile.svg) · [CSV](ghost-grid-expanded/wave_profile.csv) | [English](ghost-grid-expanded/wave_heatmap.en.svg) · [中文](ghost-grid-expanded/wave_heatmap.svg) · [CSV](ghost-grid-expanded/wave.csv) |

## Reproduce the figures

Use Python 3.13 from the repository root. Validation uses the standard library. The optional rebuild regenerates aggregate CSVs from the two observation files. These scripts reproduce the analysis and 20 SVGs. The [local simulation guide](simulation/README.en.md) covers examples and full sweeps. The runner generates networks and departures at runtime.

On macOS the plotting scripts load Songti. Elsewhere, set `CJK_FONT` to a Chinese TTF or install Noto Sans CJK SC.

```sh
python3 validate.py
python3 tables.py  # Optional. Overwrites aggregate tables only.
python3 -m pip install -r requirements-plot.txt
python3 ghost-grid-expanded/figures.py
python3 incident-vsl/figures.py
python3 validate.py
```
