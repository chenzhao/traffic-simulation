# 数据字典 · Data dictionary

[中文首页](README.md) · [English overview](README.en.md) · [catalog.json](catalog.json) · [Incident metadata](incident-vsl/metadata.json) · [Gap acceptance metadata](ghost-grid-expanded/metadata.json)

从 `catalog.json` 找到实验，再读对应 `metadata.json`。其中 `tables` 定义每张表的列、行数、主键和样本范围，`fields` 定义类型、单位及取值约束，`figures` 给出中英文图片、说明和来源。根目录的路径从仓库根开始，元数据内的文件名从所属实验目录开始。

Start with the catalog, then read each study's metadata. Resolve catalog paths at the root and filenames in metadata beside that file. Use `tables` for keys and populations, `fields` for definitions and units, and `figures` for chart descriptions and sources. CSVs are UTF-8 with headers. Flags use 0 or 1. Shares ending in `_pct` use percentages. Rates ending in `_rate` use fractions. Zero is a measured value.

## 选择数据表 · Choose the right table

|文件 / File|每行代表 / Row unit|主键 / Primary key|
|---|---|---|
|[paired.csv](incident-vsl/paired.csv)|同一事故下的一种策略与自然恢复对照 / One matched controller comparison|demand_veh_h, incident_duration_min, request_s, strategy_id|
|[summary.csv](incident-vsl/summary.csv)|一种策略和一种统计口径 / One strategy and population|strategy_id, cohort|
|[runs.csv](ghost-grid-expanded/runs.csv)|一次仿真 / One run|demand_veh_h, aggressive_share_pct, seed|

两份逐次指标为复算输入。`python3 tables.py` 从它们生成 13 份汇总表。`python3 validate.py` 只读校验。多张汇总表可以描述同一批数据，不能把它们纵向拼接后当成新增样本。

Use the two observation tables as inputs. Run `python3 tables.py` to rebuild 13 aggregate tables and `python3 validate.py` for read-only checks. Aggregates overlap. Never pool them as independent observations.

## 事故限速 · Incident recovery

- **场景 / Case** — 需求、占道时长、事故指令时刻三项唯一确定一个场景。Each case has a shared baseline. The full CSV has 270 rows. Filtering to the two plotted strategies gives 180 rows for 90 cases. Three identical seed replicas count once. `first_seed` records the first seed.
- **策略 / Strategies** — 图表仅比较 V1（SPECIALIST）和 V4（SPECIALIST-Dynamic）。Filter to `V1` and `V4` for all figure comparisons. The remaining rows are retained for reproducibility.
- **折线图降幅 / Percentage reductions** — `recovery_saved_pct` 和 `delay_saved_pct` 以百分数记录。Each is 100 × (1 − controlled mean / natural mean) over the same 15 cases at each command time.
- **收益 / Gains** — 自然恢复减控制，正数表示改善。Recovery gain is in seconds. Delay gain sums vehicle-hours across the entire fleet including entry waiting. Baseline and controlled delays are rounded separately. Use the stored gain for comparisons.
- **双改善 / Joint improvement** — 每对先判断两项是否都严格为正，再计数。Count `both_improved` where both gains are strictly positive. Divide by `n_cases`. A zero gain fails the joint test.
- **未干预 / No intervention** — `no_trigger` 未触发，`no_plan` 无可行计划，`declined` 有候选但未采用。When no limit is issued both gains are zero. Gray dashes mark cells with zero activations. A triangle indicates partial activation.
- **口径 / Cohorts** — `all` 包含全部 90 场，`residual_congestion` 保留自然恢复耗时大于零的 75 场，`activated` 仅保留该策略执行限速的场景。For comparisons on identical cases select either of the first two populations. Activation is strategy-dependent. The populations overlap.
- **图表 / Figures** — 热力图按需求、占道时长、策略汇总，每格 5 场。折线图按指令时刻、策略汇总，每点 15 场。Heatmaps use `all`. Profiles use `residual_congestion`.

## 换道间隙 · Gap acceptance

- `aggressive_share_pct` 是目标占比，`actual_share_pct` 为实际分配占比。The first is the target driver mix. The second reflects the final partial departure block.
- `flow_veh_h` 为 6 km 断面三车道合计流量。`entered_veh_h` 为入口流量。Midpoint flow and entry flow measure different locations. Each ten-minute count is multiplied by six.
- `wave_detected` 表示该次是否有符合条件的传播波。Each run contributes at most one event. `wave_rate` is the share of runs with one or more qualifying waves.
- `persistent_backlog` 表示是否持续入口积压。Dots indicate at least 11 affected runs out of 20. Vehicles waiting outside the road cannot contribute to observed waves.
- 热力图每格 20 次。折线图每点覆盖 5 档需求和 20 个种子，共 100 次。Heatmaps use all 16 demands. Profiles average the five lowest demands per seed and bootstrap 20 paired seeds. Columns ending in `_low` and `_high` give 95% confidence limits.

## 旧列名对照 · Migrating existing CSV readers

第 2 版保留文件名，调整了绘图 CSV 的列名。完整映射见两个元数据文件的 `legacy_columns`。Version 2 keeps the original chart data filenames. Update column selectors as follows. Interval suffixes remain unchanged.

|旧列名 / Before|新列名 / After|
|---|---|
|q|demand_veh_h|
|p|aggressive_share_pct|
|flow, flow_h|flow_veh_h|
|wave, backlog|wave_rate, n_backlog|
|n, seeds (gap acceptance)|n_runs, n_seeds|
|minutes, arm|incident_duration_min, strategy_id|
|n, active (incident)|n_cases, n_active|
|earlier_s, saved_h|recovery_time_saved_s, delay_saved_vehicle_h|
|joint|joint_rate|
