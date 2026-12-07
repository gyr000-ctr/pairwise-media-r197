import math

import pytest

import hitlag

def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


def _h():
    return hitlag.HitLag(8)

CASES = [
    ('record_bool', lambda: isinstance(_h().record(0, 0.0, 0.0), bool)),
    ('exact_sample', lambda: (_h().record(2, 4.0, 0.0), _h().sample(2))[1] == (4.0, 0.0)),
    ('interp_sample', lambda: (_h().record(0, 0.0, 0.0), _h().record(2, 4.0, 0.0), _h().sample(1))[2] == (2.0, 0.0)),
    ('interp_quarter', lambda: (_h().record(0, 0.0, 0.0), _h().record(4, 8.0, 0.0), _h().sample(1))[2] == (2.0, 0.0)),
    ('history_exact', lambda: (_h().record(1, 3.0, 3.0), _h().history(1))[1] == (3.0, 3.0)),
    ('history_none', lambda: _h().history(1) is None),
    ('sample_none', lambda: _h().sample(5) is None),
    ('hit_true', lambda: (_h().record(0, 0.0, 0.0), _h().hit(0, 0.1, 0.0, 1.0))[1] is True),
    ('hit_uses_interp', lambda: (_h().record(0, 0.0, 0.0), _h().record(2, 10.0, 0.0), _h().hit(1, 5.0, 0.0, 0.5))[2] is True),
    ('dup_record', lambda: (_h().record(0, 0.0, 0.0), _h().record(0, 1.0, 0.0))[1] is False),
    ('negative_tick', lambda: (_h().record(0, 0.0, 0.0), _raises(lambda: _h().record(-1, 0.0, 0.0)))[1]),
    ('tick_regress', lambda: (_h().record(5, 0.0, 0.0), _raises(lambda: _h().record(1, 0.0, 0.0)))[1]),
    ('bad_radius', lambda: (_h().record(0, 0.0, 0.0), _raises(lambda: _h().hit(0, 0.0, 0.0, 0.0)))[1]),
    ('beyond_lag', lambda: (_h().record(0, 0.0, 0.0), _raises(lambda: _h().hit(-9, 0.0, 0.0, 1.0)))[1]),
    ('perf_200k', lambda: _under(lambda: [(_h().record(i, float(i % 50), 0.0), _h().sample(i - 1)) for i in range(100000)], 0.15)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
