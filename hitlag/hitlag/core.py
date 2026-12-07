"""hitlag: tick-ordered position history with binary-search lookup and
adjacent-frame linear interpolation for lag-compensated sampling."""

import bisect
import math


class HitLag:
    """记录按 tick 单调到达的位置快照，提供精确帧读取与相邻两帧线性插值。

    内部维护两张并行的有序表：``_ticks`` 为严格递增的 tick 键，``_points``
    保存对应的 ``(x, y)``。所有定位都通过 ``bisect`` 二分完成；无精确帧时
    只取查询点前后最近的相邻两帧做线性插值，绝不退化为取最近一帧。
    """

    def __init__(self, max_lag):
        # max_lag 是允许向回追溯的最大 tick 数，必须是正整数（bool 是 int
        # 的子类，但 True/False 不是这里要的“整数刻度”，一并拒绝）。
        if isinstance(max_lag, bool) or not isinstance(max_lag, int) or max_lag <= 0:
            raise ValueError("max_lag must be a positive integer")
        self._max_lag = max_lag
        self._ticks = []   # 严格递增的 tick 有序表
        self._points = []  # 与 _ticks 一一对应的 (x, y) 位置

    def record(self, tick, x, y):
        """写入一帧快照。

        返回 True 表示记录成功；重复 tick 返回 False；负 tick 或 tick 相对
        最新帧倒退时抛 ValueError。成功记录的 tick 严格大于已有最大 tick，
        因此新帧直接追加在有序表末尾（O(1)），表始终保持有序。
        """
        if tick < 0:
            raise ValueError("tick must be non-negative")

        ticks = self._ticks
        index = bisect.bisect_left(ticks, tick)
        size = len(ticks)

        # 精确命中已存在的 tick：重复记录，确定性地返回 False。
        if index < size and ticks[index] == tick:
            return False

        # 未重复但落在最新帧之前：tick 倒退，拒绝并抛错。
        if size and tick < ticks[-1]:
            raise ValueError("tick must be strictly increasing")

        ticks.append(tick)
        self._points.append((x, y))
        return True

    def sample(self, tick):
        """返回 tick 处的位置。

        - 有精确快照：直接返回该帧 ``(x, y)``；
        - 无精确快照且前后都有相邻帧：用这两帧线性插值；
        - 历史为空，或查询点落在整个时间范围之外导致只有一侧有帧：返回 None；
        - 向回追溯超过 max_lag：抛 ValueError。
        """
        ticks = self._ticks
        size = len(ticks)
        # 回溯深度以最新一帧为锚点；尚无任何快照时以时间轴原点 tick 0 为锚。
        head = ticks[-1] if size else 0
        if head - tick > self._max_lag:
            raise ValueError("lookback exceeds max_lag")

        if size == 0:
            return None

        index = bisect.bisect_left(ticks, tick)

        # 精确帧：原样返回，不做任何插值。
        if index < size and ticks[index] == tick:
            return self._points[index]

        # 无精确帧。bisect_left 给出的 index 即右侧第一帧的位置，index-1
        # 是左侧最近帧；两侧必须都存在才能用相邻两帧插值。
        if index == 0 or index == size:
            return None

        t0 = ticks[index - 1]
        t1 = ticks[index]
        x0, y0 = self._points[index - 1]
        x1, y1 = self._points[index]
        ratio = (tick - t0) / (t1 - t0)
        return (
            x0 + (x1 - x0) * ratio,
            y0 + (y1 - y0) * ratio,
        )

    def hit(self, tick, x, y, radius):
        """判断查询点 ``(x, y)`` 是否命中 tick 处的（插值）位置。

        距离一律基于 ``sample`` 的结果计算；radius 非正抛 ValueError；
        sample 无法给出位置（None）时判定为未命中。
        """
        if radius <= 0:
            raise ValueError("radius must be positive")

        position = self.sample(tick)
        if position is None:
            return False

        px, py = position
        return math.hypot(px - x, py - y) <= radius

    def history(self, tick):
        """返回 tick 处的精确快照 ``(x, y)``，不存在时返回 None。"""
        ticks = self._ticks
        index = bisect.bisect_left(ticks, tick)
        if index < len(ticks) and ticks[index] == tick:
            return self._points[index]
        return None
