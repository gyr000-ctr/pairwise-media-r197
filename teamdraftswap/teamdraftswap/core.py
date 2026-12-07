"""蛇形选秀只是起点：选完还要做跨队交换，直到再换也拉不平。构造参数 teams 为不小于 2 的整数，否则抛 ValueError。add(player, rating, role) 返回是否成功；assign() 返回每队名单（按选秀与交换后的顺序）；spread() 返回最大最小总分差；swaps() 返回交换次数。边界：player 为空串、重复 add、rating 为负或 NaN、role 非法、teams 为 1、空名单，都要给出确定行为；其中前四类与 teams 为 1 抛 ValueError，重复 add 返回 False，空名单 assign 返回空列表。硬性能：两万球员分队一次总耗时不超过 300 毫秒；朴素做法穷举全部交换对，必然超时。结构性要求：必须维护「按评分降序候选表 + 蛇形指针 + 每队总分」三张结构，交换只比较一次最优候选对。领域约束：每次交换必须跨队且严格降低分差，直到不存在这样的交换对；swaps 必须等于实际执行次数。"""

import bisect
import math

VALID_ROLES = frozenset(("tank", "dps", "support"))


class TeamDraftSwap:
    """蛇形选秀 + 跨队交换配平。

    内部维护三张结构：

    * ``_candidates``：按评分降序（同分按登记先后）候选表；
    * ``_snake_team`` / ``_snake_direction``：最近一次选秀落点与方向的蛇形指针；
    * ``_totals``：每队当前总分。

    配平阶段只在这三张结构上操作：每轮由总分定位最富与最穷两队，用两表
    夹逼找出唯一的最优候选对，比较一次后决定换与不换。
    """

    def __init__(self, teams):
        """构造。teams 必须是 >= 2 的整数（bool 不算整数）。"""
        if isinstance(teams, bool) or not isinstance(teams, int) or teams < 2:
            raise ValueError("teams must be an integer greater than or equal to 2")
        self._teams = teams
        # 球员名 -> (rating, role, 登记序号)；序号用于稳定排序与确定性。
        self._players = {}
        self._seq = 0
        # 结构一：按评分降序候选表，选秀时按序取用。
        self._candidates = []
        # 结构二：蛇形指针（最近一次落到的队伍与方向）。
        self._snake_team = 0
        self._snake_direction = 1
        # 结构三：每队总分（配平时原地更新）。
        self._totals = []
        # 名单与每队的按评分升序表（升序表是交换定位用的索引，与候选表同源）。
        self._rosters = []
        self._ascending = []
        self._positions = {}
        self._spread = 0.0
        self._swap_count = 0
        self._dirty = True

    # ---------------------------------------------------------------- 登记
    def add(self, player, rating, role):
        """登记一名球员。

        成功返回 True。空名 / 非法评分 / 非法职位抛 ValueError；重名返回
        False 且不覆盖已有数据。
        """
        if not isinstance(player, str) or not player:
            raise ValueError("player must be a non-empty string")
        if isinstance(rating, bool) or not isinstance(rating, (int, float)):
            raise ValueError("rating must be a real number")
        value = float(rating)
        if math.isnan(value) or value < 0.0:
            raise ValueError("rating must be a non-negative number and not NaN")
        if not isinstance(role, str) or role not in VALID_ROLES:
            raise ValueError("role must be one of %s" % (sorted(VALID_ROLES),))
        if player in self._players:
            return False
        self._players[player] = (value, role, self._seq)
        self._seq += 1
        self._dirty = True
        return True

    # ---------------------------------------------------------------- 查询
    def assign(self):
        """返回每队名单（选秀与交换后的顺序）；空名单返回 []。"""
        self._ensure()
        if not self._players:
            return []
        return [[entry for entry in roster] for roster in self._rosters]

    def spread(self):
        """返回当前最大与最小总分差；空名单为 0.0。"""
        self._ensure()
        return self._spread

    def swaps(self):
        """返回实际执行的交换次数。"""
        self._ensure()
        return self._swap_count

    # ------------------------------------------------------------ 内部实现
    def _ensure(self):
        if self._dirty:
            self._compute()

    def _compute(self):
        teams = self._teams
        if not self._players:
            self._candidates = []
            self._rosters = []
            self._totals = []
            self._spread = 0.0
            self._swap_count = 0
            self._dirty = False
            return

        # 结构一：按评分降序候选表（同分按登记先后，保证确定性）。
        candidates = sorted(
            ((rating, seq, name, role)
             for name, (rating, role, seq) in self._players.items()),
            key=lambda item: (-item[0], item[1]),
        )
        self._candidates = candidates

        rosters = [[] for _ in range(teams)]
        totals = [0.0] * teams
        ascending = [[] for _ in range(teams)]
        positions = {}

        # 结构二：蛇形指针。正一轮、反一轮交替，到端点掉头。
        team = 0
        direction = 1
        for rating, seq, name, role in candidates:
            slot = len(rosters[team])
            rosters[team].append((name, rating, role))
            ascending[team].append((rating, seq, name))
            totals[team] += rating
            positions[name] = (team, slot)
            self._snake_team = team
            self._snake_direction = direction
            team += direction
            if team == teams:           # 走到末端：停在末队并掉头
                direction = -1
                team = teams - 1
            elif team == -1:            # 走到首端：停在首队并掉头
                direction = 1
                team = 0
        for entries in ascending:
            entries.sort()

        # 结构三已就绪：totals。配平只更新三张结构 + 名单。
        self._swap_count = 0
        self._balance(rosters, ascending, totals, positions)

        self._rosters = rosters
        self._ascending = ascending
        self._totals = totals
        self._positions = positions
        self._spread = float(max(totals) - min(totals))
        self._dirty = False

    def _balance(self, rosters, ascending, totals, positions):
        """贪心跨队交换：每轮定位唯一的最优候选对并比较一次。

        交换能改变分差，当且仅当它改变了两端极值之一；因此受让方必须是
        （唯一的）最低分队，或让出方必须是（唯一的）最高分队。候选只按这
        两类生成：每类对每个可行的搭档做一次线性夹逼定位最优档位，最后
        从中挑出交换后分差最小的一个；若无严格改善则停止。
        """
        n = len(totals)
        while True:
            hi = min(range(n), key=lambda t: -totals[t])
            lo = min(range(n), key=lambda t: totals[t])
            spread = totals[hi] - totals[lo]
            if spread <= 0.0:
                break
            max_total = totals[hi]
            min_total = totals[lo]
            tied_low = sum(1 for t in range(n) if totals[t] == min_total)
            tied_high = sum(1 for t in range(n) if totals[t] == max_total)

            candidates = []
            # 类别一：唯一最低分队受让，任何更高分队都可以让出。
            if tied_low == 1:
                for giver in range(n):
                    if giver == lo or totals[giver] <= min_total:
                        continue
                    best = self._best_pair(
                        ascending[giver], ascending[lo],
                        totals[giver] - min_total,
                    )
                    if best is not None:
                        candidates.append((giver, lo) + best)
            # 类别二：唯一最高分队让出，任何更低分队都可以受让。
            if tied_high == 1:
                for receiver in range(n):
                    if receiver == hi or totals[receiver] >= max_total:
                        continue
                    best = self._best_pair(
                        ascending[hi], ascending[receiver],
                        max_total - totals[receiver],
                    )
                    if best is not None:
                        candidates.append((hi, receiver) + best)

            chosen = None
            for giver, receiver, delta, a_entry, b_entry in candidates:
                new_span = self._span_after(
                    totals, giver, receiver, delta, n
                )
                if new_span < spread and (
                    chosen is None or new_span < chosen[0]
                ):
                    chosen = (new_span, giver, receiver, delta, a_entry, b_entry)
            if chosen is None:
                break

            new_span, giver, receiver, delta, a_entry, b_entry = chosen
            self._swap_players(
                giver, receiver, a_entry, b_entry, rosters, ascending,
                positions, totals,
                totals[giver] - delta, totals[receiver] + delta,
            )
            self._swap_count += 1

    @staticmethod
    def _span_after(totals, giver, receiver, delta, n):
        """精确计算一次交换后的最大最小分差。"""
        new_max = new_min = None
        for t in range(n):
            value = totals[t]
            if t == giver:
                value -= delta
            elif t == receiver:
                value += delta
            if new_max is None or value > new_max:
                new_max = value
            if new_min is None or value < new_min:
                new_min = value
        return new_max - new_min

    @staticmethod
    def _best_pair(asc_giver, asc_receiver, spread):
        """在让出方与受让方的升序表中找最接近 spread/2 的跨队候选对。

        目标 b = a - spread/2 随 a 单调递增，单指针从 0 出发只需前移，
        每个 a 只看目标位置附近的三个 b，整体一趟线性扫描。当 spread/2
        超出可达的最大差值时，最优对直接是两端边界对，O(1) 命中。
        返回 (delta, a 条目, b 条目)；没有可用对时返回 None。
        """
        if not asc_giver or not asc_receiver:
            return None
        max_delta = asc_giver[-1][0] - asc_receiver[0][0]
        if max_delta <= 0.0:
            return None
        half = spread / 2.0
        if half >= max_delta:
            return (max_delta, asc_giver[-1], asc_receiver[0])

        best = None  # (误差, delta, a 条目, b 条目)
        n_recv = len(asc_receiver)
        j = 0
        for a_entry in asc_giver:
            target = a_entry[0] - half
            while j < n_recv and asc_receiver[j][0] < target:
                j += 1
            start = j - 2 if j > 2 else 0
            stop = j + 3 if j + 3 < n_recv else n_recv
            for k in range(start, stop):
                b_entry = asc_receiver[k]
                delta = a_entry[0] - b_entry[0]
                if delta <= 0.0:
                    continue
                err = spread - 2.0 * delta
                if err < 0.0:
                    err = -err
                if best is None or err < best[0]:
                    best = (err, delta, a_entry, b_entry)
        if best is None:
            return None
        return (best[1], best[2], best[3])

    def _swap_players(self, hi, lo, a_entry, b_entry, rosters, ascending,
                      positions, totals, new_hi, new_lo):
        """执行一次跨队交换，并同步结构三、名单与定位索引。"""
        a_rating, _a_seq, a_name = a_entry
        b_rating, _b_seq, b_name = b_entry
        a_role = self._players[a_name][1]
        b_role = self._players[b_name][1]

        # 升序索引：a 去 lo 队，b 去 hi 队。
        self._list_remove(ascending[hi], a_entry)
        self._list_remove(ascending[lo], b_entry)
        bisect.insort(ascending[lo], a_entry)
        bisect.insort(ascending[hi], b_entry)

        # 名单：交换后占据对方原来的槽位，顺序可见。
        hi_idx = positions[a_name][1]
        lo_idx = positions[b_name][1]
        rosters[hi][hi_idx] = (b_name, b_rating, b_role)
        rosters[lo][lo_idx] = (a_name, a_rating, a_role)
        positions[a_name] = (lo, lo_idx)
        positions[b_name] = (hi, hi_idx)

        # 结构三：每队总分。
        totals[hi] = new_hi
        totals[lo] = new_lo

    @staticmethod
    def _list_remove(entries, item):
        idx = bisect.bisect_left(entries, item)
        if idx < len(entries) and entries[idx] == item:
            entries.pop(idx)
