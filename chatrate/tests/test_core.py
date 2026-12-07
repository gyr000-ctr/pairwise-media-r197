import math

import pytest

import chatrate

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


def _c():
    return chatrate.ChatRate(['bad'], 2, 10.0)

CASES = [
    ('accept_true', lambda: _c().accept('p', 'hello', 0.0) is True),
    ('rate_limits', lambda: (lambda c: ([c.accept('p', 'm%d' % i, float(i)) for i in range(3)], c.accept('p', 'x', 3.0))[1] is False)(_c())),
    ('dropped_counts', lambda: (lambda c: ([c.accept('p', 'm%d' % i, float(i)) for i in range(3)], c.dropped())[1] >= 1)(_c())),
    ('dup_rejected', lambda: (lambda c: (c.accept('p', 'hi', 0.0), c.accept('p', 'hi', 1.0))[1] is False)(_c())),
    ('window_expires', lambda: (lambda x: ([x.accept('p', 'm%d' % i, float(i)) for i in range(2)], x.accept('p', 'z', 20.0))[1])(chatrate.ChatRate(['bad'], 2, 10.0)) is True),
    ('check_hit', lambda: _c().check('this is bad') == ['bad']),
    ('check_none', lambda: _c().check('good') == []),
    ('mask_stars', lambda: _c().mask('bad') == '***'),
    ('mask_len', lambda: len(_c().mask('x bad y')) == len('x bad y')),
    ('bad_words', lambda: (_c().dropped(), _raises(lambda: chatrate.ChatRate([], 2, 10.0)))[1]),
    ('bad_rate', lambda: (_c().dropped(), _raises(lambda: chatrate.ChatRate(['a'], 0, 10.0)))[1]),
    ('empty_player', lambda: (_c().accept('p', 'x', 0.0), _raises(lambda: _c().accept('', 'x', 1.0)))[1]),
    ('bad_time', lambda: (_c().accept('p', 'x', 0.0), _raises(lambda: _c().accept('p', 'y', -1.0)))[1]),
    ('empty_text', lambda: (lambda c: (c.accept('p', '', 0.0), c.dropped())[1] >= 1)(_c())),
    ('perf_100k', lambda: _under(lambda: ([_c().check('hello world') for _ in range(100000)] and 1), 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
