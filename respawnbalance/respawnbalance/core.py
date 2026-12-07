"""复活放行还要看阵营：一波里两队人数不能拉开，否则会被一波推平。

数据结构（结构性要求）：
- ``_heap``：按 ``(ready_at, seq)`` 排序的最小堆，``seq`` 是入队序号，
  用来在就绪时间相同时保持严格的队列序；
- ``_counts``：每队已放行人数计数。

``pop(now)`` 只从堆顶取出 ``ready_at <= now`` 的前缀（就绪时间更大的玩家
原封不动留在堆里），因此单次放行的代价与该时刻已就绪的候选人数相关，
而不是与全部排队人数相关。被跳过的候选人不放行，按原 ``seq`` 重新入堆，
仍然留在队列里。
"""

import heapq
import math

__all__ = ["RespawnBalance"]


def _check_time(value, name):
    """时间参数必须是有限的非负数；NaN / 负值 / 非数值抛 ValueError。"""
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("%s must be a real number" % name) from None
    if math.isnan(value) or math.isinf(value):
        raise ValueError("%s must be finite" % name)
    if value < 0:
        raise ValueError("%s must be non-negative" % name)
    return value


class RespawnBalance:
    """按就绪时间与阵营平衡放行复活玩家的队列。"""

    def __init__(self, per_wave):
        """per_wave 必须为正整数，否则抛 ValueError。"""
        if isinstance(per_wave, bool) or not isinstance(per_wave, int) or per_wave <= 0:
            raise ValueError("per_wave must be a positive integer")
        self._per_wave = per_wave
        self._heap = []          # (ready_at, seq, player, team)
        self._seq = 0
        self._queued = set()      # 当前仍在排队的 player，用于判重
        self._counts = {}         # 每队已放行人数
        self._waves = 0

    def enqueue(self, player, team, ready_at):
        """入队成功返回 True；重复入队返回 False。

        player / team 为空串、ready_at 为负或 NaN、类型不合法均抛 ValueError。
        """
        if not isinstance(player, str) or not player:
            raise ValueError("player must be a non-empty string")
        if not isinstance(team, str) or not team:
            raise ValueError("team must be a non-empty string")
        at = _check_time(ready_at, "ready_at")
        queued = self._queued
        if player in queued:
            return False
        queued.add(player)
        heapq.heappush(self._heap, (at, self._seq, player, team))
        self._seq += 1
        return True

    def pop(self, now):
        """放行本波名单（按队列序，最多 per_wave 人，且保持阵营平衡）。"""
        now = _check_time(now, "now")
        heap = self._heap
        if not heap or heap[0][0] > now:
            return []

        # 按队列序逐个考察堆顶；放满 per_wave 即停，未考察的条目留在堆里。
        # 被跳过（放行会破坏阵营平衡）的条目先暂存，最后原样入堆，
        # 因此仍然留在队列中，且 seq 保证其队列位次不变。
        released = []
        parked = []
        cap = self._per_wave
        counts = self._counts
        fits = self._fits

        while heap and len(released) < cap and heap[0][0] <= now:
            entry = heapq.heappop(heap)
            _, _, player, team = entry
            if fits(team, counts):
                counts[team] = counts.get(team, 0) + 1
                released.append(player)
                self._queued.discard(player)
            else:
                # 放行该玩家会让累计人数差超过 1：跳过，改放另一队。
                parked.append(entry)

        for entry in parked:
            heapq.heappush(heap, entry)

        if released:
            self._waves += 1
        return released

    def waves(self):
        """已发生的放行波数（每次非空 pop 算一波）。"""
        return self._waves

    def team_gap(self):
        """已放行双方累计人数差的绝对值。

        只出现过一队时，另一队按 0 计。
        """
        counts = self._counts
        if not counts:
            return 0
        if len(counts) == 1:
            return next(iter(counts.values()))
        hi = lo = next(iter(counts.values()))
        for count in counts.values():
            if count > hi:
                hi = count
            elif count < lo:
                lo = count
        return hi - lo

    @staticmethod
    def _fits(team, counts):
        """若现在放行 team 的一名玩家，双方累计人数差是否仍不超过 1。"""
        pending = counts.get(team, 0) + 1
        if len(counts) < 2:
            # 至多出现一队，另一队按 0 计。
            others = [c for t, c in counts.items() if t != team]
            others.append(0)
            extreme_lo = min(others)
            extreme_hi = max(others)
        else:
            other_min = other_max = None
            for t, c in counts.items():
                if t == team:
                    continue
                if other_min is None:
                    other_min = other_max = c
                elif c < other_min:
                    other_min = c
                elif c > other_max:
                    other_max = c
            extreme_lo = other_min
            extreme_hi = other_max
        hi = pending if pending > extreme_hi else extreme_hi
        lo = pending if pending < extreme_lo else extreme_lo
        return hi - lo <= 1
