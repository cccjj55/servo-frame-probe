# Servo frame protocol

Each little-endian frame occupies 8 bytes plus the payload. The fixed header lets a receiver resume scanning after corruption.

```text
Offset  Bytes  Field
0       2      Header = 0xAA 0x55
2       2      Sequence number, uint16 with wraparound
4       1      Command, uint8
5       1      Payload length N, uint8 (0 to 32)
6       N      Payload
6+N     2      CRC-16/CCITT-FALSE covering the sequence number through the payload
```

## Sequence validation

The CRC detects bit errors in the protected fields, including the sequence number. An intact retransmission still passes the CRC.

[`tools.sequence.audit`](../tools/sequence.py) tracks CRC-validated frames from a single sender during one session. It computes `d = (seq - high) % 65536` relative to the latest forward position `high`.

| Delta | Interpretation |
| --- | --- |
| 0 | Duplicate of the latest forward sequence number |
| 1 | Normal progress, with 65535 → 0 marked as a wrap |
| 2–32767 | Forward gap with `d - 1` positions missing at the time of arrival |
| 32768 | Ambiguous direction, leaving the position unchanged |
| 32769–65535 | Look back over the previous half-cycle. A previously seen position is a duplicate. An unseen one is late. |

A late arrival may fill an earlier gap. Restart the audit after a reboot, a change of sender or a break longer than half the sequence space.

## Commands

| ID | Command | Payload | Direction |
| --- | --- | --- | --- |
| 0x01 | `SET_TARGET` | f32 target position (rad) | Host to controller |
| 0x02 | `SET_GAINS` | f32 kp, f32 ki, f32 kd | Host to controller |
| 0x03 | `SET_MODE` | u8 (0 idle, 1 position, 2 velocity) | Host to controller |
| 0x10 | `TELEMETRY` | f32 pos, f32 vel, f32 iq | Controller to host |
| 0x7F | `NOP` | Empty | Both directions for keepalive and link checks |

## Bandwidth budget

A 12-byte payload produces a 20-byte frame. At 1 kHz, one direction requires 20 kB/s. A 115200-baud 8N1 serial link offers at most 11.52 kB/s, below this target. Both figures are theoretical.

## Parser limits

[`iter_frames`](../tools/frame.py) scans a complete byte record. If the header, length or CRC is invalid, the parser resumes one byte later. It skips incomplete trailing frames. Callers reading in chunks must buffer partial frames across chunk boundaries.
