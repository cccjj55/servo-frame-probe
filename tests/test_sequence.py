from tools.frame import encode, iter_frames
from tools.sequence import audit


def events(*values):
    blob = b''.join(encode(s, 0x7f) for s in values)
    return list(audit(iter_frames(blob)))


def test_valid_crc_does_not_rule_out_duplicates():
    assert [e.status for e in events(9, 9, 10)] == ['start', 'duplicate', 'ok']


def test_wrap_is_forward_progress():
    assert [e.status for e in events(65534, 65535, 0, 1)] == ['start', 'ok', 'wrap', 'ok']


def test_gap_across_wrap_and_late_duplicate_leave_frontier_unchanged():
    result = events(65534, 1, 0, 0, 2)
    assert [e.status for e in result] == ['start', 'gap', 'late', 'duplicate', 'ok']
    assert [e.skipped for e in result] == [0, 2, 0, 0, 0]


def test_half_turn_cannot_set_direction():
    assert [e.status for e in events(1, 32769, 2)] == ['start', 'ambiguous', 'ok']


def test_crc_corruption_leaves_a_gap_before_resync():
    bad = bytearray(encode(11, 0x7f))
    bad[-1] ^= 1
    rows = list(audit(iter_frames(encode(10, 0x7f) + bad + encode(12, 0x7f))))
    assert len(rows) == 2 and rows[-1].skipped == 1
