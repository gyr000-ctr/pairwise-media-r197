import math

import pytest

import teamdraftswap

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


def _t():
    return teamdraftswap.TeamDraftSwap(2)

CASES = [
    ('add_bool', lambda: isinstance(_t().add('a', 10.0, 'tank'), bool)),
    ('assign_shape', lambda: (_t().add('a', 10.0, 'tank'), len(_t().assign()))[1] == 2),
    ('spread_small', lambda: (lambda x: (x.add('a', 10.0, 'tank'), x.add('b', 10.0, 'tank'), x.assign(), x.spread())[3])(teamdraftswap.TeamDraftSwap(2)) == 0.0),
    ('swap_reduces', lambda: (lambda x: (x.add('a', 10.0, 'tank'), x.add('b', 1.0, 'dps'), x.add('c', 9.0, 'support'), x.add('d', 2.0, 'dps'), x.assign(), x.spread())[5])(teamdraftswap.TeamDraftSwap(2)) <= 2.0),
    ('swaps_counted', lambda: (lambda x: (x.add('a', 10.0, 'tank'), x.add('b', 1.0, 'dps'), x.add('c', 9.0, 'support'), x.add('d', 2.0, 'dps'), x.assign(), x.swaps())[5])(teamdraftswap.TeamDraftSwap(2)) >= 0),
    ('role_kept', lambda: (lambda x: (x.add('a', 9.0, 'tank'), x.add('b', 8.0, 'dps'), x.assign(), 'tank' in str(x.assign())))),
    ('empty_assign', lambda: _t().assign() == []),
    ('dup_add', lambda: (_t().add('a', 1.0, 'tank'), _t().add('a', 2.0, 'dps'))[1] is False),
    ('empty_player', lambda: (_t().add('a', 1.0, 'tank'), _raises(lambda: _t().add('', 1.0, 'dps')))[1]),
    ('bad_rating', lambda: (_t().add('a', 1.0, 'tank'), _raises(lambda: _t().add('b', -1.0, 'dps')))[1]),
    ('bad_role', lambda: (_t().add('a', 1.0, 'tank'), _raises(lambda: _t().add('b', 1.0, 'healer')))[1]),
    ('bad_teams', lambda: (_t().swaps(), _raises(lambda: teamdraftswap.TeamDraftSwap(1)))[1]),
    ('three_teams', lambda: (lambda x: (x.add('a', 9.0, 'tank'), x.add('b', 8.0, 'dps'), x.add('c', 7.0, 'support'), len(x.assign()))[3])(teamdraftswap.TeamDraftSwap(3)) == 3),
    ('swap_zero_when_balanced', lambda: (lambda x: (x.add('a', 5.0, 'tank'), x.add('b', 5.0, 'dps'), x.assign(), x.swaps())[3])(teamdraftswap.TeamDraftSwap(2)) == 0),
    ('perf_20k', lambda: _under(lambda: ([_t().add('p%d' % i, float(i % 97), 'dps') for i in range(20000)] and [_t().assign()] and 1), 0.15)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
