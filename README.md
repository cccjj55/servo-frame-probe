# 伺服链路回放 · Servo frame probe

**为什么校验全部通过，控制日志里仍然少了一帧？** 假设上位机在回放关节伺服日志时，连续看到两条序号 1。即使两份数据的 CRC 都正确，也需要判断这条指令是否重复到达。

![8 个合成帧的序号诊断与独立合成计时样本的 P99 抖动](docs/link_audit.png)

[逐帧诊断 JSON](docs/link_audit.json) · [帧协议](docs/protocol.md) · [序号审计](tools/sequence.py) · [回归测试](tests/test_sequence.py)

## 如何读这段回放

合成序列 `65534 → 65535 → 0 → 1 → 1 → 4 → 3 → 5` 的八帧都通过 CRC。序号从 65535 到 0 正常回绕，第二次出现 1 是重复。收到 4 时暂缺 2 和 3，随后 3 迟到。**记录结束时仍未看到 2**，仅凭日志无法断定原因。

| 我实现的检查 | 输入与输出 |
| --- | --- |
| [帧解析与重新同步](tools/frame.py) | 搜索帧头，检查长度和 CRC-16/CCITT-FALSE，坏帧后继续解析 |
| [序号连续性](tools/sequence.py) | 用 16 位模运算识别回绕、重复、前向缺口与迟到。正好相差半圈时返回方向不明 |
| [周期分析](tools/jitter_report.py) | 按目标周期计算绝对误差，输出 P50、P90、P99、最大值及计算时间 P99 |

图下半部分独立使用 [合成 CSV](sample_jitter.csv)，共 15,000 个周期。`cfs`、`fifo` 和 `rt` 是[生成器](tools/make_sample_csv.py)中的三组噪声参数名。目标周期为 1 ms，未采集 STM32 或操作系统调度实测数据，也未测量端到端时延。

## 复现

```bash
python -m pip install pytest matplotlib
python -m pytest tests -q
python tools/jitter_report.py sample_jitter.csv --target-us 1000
python -m tools.link_audit
```

读取自己的离线二进制日志时，每个发送端、每次开机分别审计。

```python
from pathlib import Path
from tools.frame import iter_frames
from tools.sequence import audit

for event in audit(iter_frames(Path("capture.bin").read_bytes())):
    print(event.seq, event.status, event.skipped)
```

## 相关

- [nav2-mission-fsm](https://github.com/cccjj55/nav2-mission-fsm) — ROS 2 Humble 仓储自主导航与解耦任务状态机
- [sim-claims-ledger](https://github.com/cccjj55/sim-claims-ledger) — 具身仿真吞吐与控制声明核验账本

## License

MIT
