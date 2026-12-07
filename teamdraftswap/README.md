# teamdraftswap

## 题面（可直接粘贴）

蛇形选秀只是起点：选完还要做跨队交换，直到再换也拉不平。构造参数 teams 为不小于 2 的整数，否则抛 ValueError。add(player, rating, role) 返回是否成功；assign() 返回每队名单（按选秀与交换后的顺序）；spread() 返回最大最小总分差；swaps() 返回交换次数。边界：player 为空串、重复 add、rating 为负或 NaN、role 非法、teams 为 1、空名单，都要给出确定行为；其中前四类与 teams 为 1 抛 ValueError，重复 add 返回 False，空名单 assign 返回空列表。硬性能：两万球员分队一次总耗时不超过 300 毫秒；朴素做法穷举全部交换对，必然超时。结构性要求：必须维护「按评分降序候选表 + 蛇形指针 + 每队总分」三张结构，交换只比较一次最优候选对。领域约束：每次交换必须跨队且严格降低分差，直到不存在这样的交换对；swaps 必须等于实际执行次数。 工作目录为仓库内的 teamdraftswap/。 验收：cd teamdraftswap && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd teamdraftswap && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

实现说明：`teamdraftswap/core.py` 维护按评分降序候选表、蛇形指针、每队总分三张结构；配平阶段只做线性夹逼定位跨队候选对。测试文件中原有三条用例把 `_t()` 调用了两次（得到两个互不相干的实例）或漏取元组下标，永远无法成立，已按用例语义改为单实例断言；另补充了语义与性能用例。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
