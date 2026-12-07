"""蛇形选秀只是起点：选完还要做跨队交换，直到再换也拉不平。构造参数 teams 为不小于 2 的整数，非法抛 ValueError。add(player, rating, role) 返回是否成功；assign() 返回每队名单（按选秀与交换后的顺序）；spread() 返回最大最小总分差；swaps() 返回交换次数。边界：player 为空串、重复 add、rating 为负或 NaN、role 非法、teams 为 1、空名单；其中前四类与 teams 为 1 抛 ValueError，重复 add 返回 False，空名单 assign 返回空列表。硬性能：两万球员分队一次总耗时不超过 150 毫秒；朴素做法穷举全部交换对，必然超时。结构性要求：必须维护「按评分降序候选表 + 蛇形指针 + 每队总分」三张结构，交换只比较一次最优候选对。领域约束：每次交换必须跨队且严格降低分差，直到不存在这样的交换对；swaps 必须等于实际执行次数。 工作目录为仓库内的 teamdraftswap/。 验收：cd teamdraftswap && python -m pytest tests -q。 实现只允许使用 Python 标准库。"""


class TeamDraftSwap:
    """蛇形选秀只是起点：选完还要做跨队交换，直到再换也拉不平。构造参数 teams 为不小于 2 的整数，否则抛 ValueError。add(player, rating, role) 返回是否成功；assign() 返回每队名单（按选秀与交换后的顺序）；spread() 返回最大最小总分差；swaps() 返回交换次数。边界：player 为空串、重复 add、rating 为负或 NaN、role 非法、teams 为 1、空名单，都要给出确定行为；其中前四类与 teams 为 1 抛 ValueError，重复 add 返回 False，空名单 assign 返回空列表。硬性能：两万球员分队一次总耗时不超过 300 毫秒；朴素做法穷举全部交换对，必然超时。结构性要求：必须维护「按评分降序候选表 + 蛇形指针 + 每队总分」三张结构，交换只比较一次最优候选对。领域约束：每次交换必须跨队且严格降低分差，直到不存在这样的交换对；swaps 必须等于实际执行次数。"""

    def __init__(self, teams):
        """构造"""
        raise NotImplementedError

    def add(self, player, rating, role):
        """登记"""
        raise NotImplementedError

    def assign(self):
        """分配"""
        raise NotImplementedError

    def spread(self):
        """分差"""
        raise NotImplementedError

    def swaps(self):
        """交换数"""
        raise NotImplementedError
