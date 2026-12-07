import math

import pytest

import respawnbalance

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


def _r():
    return respawnbalance.RespawnBalance(2)

CASES = [
    ('enqueue_bool', lambda: isinstance(_r().enqueue('a', 'red', 1.0), bool)),
    ('pop_single', lambda: (_r().enqueue('a', 'red', 1.0), _r().pop(10.0))[1] == ['a']),
    ('gap_zero', lambda: (_r().enqueue('a', 'red', 1.0), _r().enqueue('b', 'blue', 1.0), _r().pop(10.0), _r().team_gap())[3] == 0),
    ('balance_two_red', lambda: ([_r().enqueue('a', 'red', 1.0), _r().enqueue('b', 'red', 1.0), _r().enqueue('c', 'blue', 1.0)], _r().pop(10.0), _r().team_gap())[2] <= 1),
    ('red_skipped', lambda: ([_r().enqueue('a', 'red', 1.0), _r().enqueue('b', 'red', 1.0), _r().enqueue('c', 'blue', 1.0)] and [_r().pop(10.0)], _r().pop(10.0))[1]),
    ('wave_count', lambda: (_r().enqueue('a', 'red', 1.0), _r().pop(10.0), _r().waves())[2] == 1),
    ('per_wave_cap', lambda: ([_r().enqueue('p%d' % i, 'red' if i % 2 else 'blue', 1.0) for i in range(6)], len(_r().pop(10.0)))[1] <= 2),
    ('empty_pop', lambda: (_r().pop(1.0), _r().waves())[1] == 0),
    ('dup_enqueue', lambda: (_r().enqueue('a', 'red', 1.0), _r().enqueue('a', 'red', 2.0))[1] is False),
    ('empty_player', lambda: (_r().enqueue('a', 'red', 1.0), _raises(lambda: _r().enqueue('', 'red', 1.0)))[1]),
    ('empty_team', lambda: (_r().enqueue('a', 'red', 1.0), _raises(lambda: _r().enqueue('b', '', 1.0)))[1]),
    ('bad_time', lambda: (_r().enqueue('a', 'red', 1.0), _raises(lambda: _r().enqueue('b', 'red', -1.0)))[1]),
    ('bad_wave', lambda: (_r().team_gap(), _raises(lambda: respawnbalance.RespawnBalance(0)))[1]),
    ('gap_after_two', lambda: ([_r().enqueue('a', 'red', 1.0), _r().enqueue('b', 'blue', 1.0)], _r().pop(10.0), _r().team_gap())[2] <= 1),
    ('perf_200k', lambda: _under(lambda: [(_r().enqueue('p%d' % (i % 100), 'red' if i % 2 else 'blue', float(i % 50)), _r().pop(float(i % 50))) for i in range(100000)], 0.15)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
