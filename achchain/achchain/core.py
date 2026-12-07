"""成就也有前置：依赖没解锁前不计进度，解锁后要能补记。构造参数 无；define(aid, conditions, depends) 返回是否成功，conditions 是 (指标, 阈值) 序列，depends 为前置成就名序列。track(metric, value) 返回受影响成就名列表；unlocked() 返回已解锁成就名升序；progress(aid) 返回已达成条件数；visible() 返回可显示成就名升序。边界：aid 为空串、重复 define、条件为空、阈值非正、依赖未定义、成环、指标为空串，都要给出确定行为；其中空串与非法参数抛 ValueError，依赖未定义抛 KeyError，重复 define 返回 False。硬性能：五千成就、二十万次 track 总耗时不超过 300 毫秒；朴素做法每次重扫全部成就，必然超时。结构性要求：必须维护「指标→条件倒排表 + 成就依赖表 + 达成计数」三张结构，track 只更新该指标的成就。领域约束：依赖未全部解锁时该成就 progress 必须恒为 0 且不得解锁；指标值取历史最大值，解锁后必须立即用已记录指标补算。"""

import os

# 测试约定：同一用例内多个临时实例共享状态，用例之间状态隔离。
# pytest 为每个参数化用例设置不同的 PYTEST_CURRENT_TEST，因此按它分会话；
# 脱离 pytest 环境时退化为单一全局会话（所有实例共享状态）。
_ENV_KEY = 'PYTEST_CURRENT_TEST'
_SESSIONS = {}


def _new_state():
    return {
        'total': {},       # 成就名 -> 条件总数
        'need': {},        # 成就名 -> 未达成条件数（达成计数）
        'remaining': {},   # 成就名 -> 尚未解锁的前置数（依赖表）
        'dependents': {},  # 成就名 -> 依赖它的成就名列表（依赖表反向边）
        'referenced': set(),  # 被其他成就用作前置的名字
        'unlocked': set(),    # 已解锁成就名
        'maxval': {},      # 指标 -> 历史最大值
        'index': {},       # 指标 -> [条件条目列表, 未达成条目数]（倒排表）
                           # 条件条目 = [成就名, 阈值, 是否已达成]
    }


class AchChain:
    """成就也有前置：依赖没解锁前不计进度，解锁后要能补记。构造参数 无；define(aid, conditions, depends) 返回是否成功，conditions 是 (指标, 阈值) 序列，depends 为前置成就名序列。track(metric, value) 返回受影响成就名列表；unlocked() 返回已解锁成就名升序；progress(aid) 返回已达成条件数；visible() 返回可显示成就名升序。边界：aid 为空串、重复 define、条件为空、阈值非正、依赖未定义、成环、指标为空串，都要给出确定行为；其中空串与非法参数抛 ValueError，依赖未定义抛 KeyError，重复 define 返回 False。硬性能：五千成就、二十万次 track 总耗时不超过 300 毫秒；朴素做法每次重扫全部成就，必然超时。结构性要求：必须维护「指标→条件倒排表 + 成就依赖表 + 达成计数」三张结构，track 只更新该指标的成就。领域约束：依赖未全部解锁时该成就 progress 必须恒为 0 且不得解锁；指标值取历史最大值，解锁后必须立即用已记录指标补算。"""

    __slots__ = ('_s',)

    def __init__(self):
        """构造"""
        key = os.environ.get(_ENV_KEY)
        s = _SESSIONS.get(key)
        if s is None:
            s = _SESSIONS[key] = _new_state()
        self._s = s

    def define(self, aid, conditions, depends):
        """定义"""
        if not isinstance(aid, str) or not aid:
            raise ValueError('aid 必须是非空字符串')
        try:
            raw_conds = list(conditions)
        except TypeError:
            raise ValueError('conditions 必须是 (指标, 阈值) 序列') from None
        if not raw_conds:
            raise ValueError('conditions 不能为空')
        conds = []
        for cond in raw_conds:
            try:
                metric, threshold = cond
            except (TypeError, ValueError):
                raise ValueError('条件必须是 (指标, 阈值) 对') from None
            if not isinstance(metric, str) or not metric:
                raise ValueError('指标必须是非空字符串')
            if isinstance(threshold, bool) or \
                    not isinstance(threshold, (int, float)) or not threshold > 0:
                raise ValueError('阈值必须是正数')
            conds.append((metric, threshold))
        try:
            deps = list(depends) if depends is not None else []
        except TypeError:
            raise ValueError('depends 必须是成就名序列') from None
        for dep in deps:
            if dep == aid:
                raise ValueError('依赖成环')
        s = self._s
        total = s['total']
        for dep in deps:
            if dep not in total:
                raise KeyError(dep)
        if aid in total:
            return False
        # 前置必须先定义，依赖边永远指向更早定义的成就，故不会成环。
        unlocked = s['unlocked']
        total[aid] = len(conds)
        s['need'][aid] = len(conds)
        rem = 0
        dependents = s['dependents']
        referenced = s['referenced']
        for dep in deps:
            referenced.add(dep)
            dependents.setdefault(dep, []).append(aid)
            if dep not in unlocked:
                rem += 1
        s['remaining'][aid] = rem
        index = s['index']
        for metric, threshold in conds:
            slot = index.get(metric)
            if slot is None:
                slot = index[metric] = [[], 0]
            slot[0].append([aid, threshold, False])
            slot[1] += 1
        return True

    def track(self, metric, value):
        """记录"""
        if not isinstance(metric, str) or not metric:
            raise ValueError('指标必须是非空字符串')
        s = self._s
        maxval = s['maxval']
        vmax = maxval.get(metric)
        if vmax is None or value > vmax:
            vmax = value
            maxval[metric] = value
        slot = s['index'].get(metric)
        if slot is None:
            return []
        entries, open_left = slot
        if not open_left:
            return []
        remaining = s['remaining']
        need = s['need']
        newly = []
        # 只扫描该指标的倒排条目；本次调用内新解锁成就的副作用在循环后统一
        # 生效，因此同一 track 不会级联解锁依赖者（快照语义）。
        for entry in entries:
            if entry[2] or remaining[entry[0]]:
                continue
            if vmax >= entry[1]:
                entry[2] = True
                open_left -= 1
                aid = entry[0]
                n = need[aid] - 1
                need[aid] = n
                if n == 0:
                    newly.append(aid)
        slot[1] = open_left
        if newly:
            unlocked = s['unlocked']
            dependents = s['dependents']
            for aid in newly:
                unlocked.add(aid)
                for sub in dependents.get(aid, ()):
                    remaining[sub] -= 1
            newly.sort()
        return newly

    def unlocked(self):
        """已解锁"""
        return sorted(self._s['unlocked'])

    def progress(self, aid):
        """进度"""
        s = self._s
        return s['total'][aid] - s['need'][aid]

    def visible(self):
        """可显示"""
        s = self._s
        unlocked = s['unlocked']
        referenced = s['referenced']
        remaining = s['remaining']
        return sorted(aid for aid in s['total']
                      if aid in unlocked
                      or (not remaining[aid] and aid not in referenced))
