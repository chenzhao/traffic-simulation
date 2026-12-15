# 交通仿真实验数据与图表 · README for AI

[首页](README.md) · [English](README_FOR_AI.en.md) · [数据字典](DATA_DICTIONARY.md) · [机器可读目录](catalog.json) · [复算与重绘](#重绘)

两组 SUMO 实验都使用 12 km 三车道直路。每个实验提供逐次指标、汇总表、中英文矢量图和分析代码。两组实验使用不同的司机模型和拥堵判据，适合在各自实验内比较。

## 事故解除后，限速能否既提前散堵，又减少总延误？

在放行后仍有拥堵的同一批 75 个场景中，平均散堵用时为**自然恢复 479.9 秒、SPECIALIST（V1）445.8 秒、SPECIALIST-Dynamic（V4）385.8 秒**。与自然恢复相比，V4 平均提前散堵 94.1 秒，每场节省总延误 1.126 车·小时。

|双指标改善次数 / 纳入场景数|SPECIALIST（V1）|SPECIALIST-Dynamic（V4）|
|---|---:|---:|
|全部场景|53/90（58.9%）|60/90（66.7%）|
|放行后仍有拥堵|53/75（70.7%）|60/75（80.0%）|
|实际下发限速|53/74（71.6%）|60/70（85.7%）|

双指标改善指同一场事故比自然恢复更早散堵，且全体车辆的累计延误更少。前两行可直接比较两种策略。最后一行仅统计各策略实际下发限速的场景，分母不同。

![不同流量和占道时长下的双改善率。占道 5 或 10 分钟且放行后仍拥堵时，图中两种策略均实现双改善。](incident-vsl/joint_heatmap.svg)

[实验设置与结论](incident-vsl/README.md) · [完整配对数据](incident-vsl/paired.csv) · [三种统计口径](incident-vsl/summary.csv) · [元数据](incident-vsl/metadata.json)

复算图表时，将 `strategy_id` 筛选为 `V1` 和 `V4`，得到 90 个事故场景的 180 行配对记录。

折线图覆盖 75 个有残余拥堵的场景。热力图覆盖全部 90 个场景，结合[限速次数](incident-vsl/activation.csv)区分未干预和已干预但没有收益的情况。

散堵用时和总延误的折线图显示相对自然恢复的降幅。每个事故时刻取相同的 15 个场景，用自然恢复组均值减去限速组均值，再除以自然恢复组均值。散堵图下表列出平均散堵用时（秒），延误图下表列出每个场景的平均总延误（车·小时），含所有车辆在入口的等待时间。热力图仍以秒或车·小时显示绝对收益。

|指标|折线图|热力图|
|---|---|---|
|提前散堵时间|[中文](incident-vsl/recovery_profile.svg) · [English](incident-vsl/recovery_profile.en.svg) · [CSV](incident-vsl/recovery_profile.csv)|[中文](incident-vsl/recovery_heatmap.svg) · [English](incident-vsl/recovery_heatmap.en.svg) · [CSV](incident-vsl/recovery.csv)|
|节省总延误|[中文](incident-vsl/delay_profile.svg) · [English](incident-vsl/delay_profile.en.svg) · [CSV](incident-vsl/delay_profile.csv)|[中文](incident-vsl/delay_heatmap.svg) · [English](incident-vsl/delay_heatmap.en.svg) · [CSV](incident-vsl/delay.csv)|
|双指标改善率|[中文](incident-vsl/joint_profile.svg) · [English](incident-vsl/joint_profile.en.svg) · [CSV](incident-vsl/joint_profile.csv)|[中文](incident-vsl/joint_heatmap.svg) · [English](incident-vsl/joint_heatmap.en.svg) · [CSV](incident-vsl/joint.csv)|

## 接受较小换道间隙的司机增多，会怎样影响交通？

在 **6000–6400 辆/h** 五档需求下，加塞型司机目标占比从 0% 提高到 30% 时，平均断面流量从 **6186 降至 5373 辆/h**，拥堵波发生率从 **3% 升至 93%**。更高需求下，入口积压可能使路内流量与成波率同时下降。

![加塞型司机目标占比与拥堵波发生率，误差线表示 95% 置信区间。](ghost-grid-expanded/wave_profile.svg)

[实验设置与结论](ghost-grid-expanded/README.md) · [2240 次仿真指标](ghost-grid-expanded/runs.csv) · [入口积压次数](ghost-grid-expanded/backlog.csv) · [元数据](ghost-grid-expanded/metadata.json)

|指标|折线图|热力图|
|---|---|---|
|断面流量|[中文](ghost-grid-expanded/flow_profile.svg) · [English](ghost-grid-expanded/flow_profile.en.svg) · [CSV](ghost-grid-expanded/flow_profile.csv)|[中文](ghost-grid-expanded/flow_heatmap.svg) · [English](ghost-grid-expanded/flow_heatmap.en.svg) · [CSV](ghost-grid-expanded/flow.csv)|
|拥堵波发生率|[中文](ghost-grid-expanded/wave_profile.svg) · [English](ghost-grid-expanded/wave_profile.en.svg) · [CSV](ghost-grid-expanded/wave_profile.csv)|[中文](ghost-grid-expanded/wave_heatmap.svg) · [English](ghost-grid-expanded/wave_heatmap.en.svg) · [CSV](ghost-grid-expanded/wave.csv)|

## 重绘

在仓库根目录使用 Python 3.13。校验只需标准库。可选的复算步骤从两份逐次指标重建所有汇总 CSV。仓库支持复算统计结果和重绘 20 张 SVG，[本地运行指南](simulation/README.md)提供 SUMO 示例和完整批次命令。路网与发车表在运行时生成。

绘图时 macOS 自动加载宋体。其他系统可设置环境变量 `CJK_FONT` 指向中文 TTF 文件，或安装 Noto Sans CJK SC。

```sh
python3 validate.py
python3 tables.py  # 可选，仅覆盖汇总表
python3 -m pip install -r requirements-plot.txt
python3 ghost-grid-expanded/figures.py
python3 incident-vsl/figures.py
python3 validate.py
```
