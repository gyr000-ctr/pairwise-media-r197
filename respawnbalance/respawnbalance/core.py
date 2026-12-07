"""复活放行还要看阵营：一波里两队人数不能拉开，否则会被一波推平。构造参数 per_wave 为正整数每波上限，非法抛 ValueError。enqueue(player, team, ready_at) 返回是否成功；pop(now) 返回本波放行名单；waves() 返回波数；team_gap() 返回已放行双方人数差。边界：player 为空串、team 为空串、重复入队、ready_at 为负或 NaN、per_wave 为 0；其中前三类与 per_wave 为 0 抛 ValueError，重复入队返回 False。硬性能：十万次 enqueue 与 pop 交替执行总耗时不超过 150 毫秒；朴素做法每次遍历全部排队，必然超时。结构性要求：必须维护「按就绪时间的最小堆 + 每队已放行计数」两张结构，pop 时按队列序挑选。领域约束：每波放行后双方累计人数差不得超过 1，超过时必须跳过该玩家改放另一队（跳过者留在队列）。 工作目录为仓库内的 respawnbalance/。 验收：cd respawnbalance && python -m pytest tests -q。 实现只允许使用 Python 标准库。"""


class RespawnBalance:
    """复活放行还要看阵营：一波里两队人数不能拉开，否则会被一波推平。构造参数 per_wave 为正整数每波上限，否则抛 ValueError。enqueue(player, team, ready_at) 返回是否成功；pop(now) 返回本波放行名单；waves() 返回波数；team_gap() 返回已放行双方人数差。边界：player 为空串、team 为空串、重复入队、ready_at 为负或 NaN、per_wave 为 0，都要给出确定行为；其中前三类与 per_wave 为 0 抛 ValueError，重复入队返回 False。硬性能：二十万次 enqueue 与 pop 交替执行总耗时不超过 300 毫秒；朴素做法每次遍历全部排队，必然超时。结构性要求：必须维护「按就绪时间的最小堆 + 每队已放行计数」两张结构，pop 时按队列序挑选。领域约束：每波放行后双方累计人数差不得超过 1，超过时必须跳过该玩家改放另一队（跳过者留在队列）。"""

    def __init__(self, per_wave):
        """构造"""
        raise NotImplementedError

    def enqueue(self, player, team, ready_at):
        """入队"""
        raise NotImplementedError

    def pop(self, now):
        """放行"""
        raise NotImplementedError

    def waves(self):
        """波数"""
        raise NotImplementedError

    def team_gap(self):
        """人数差"""
        raise NotImplementedError
