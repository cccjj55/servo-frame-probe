"""Audit one CRC-validated stream of uint16 sequence numbers."""
from dataclasses import dataclass
from typing import Iterable, Iterator

from .frame import Frame


@dataclass(frozen=True)
class Event:
    seq: int
    status: str
    skipped: int = 0


def audit(frames: Iterable[Frame]) -> Iterator[Event]:
    """Advance only on forward progress. Exactly half a turn is ambiguous.

    Sequence numbers are mapped to absolute positions in the last half-cycle.
    History is bounded by the 65,536 possible keys. Restart per sender/session.
    """
    high = None
    seen = {}
    for frame in frames:
        seq = frame.seq
        if not 0 <= seq < 65536:
            raise ValueError("expected uint16 sequence number")
        if high is None:
            high = seen[seq] = seq
            yield Event(seq, "start")
            continue

        delta = (seq - high) % 65536
        if delta == 32768:
            yield Event(seq, "ambiguous")
        elif 0 < delta < 32768:
            high += delta
            seen[seq] = high
            status = "gap" if delta > 1 else ("wrap" if seq == 0 else "ok")
            yield Event(seq, status, delta - 1)
        else:
            position = high if not delta else high + delta - 65536
            duplicate = seen.get(seq) == position
            seen[seq] = position
            yield Event(seq, "duplicate" if duplicate else "late")
