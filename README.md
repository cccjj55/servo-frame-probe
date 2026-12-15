# Servo frame probe

This offline tool decodes binary servo logs, checks 16-bit sequence numbers and measures cycle jitter. All eight frames in the synthetic replay passed CRC validation. The sequence audit still found **one duplicate, one late arrival and one unresolved gap**.

![Sequence events for eight synthetic frames and P99 jitter from a separate generated timing log](docs/link_audit.png)

[Reproduce the audit](#reproduce-the-audit) · [Event log](docs/link_audit.json) · [Frame protocol](docs/protocol.md) · [Sequence tests](tests/test_sequence.py)

## Sequence audit

```text
65534 → 65535 → 0 → 1 → 1 → 4 → 3 → 5
```

The counter wraps normally from 65535 to 0. The second 1 repeats a valid frame. When 4 arrives, both 2 and 3 are missing. Frame 3 arrives late. The log ends without frame 2 and cannot establish the cause.

| Component | Behavior |
| --- | --- |
| [Frame parser](tools/frame.py) | Finds the header, checks length and CRC-16/CCITT-FALSE, then resumes scanning after invalid frames. |
| [Sequence tracker](tools/sequence.py) | Uses 16-bit modular arithmetic to detect wraps, duplicates, forward gaps and late arrivals. A half-cycle jump has ambiguous direction. |
| [Timing analysis](tools/jitter_report.py) | Reports P50, P90, P99 and maximum absolute cycle error relative to a target period, plus P99 computation time. |

The lower chart uses a separate [synthetic log](sample_jitter.csv) of 15,000 cycles with a 1 ms target. The labels `cfs`, `fifo` and `rt` identify [noise parameters](tools/make_sample_csv.py). The data cannot establish STM32 timing, OS scheduling performance or end-to-end latency.

## Reproduce the audit

```bash
python -m pip install pytest matplotlib
python -m pytest tests -q
python tools/jitter_report.py sample_jitter.csv --target-us 1000
python -m tools.link_audit
```

## Read a binary capture

Run a separate audit for each sender and boot session.

```python
from pathlib import Path
from tools.frame import iter_frames
from tools.sequence import audit

for event in audit(iter_frames(Path("capture.bin").read_bytes())):
    print(event.seq, event.status, event.skipped)
```

## Related projects

- [Warehouse navigation and mission state machine for ROS 2 Humble](https://github.com/cccjj55/nav2-mission-fsm)
- [Simulation and control benchmark evidence](https://github.com/cccjj55/sim-claims-ledger)

## License

MIT
