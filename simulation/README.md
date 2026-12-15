# 在本机运行 SUMO

[English](README.en.md) · [实验数据与图表](../README_FOR_AI.md)

在仓库根目录使用 Python 3.13。以下命令创建独立环境，安装 SUMO 1.28.0 和 Python 接口，然后运行实验 4 和 5 的小样本。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r simulation/requirements.txt
python simulation/run.py phantom
python simulation/run.py ramp
```

程序自动生成 12 km 三车道路网、发车表和检测器，无需打开图形界面。每条命令在当前目录生成 `output/<实验名>-example.csv`。加上 `--full` 运行下表所列的完整工况，输出 `output/<实验名>-full.csv`。运行成功后替换同名结果，保留仓库中的原表不变。

|命令末尾的实验名|默认示例|加上 `--full`|
|---|---|---|
|[phantom](paired.py) · 实验 4|5700 辆/h，种子 201，两个分支|3000、4800、5700 辆/h × 种子 201–210 × 两分支，共 60 行|
|[ramp](paired.py) · 实验 5|同上|同上，共 60 行|
|[grid](grid.py) · 加塞|6200 辆/h，加塞型 10%，种子 201|16 档需求 × 7 档占比 × 20 个种子，共 2240 行|
|[incident](incident.py) · 事故限速|5700 辆/h，第 810 秒请求停车，占道 5 分钟|90 个事故场景，完整输出 270 行，图表使用其中 180 行|

复用原实验路网时，netconvert 可能提示汇入口 n40 的路口形状与节点坐标相距约 94 m。模型使用指定的道路长度，保留该几何设置以复现历史结果。

## 如何比较实验 4 和 5

按主路需求 `q` 和随机种子 `seed` 配对，分别计算干预组减对照组。两组使用相同的车辆与请求时刻。`delay_h` 是从原始请求到驶出、扣除自由行驶时间后的全系统延误（车·小时），包括入口等待。负差值表示干预节省时间。

- **实验 4** 将 `buffer` 与 `pulse` 比较。第 900 秒，一辆车在 10 秒内降至 30 km/h，再维持 20 秒。第 930 秒，前者让约 600 m 后方的一辆车按前车速度和间距平滑跟驰，后者自由恢复。比较后车速度标准差 `speed_sd`（km/h）、持续拥堵标志 `jam55` 和总延误。干预按时启动，未要求先形成拥堵波。这个版本没有单车固定限速分支。
- **实验 5** 将 `meter` 与 `free` 比较。主路第 8 km 处接入 1 km 匝道，设 400 m 加速车道。300 辆匝道车以 900 辆/h 请求汇入。固定限流每 6 秒放行一辆，另一个分支自由汇入。优先比较 `delay_h`，再看主路和匝道每车平均延误 `main_s`、`ramp_s`（秒），以及 11 km 断面高峰流量 `peak_q`（辆/h）。此版本没有动态匝道控制。

## 复现仓库里的两组数据

```sh
python simulation/run.py grid
python simulation/run.py incident
```

[加塞实验](../ghost-grid-expanded/README.md)的输出列对应 [runs.csv](../ghost-grid-expanded/runs.csv)。[事故限速](../incident-vsl/README.md)的输出列对应 [paired.csv](../incident-vsl/paired.csv)。复算事故图表时，筛选 `strategy_id` 为 `V1`（SPECIALIST）和 `V4`（SPECIALIST-Dynamic）的记录。事故实验需要 macOS 或 Linux 的 `fork()` 复制仿真状态。精简版每个场景只运行表中的首个种子，省去原研究中核验确定性的两次重复。完整批次耗时较长，可先运行示例。

例如，运行实验 5 的全部 60 个分支用 `python simulation/run.py ramp --full`。
