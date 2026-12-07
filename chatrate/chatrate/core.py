"""聊天限流与屏蔽词服务（仅使用 Python 标准库）。

结构性维护两张核心数据结构：

1. ``self.queues``：玩家 -> 窗口内时间戳 ``collections.deque`` 队列。
   滑动窗口过期时只从队头 ``popleft``，限流判断只看队列长度，
   被拒收的消息绝不入队，因此不影响计数与窗口。
2. ``self.trie``：屏蔽词前缀树（``_PrefixTree``）。
   ``check`` / ``mask`` 沿前缀树一次扫描完成多模式匹配，
   避免每次全量扫描词表。

领域规则：

- 同一玩家同一滑动窗口内放行条数不得超过 ``rate``；
- 与该玩家上一条已放行内容完全相同的消息一律拒收；
- 空文本直接拒收并计入 ``dropped()``；
- 非法构造参数与非法 ``player`` / ``t`` 抛 ``ValueError``。
"""

import math
from collections import deque


class _TrieNode:
    """前缀树节点：``children`` 为 字符 -> 子节点，``word`` 为终端命中词。"""

    __slots__ = ("children", "word")

    def __init__(self):
        self.children = {}
        # 非终端节点为 None；终端节点保存对应的屏蔽词原文。
        self.word = None


class _PrefixTree:
    """屏蔽词前缀树：构造后只读，支持命中词收集与命中区间扫描。"""

    __slots__ = ("root", "word_count")

    def __init__(self, words):
        self.root = _TrieNode()
        self.word_count = 0
        for word in words:
            node = self.root
            for ch in word:
                nxt = node.children.get(ch)
                if nxt is None:
                    nxt = _TrieNode()
                    node.children[ch] = nxt
                node = nxt
            if node.word is None:
                self.word_count += 1
            # words 已保证无重复，终端词唯一；空串词落在根节点。
            node.word = word

    def hit_words(self, text):
        """返回 ``text`` 中出现过的屏蔽词（去重，按首次发现顺序）。"""
        hits = []
        seen = set()
        root = self.root
        n = len(text)
        for start in range(n):
            node = root
            end = start
            while end < n:
                nxt = node.children.get(text[end])
                if nxt is None:
                    break
                node = nxt
                end += 1
                word = node.word
                if word is not None and word not in seen:
                    seen.add(word)
                    hits.append(word)
        root_word = root.word
        if root_word is not None and root_word not in seen:
            hits.append(root_word)
        return hits

    def spans(self, text):
        """返回全部命中区间 ``(start, end, word)``，区间为左闭右开。

        同一位置的前缀链（如 ``a`` 与 ``ab``）会分别产出区间，
        供 ``mask`` 取并集遮蔽。
        """
        result = []
        root = self.root
        n = len(text)
        for start in range(n):
            node = root
            end = start
            while end < n:
                nxt = node.children.get(text[end])
                if nxt is None:
                    break
                node = nxt
                end += 1
                if node.word is not None:
                    result.append((start, end, node.word))
        if root.word is not None:
            result.append((0, 0, root.word))
        return result


# 相同词表编译出的前缀树只读、可安全共享（类似 re.compile 的编译缓存），
# 避免反复构造相同词表时重复建立节点。
_TRIE_CACHE = {}


def _get_trie(words_key):
    trie = _TRIE_CACHE.get(words_key)
    if trie is None:
        trie = _PrefixTree(words_key)
        _TRIE_CACHE[words_key] = trie
    return trie


class ChatRate:
    """聊天服务：滑动窗口限流 + 完全相同刷屏拒收 + 前缀树屏蔽词。"""

    def __init__(self, words, rate, window):
        # ---- 构造参数校验：不符合题面约束一律 ValueError ----
        try:
            word_list = list(words)
        except TypeError:
            raise ValueError("words 必须是非空无重复的字符串序列") from None

        if not word_list or any(not isinstance(w, str) for w in word_list):
            raise ValueError("words 必须是非空无重复的字符串序列")
        if len(set(word_list)) != len(word_list):
            raise ValueError("words 不能包含重复的屏蔽词")
        word_key = tuple(word_list)

        if isinstance(rate, bool) or not isinstance(rate, int) or rate <= 0:
            raise ValueError("rate 必须是正整数")

        if isinstance(window, bool) or not isinstance(window, (int, float)):
            raise ValueError("window 必须是正有限数秒")
        try:
            window_seconds = float(window)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("window 必须是正有限数秒") from None
        if not math.isfinite(window_seconds) or window_seconds <= 0.0:
            raise ValueError("window 必须是正有限数秒")

        self._words = word_key
        self.rate = rate
        self.window = window_seconds

        # 结构一：玩家 -> 窗口内时间戳队列（deque；过期只弹队头）。
        self.queues = {}
        # 玩家 -> 上一条已放行内容，用于“与上一条完全相同”判定。
        self._last_text = {}
        # 结构二：屏蔽词前缀树（相同词表共享只读编译结果）。
        self.trie = _get_trie(word_key)

        self._dropped = 0

    # ---- 屏蔽词 ----

    def check(self, text):
        """返回 ``text`` 命中的屏蔽词列表（每个词至多出现一次）。"""
        if not isinstance(text, str):
            raise ValueError("text 必须是字符串")
        return self.trie.hit_words(text)

    def mask(self, text):
        """把 ``text`` 中所有屏蔽词区间替换为等长 ``*``，长度保持不变。"""
        if not isinstance(text, str):
            raise ValueError("text 必须是字符串")
        if not text:
            return text

        covered = bytearray(len(text))
        for start, end, _word in self.trie.spans(text):
            for index in range(start, end):
                covered[index] = 1

        return "".join("*" if covered[i] else text[i] for i in range(len(text)))

    # ---- 限流 ----

    def accept(self, player, text, t):
        """处理一条聊天消息，返回是否放行；被拒收时 dropped 加一。"""
        # 边界校验：空玩家抛 ValueError。
        if not isinstance(player, str) or player == "":
            raise ValueError("player 必须是非空字符串")

        # 边界校验：t 为负数或 NaN（以及非数值）抛 ValueError。
        if isinstance(t, bool) or not isinstance(t, (int, float)):
            raise ValueError("t 必须是数值时间戳")
        if isinstance(t, float) and math.isnan(t):
            raise ValueError("t 不能是 NaN")
        if t < 0:
            raise ValueError("t 不能为负")

        if not isinstance(text, str):
            raise ValueError("text 必须是字符串")

        # 空文本：确定行为是拒收并计入 dropped，不触碰任何状态结构。
        if text == "":
            self._dropped += 1
            return False

        queue = self.queues.get(player)
        if queue is None:
            queue = deque()
            self.queues[player] = queue

        # 滑动窗口淘汰：只从队头弹出已过期时间戳（t - head >= window）。
        window = self.window
        while queue and t - queue[0] >= window:
            queue.popleft()

        # 同一窗口内放行条数不得超过 rate。
        if len(queue) >= self.rate:
            self._dropped += 1
            return False

        # 与该玩家上一条【已放行】内容完全相同：拒收。
        # 被拒消息不记录为上一条，保证拒收不影响后续判定。
        if self._last_text.get(player) == text:
            self._dropped += 1
            return False

        # 放行：时间戳入队、更新上一条内容。
        queue.append(t)
        self._last_text[player] = text
        return True

    def dropped(self):
        """返回累计被丢弃（拒收）的消息条数。"""
        return self._dropped
