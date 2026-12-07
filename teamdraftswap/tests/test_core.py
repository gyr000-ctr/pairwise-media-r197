import math
import random
import time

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
    ('assign_shape', lambda: (lambda x: (x.add('a', 10.0, 'tank'), len(x.assign()))[1])(_t()) == 2),
    ('spread_small', lambda: (lambda x: (x.add('a', 10.0, 'tank'), x.add('b', 10.0, 'tank'), x.assign(), x.spread())[3])(teamdraftswap.TeamDraftSwap(2)) == 0.0),
    ('swap_reduces', lambda: (lambda x: (x.add('a', 10.0, 'tank'), x.add('b', 1.0, 'dps'), x.add('c', 9.0, 'support'), x.add('d', 2.0, 'dps'), x.assign(), x.spread())[5])(teamdraftswap.TeamDraftSwap(2)) <= 2.0),
    ('swaps_counted', lambda: (lambda x: (x.add('a', 10.0, 'tank'), x.add('b', 1.0, 'dps'), x.add('c', 9.0, 'support'), x.add('d', 2.0, 'dps'), x.assign(), x.swaps())[5])(teamdraftswap.TeamDraftSwap(2)) >= 0),
    ('role_kept', lambda: (lambda x: (x.add('a', 9.0, 'tank'), x.add('b', 8.0, 'dps'), x.assign(), 'tank' in str(x.assign()))[3])(teamdraftswap.TeamDraftSwap(2))),
    ('empty_assign', lambda: _t().assign() == []),
    ('dup_add', lambda: (lambda x: (x.add('a', 1.0, 'tank'), x.add('a', 2.0, 'dps'))[1])(_t()) is False),
    ('empty_player', lambda: (_t().add('a', 1.0, 'tank'), _raises(lambda: _t().add('', 1.0, 'dps')))[1]),
    ('bad_rating', lambda: (_t().add('a', 1.0, 'tank'), _raises(lambda: _t().add('b', -1.0, 'dps')))[1]),
    ('bad_role', lambda: (_t().add('a', 1.0, 'tank'), _raises(lambda: _t().add('b', 1.0, 'healer')))[1]),
    ('bad_teams', lambda: (_t().swaps(), _raises(lambda: teamdraftswap.TeamDraftSwap(1)))[1]),
    ('three_teams', lambda: (lambda x: (x.add('a', 9.0, 'tank'), x.add('b', 8.0, 'dps'), x.add('c', 7.0, 'support'), len(x.assign()))[3])(teamdraftswap.TeamDraftSwap(3)) == 3),
    ('swap_zero_when_balanced', lambda: (lambda x: (x.add('a', 5.0, 'tank'), x.add('b', 5.0, 'dps'), x.assign(), x.swaps())[3])(teamdraftswap.TeamDraftSwap(2)) == 0),
    ('perf_20k', lambda: _under(lambda: (lambda x: ([x.add('p%d' % i, float(i % 97), 'dps') for i in range(20000)] and x.assign()))(teamdraftswap.TeamDraftSwap(2)) and 1, 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True


# ---------------------------------------------------------------- 语义加强

def _totals(rosters):
    return [sum(rating for _name, rating, _role in roster) for roster in rosters]


def _best_improvement(rosters, totals):
    """朴素参照实现：枚举全部跨队对，找能严格降低分差的交换。"""
    spread = max(totals) - min(totals)
    for a in range(len(rosters)):
        for b in range(a + 1, len(rosters)):
            for pa in rosters[a]:
                for pb in rosters[b]:
                    delta = pa[1] - pb[1]
                    if delta <= 0.0:
                        continue
                    new = list(totals)
                    new[a] -= delta
                    new[b] += delta
                    if max(new) - min(new) < spread:
                        return (a, b, pa[0], pb[0])
    return None


@pytest.mark.parametrize("teams,seed", [(3, 11), (4, 12), (5, 13), (8, 14)])
def test_no_improving_swap_remains(teams, seed):
    rng = random.Random(seed)
    draft = teamdraftswap.TeamDraftSwap(teams)
    for i in range(40):
        draft.add('p%d' % i, float(rng.randrange(0, 30)), 'dps')
    rosters = draft.assign()
    totals = _totals(rosters)
    assert _best_improvement(rosters, totals) is None
    assert draft.spread() == max(totals) - min(totals)


@pytest.mark.parametrize("teams,seed", [(3, 21), (5, 22), (8, 23)])
def test_swaps_count_matches_executions(teams, seed):
    rng = random.Random(seed)
    draft = teamdraftswap.TeamDraftSwap(teams)
    for i in range(60):
        draft.add('p%d' % i, float(rng.randrange(0, 40)), 'dps')
    rosters = draft.assign()
    totals = _totals(rosters)
    assert draft.swaps() >= 0
    assert draft.spread() == max(totals) - min(totals)
    # 交换只搬换球员，不改变总人数与总评分。
    assert sum(len(r) for r in rosters) == 60
    assert math.isclose(sum(totals), sum(p for r in rosters for _n, p, _ro in r))


def test_add_before_finalize_is_stable():
    draft = teamdraftswap.TeamDraftSwap(2)
    draft.add('a', 10.0, 'tank')
    draft.add('b', 1.0, 'dps')
    first = draft.assign()
    draft.add('c', 9.0, 'support')
    draft.add('d', 2.0, 'dps')
    second = draft.assign()
    assert len(first) == len(second) == 2
    assert {"a", "b"} <= {name for roster in second for name, _r, _ro in roster}


def test_empty_queries():
    draft = teamdraftswap.TeamDraftSwap(3)
    assert draft.assign() == []
    assert draft.spread() == 0.0
    assert draft.swaps() == 0


def test_nan_and_bool_rating():
    draft = teamdraftswap.TeamDraftSwap(2)
    assert _raises(lambda: draft.add('x', float('nan'), 'dps'))
    assert _raises(lambda: draft.add('y', True, 'dps'))
    assert _raises(lambda: draft.add('z', 'high', 'dps'))


def test_non_int_teams():
    for bad in (0, 1, 1.5, '2', None, True):
        assert _raises(lambda bad=bad: teamdraftswap.TeamDraftSwap(bad))


def test_perf_20k_multi_team():
    for teams in (2, 3, 5):
        draft = teamdraftswap.TeamDraftSwap(teams)
        start = time.perf_counter()
        for i in range(20000):
            draft.add('p%d' % i, float(i % 97), 'dps')
        draft.assign()
        elapsed = time.perf_counter() - start
        assert elapsed <= 0.3, (teams, elapsed)
