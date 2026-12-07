import math

import pytest

import achchain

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


def _a():
    return achchain.AchChain()

CASES = [
    ('define_bool', lambda: isinstance(_a().define('first', [('kill', 1)], []), bool)),
    ('unlock_one', lambda: (_a().define('first', [('kill', 1)], []), _a().track('kill', 1))[1] == ['first']),
    ('unlocked_list', lambda: (_a().define('first', [('kill', 1)], []), _a().track('kill', 1), _a().unlocked())[2] == ['first']),
    ('dependent_waits', lambda: (_a().define('a', [('kill', 1)], []), _a().define('b', [('kill', 2)], ['a']), _a().track('kill', 2), 'b' in _a().unlocked())[3] is False),
    ('dependent_progress_zero', lambda: (_a().define('a', [('kill', 5)], []), _a().define('b', [('kill', 2)], ['a']), _a().track('kill', 2), _a().progress('b'))[4] == 0),
    ('dependent_backfill', lambda: (_a().define('a', [('kill', 1)], []), _a().define('b', [('kill', 2)], ['a']), _a().track('kill', 2), _a().track('kill', 1), 'b' in _a().unlocked())[4] is True),
    ('visible_hides_locked', lambda: (_a().define('a', [('kill', 9)], []), _a().define('b', [('win', 1)], ['a']), _a().define('c', [('win', 1)], []), _a().visible())[3] == ['c']),
    ('max_accumulate', lambda: (_a().define('five', [('kill', 5)], []), _a().track('kill', 5), _a().track('kill', 1), _a().progress('five'))[3] == 1),
    ('dup_define', lambda: (_a().define('a', [('k', 1)], []), _a().define('a', [('k', 1)], []))[1] is False),
    ('empty_aid', lambda: (_a().define('a', [('k', 1)], []), _raises(lambda: _a().define('', [('k', 1)], [])))[1]),
    ('empty_conditions', lambda: (_a().define('a', [('k', 1)], []), _raises(lambda: _a().define('b', [], [])))[1]),
    ('bad_threshold', lambda: (_a().define('a', [('k', 1)], []), _raises(lambda: _a().define('b', [('k', 0)], [])))[1]),
    ('unknown_dep', lambda: (_a().define('a', [('k', 1)], []), _raises(lambda: _a().define('b', [('k', 1)], ['zz'])))[1]),
    ('dup_track_no_double', lambda: (_a().define('one', [('k', 1)], []), _a().track('k', 1), _a().track('k', 1), _a().unlocked())[3] == ['one']),
    ('perf_200k', lambda: _under(lambda: ([_a().define('a%d' % i, [('m%d' % (i % 500), 1)], [] if i < 500 else ['a%d' % (i - 500)]) for i in range(5000)] and [_a().track('m%d' % (i % 500), i % 3) for i in range(100000)] and 1), 0.15)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
