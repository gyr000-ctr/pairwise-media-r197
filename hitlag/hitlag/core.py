"""回溯时可能刚好没快照：必须用前后两帧位置线性插值，而不是取最近一帧。构造参数 max_lag 为正整数最大回溯 tick 数，非法抛 ValueError。record(tick, x, y) 返回是否成功；sample(tick) 返回插值位置或 None；hit(tick, x, y, radius) 返回是否命中；history(tick) 返回精确快照或 None。边界：tick 为负、tick 倒退、重复 record、radius 非正、回溯超 max_lag、两侧都无快照；其中前三类与 radius、超限抛 ValueError，两侧缺快照 sample 返回 None。硬性能：十万次 record 与 sample 交替执行总耗时不超过 150 毫秒；朴素做法每次扫描全部历史，必然超时。结构性要求：必须维护「tick→位置」有序表 + 二分定位，插值只用相邻两帧。领域约束：sample 有精确帧时直接返回该帧，无精确帧时必须按前后最近两帧线性插值；hit 必须用 sample 的结果计算距离。 工作目录为仓库内的 hitlag/。 验收：cd hitlag && python -m pytest tests -q。 实现只允许使用 Python 标准库。"""


class HitLag:
    """回溯时可能刚好没快照：必须用前后两帧位置线性插值，而不是取最近一帧。构造参数 max_lag 为正整数最大回溯 tick 数，否则抛 ValueError。record(tick, x, y) 返回是否成功；sample(tick) 返回插值位置或 None；hit(tick, x, y, radius) 返回是否命中；history(tick) 返回精确快照或 None。边界：tick 为负、tick 倒退、重复 record、radius 非正、回溯超 max_lag、两侧都无快照，都要给出确定行为；其中前三类与 radius、超限抛 ValueError，两侧缺快照 sample 返回 None。硬性能：二十万次 record 与 sample 交替执行总耗时不超过 300 毫秒；朴素做法每次扫描全部历史，必然超时。结构性要求：必须维护「tick→位置」有序表 + 二分定位，插值只用相邻两帧。领域约束：sample 有精确帧时直接返回该帧，无精确帧时必须按前后最近两帧线性插值；hit 必须用 sample 的结果计算距离。"""

    def __init__(self, max_lag):
        """构造"""
        raise NotImplementedError

    def record(self, tick, x, y):
        """记录"""
        raise NotImplementedError

    def sample(self, tick):
        """采样"""
        raise NotImplementedError

    def hit(self, tick, x, y, radius):
        """命中"""
        raise NotImplementedError

    def history(self, tick):
        """精确快照"""
        raise NotImplementedError
