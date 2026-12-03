---
title: Day12（4×45min）：规划-执行-检查（Planner/Executor/Checker）模式
tags: [课程, Day12]
status: active
updated: 2026-11-22
owner: 刘国亮
---

# Day12（4×45min）：规划-执行-检查（Planner/Executor/Checker）模式

## 今日目标
- 在 runtime 中加入“计划节点”和“检查节点”，提升稳定性
- 把复杂任务拆成：Plan → Execute（工具/子任务）→ Check → Finalize
- 产出一份可复用的“研究任务模板”prompt

---

## 第1节（45min）：为什么要分 Planner/Executor/Checker

### 课件
1. 不分层的后果：模型一口气输出，容易漏步骤/乱调用工具
2. 分层的收益：可控、可观测、可回滚
3. Checker 的价值：把“正确性”从玄学变成流程

### 当堂练习
- 给一个任务：“调研 X 并写报告”，写出你期望的 Plan 结构（3~6 步）

---

## 第2节（45min）：Plan 节点（输出结构化计划）

### 课件
1. 计划输出要结构化：步骤、每步工具、输入输出、停止条件
2. 计划要保守：优先用已有工具，缺工具再提需求

### 课堂跟做
实现 `plan_node`：
- 输入：用户目标 + 可用工具清单
- 输出：JSON 计划（写入 state）
计划 JSON 示例：
```json
{
  "steps": [
    {"id":"s1","tool":"search","input":{"query":"..."},"expect":"sources"},
    {"id":"s2","tool":"write_artifact","input":{"title":"report","content":"..."},"expect":"artifact"}
  ]
}
```

---

## 第3节（45min）：Execute 节点（按计划执行）

### 课件
1. 执行要有“防呆”：未知工具名直接报错
2. 每步结果要落地：写入 state + 可选写 artifacts（便于审计）

### 课堂跟做
实现 `execute_plan_node`：
- 遍历 steps
- 调用 ToolRegistry 或 SubagentExecutor
- 收集结果：`step_results`
当堂练习：
- 让一个计划包含 1 个工具失败步骤，观察 checker 如何处理

---

## 第4节（45min）：Check 节点（自检与修正）

### 课件
1. Checker 做什么：检查是否满足用户目标、是否缺关键引用/证据
2. 失败策略：补做 1~2 步 or 返回“缺口说明”

### 课堂跟做
实现 `check_node`：
- 输入：plan + step_results + 用户目标
- 输出：
  - `ok: true` → 进入 finalize
  - `ok: false` → 追加“补救步骤”并回到 execute（限制最多循环 K 次）

---

## 第4节补充：可落地的接口与终止规则

### 1) Plan 的字段（比示例多四个）
```json
{
  "goal": "调研 X 并写报告",
  "steps": [
    {
      "id": "s1",
      "action": "search",
      "input": {"query": "..."},
      "depends_on": [],
      "expect": "至少 3 条来源",
      "acceptance": "sources.length >= 3",
      "on_failure": "retry_once"
    },
    {
      "id": "s2",
      "action": "write_artifact",
      "input": {"title": "report", "content": "..."},
      "depends_on": ["s1"],
      "expect": "artifact",
      "acceptance": "artifact_id != null",
      "on_failure": "abort"
    }
  ],
  "max_steps": 8
}
```
四个必填字段：
| 字段 | 作用 | 缺失后果 |
|---|---|---|
| `depends_on` | 决定能否并行/顺序 | 执行顺序错、读到空结果 |
| `acceptance` | 每步的通过判据 | Checker 无法判断 |
| `on_failure` | 失败策略 | 一出错就整单崩 |
| `max_steps` | 防止计划无限膨胀 | 成本/延迟失控 |

### 2) Executor 的五条防呆
1. **未知工具名直接失败**，不要让模型“猜一个相近的”。
2. **每步超时**（如 60s），超时记为 `timeout`，不重试超过 2 次。
3. **依赖未满足不执行**，返回 `dependency_not_ready`。
4. **结果写回 State**，同时写一条事件（step_id/status/latency）。
5. **部分失败可继续**：非关键步骤失败，记录后继续；关键步骤失败，进入 Checker。

### 3) Checker 的两类检查
| 类型 | 例子 | 谁来做 |
|---|---|---|
| 确定性检查 | JSON schema、字段非空、来源数量、数值范围 | 代码 |
| 语义检查 | 是否回答目标、是否有矛盾、是否缺关键证据 | 模型 + rubric |
**Checker 输出**：
```json
{
  "ok": false,
  "score": 0.6,
  "gaps": [
    {"type": "missing_evidence", "step": "s1", "detail": "只有 1 条来源"},
    {"type": "unsupported_claim", "step": "s2", "detail": "结论 3 无引用"}
  ],
  "repair_steps": [
    {"id": "s3", "action": "search", "input": {"query": "..."}, "depends_on": ["s1"]}
  ]
}
```

### 4) 终止规则（四道闸，取先到）
| 闸 | 建议值 | 触发后 |
|---|---:|---|
| 最大循环轮数 | 2–3 | 输出 gap_report，转人工 |
| 最大总步数 | 8–12 | 停止，返回已完成部分 |
| 最大时长 | 5–10 分钟 | 取消，返回超时 |
| 连续失败次数 | 2 | 停止，返回错误 |
> 没有这四道闸，Checker 会把“修正”变成“无限重试”。

### 5) 最小状态字段
```python
state = {
    "goal": str,
    "plan": list[dict],
    "cursor": int,
    "step_results": dict[str, dict],
    "check": dict | None,
    "loop_count": int,
    "error": str | None,
}
```

### 6) 常见故障
| 现象 | 根因 | 处理 |
|---|---|---|
| 计划步骤不可执行 | 动作写成“分析一下” | 要求 action 是工具名/可执行动词 |
| Executor 读到空结果 | 忽略 depends_on | 依赖检查 |
| Checker 永远不通过 | 验收判据太模糊 | 把 acceptance 写成可计算条件 |
| 无限修复 | 没有四道闸 | 加 loop_count/max_steps/timeout |
| 修复步骤重复原步骤 | 没有看 step_results | 修复前先查已有哪些证据 |
| 报告缺引用 | 生成时没带 source_id | 报告模板强制引用 |

---

## 当天作业

### 必做
- graph 里出现 Planner/Executor/Checker 至少 3 个节点
- 执行能按 plan 调工具，结果可追溯（state 或 artifacts）
- checker 有循环上限（避免死循环）

### 选做
- checker 失败时产出 `gap_report.md`（缺口报告）
- plan 支持并行步骤（对接 Day11 subagent）

### 提交物
- `artifacts/day12_plan.json`：一次真实运行的计划
- `artifacts/day12_report.md`：最终报告产物

### 自测
- 你能解释：为什么 checker 要有循环上限吗？

---

## 本日速查
| 项 | 内容 |
|---|---|
| 产出 | 在 runtime 中加入“计划节点”和“检查节点”，提升稳定性 |
| 验收 | graph 里出现 Planner/Executor/Checker 至少 3 个节点 |
| 故障 | 无限修复 → 四道闸 |
| 前置 | 完成上一天作业，环境可启动 |
| 加练 | 改一个参数/加一个边界，写进 README |
| 提交 | 代码 + README + smoke/测试 |

## 关联
- 代码骨架：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/06-每日代码骨架补编（下）Day12-Day21]]
- 上一天：[[220-AI工程与智能体学习/020-agent学习教程/每日/Day11]]
- 下一天：[[220-AI工程与智能体学习/020-agent学习教程/每日/Day13]]
- 教师提示：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/01-教师总教案]]
- 验收与故障：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/03-每日验收与故障库]]
