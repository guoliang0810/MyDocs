---
title: LangGraph 核心概念与工程用法
tags: [LangGraph, 编排, 状态机, 实战]
status: active
updated: 2026-11-22
owner: 刘国亮
confidence: medium
---

# LangGraph 核心概念与工程用法

> LangGraph 不是“更复杂的 Chain”，而是把智能体流程建模为**可持久化、可中断、可回放的状态图**。
> 本文只讲稳定概念与工程判据；具体 API 以官方文档为准，代码为示意骨架。

## 适用读者与前置

- 读者：已能用 Python 写 FastAPI 服务、理解 LLM 工具调用的工程师。
- 前置：[[220-AI工程与智能体学习/010-基础理论/01-LLM-原理与局限]]、[[220-AI工程与智能体学习/030-实战笔记/01-大模型基础与Prompt/02-Prompt-工程-进阶]]
- 不适用：只想写一次性脚本、不需要恢复/人工介入的场景；那用普通函数或 LCEL 更省。

## 1. 一句话结论

> **LangGraph 的价值不在“多智能体”，而在“把不确定的 LLM 调用，放进确定的流程边界里”。**

它解决四个工程问题：

| 问题 | 没有 LangGraph 时 | LangGraph 的做法 |
|---|---|---|
| 流程不可见 | `while True` + if/else，出错难定位 | 节点/边显式建模，可画图 |
| 不能恢复 | 进程崩了，上下文全丢 | Checkpoint 持久化，按 thread 恢复 |
| 不能人工介入 | 只能一口气跑完 | `interrupt` 暂停，等人确认 |
| 不能测试 | 只能端到端碰运气 | 单节点可单测，边可断言 |

## 2. 核心模型

### 2.1 五个基本对象

| 对象 | 作用 | 工程要点 |
|---|---|---|
| State | 全图共享的状态（消息、文件、计划、错误） | 只放“跨节点需要”的数据；大对象放外部存储，State 存引用 |
| Node | 一个执行步骤（调模型、调工具、读文件） | 纯函数优先；输入 State，输出增量 |
| Edge | 固定跳转 | 表达确定性流程 |
| Conditional Edge | 按条件跳转 | 条件函数必须可测试、无副作用 |
| Checkpointer | 持久化每一步状态 | 按 `thread_id` 隔离；要设保留期与清理策略 |

### 2.2 最小骨架（示意）

```python
from typing import Annotated, Literal, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

class State(TypedDict):
    messages: Annotated[list, lambda a, b: a + b]  # reducer：追加而不是覆盖
    plan: list[str]
    cursor: int
    error: str | None

def plan_node(state: State) -> dict:
    # 调 LLM 产出结构化计划；失败时写 error，不抛异常穿透
    return {"plan": ["检索", "计算", "写报告"], "cursor": 0}

def execute_node(state: State) -> dict:
    step = state["plan"][state["cursor"]]
    # 调工具；把结果追加到 messages
    return {"messages": [{"role": "tool", "content": f"done: {step}"}],
            "cursor": state["cursor"] + 1}

def check_node(state: State) -> dict:
    # 校验产物/数值/格式；返回 error 或 None
    return {"error": None}

def route(state: State) -> Literal["execute", "finish", "repair"]:
    if state.get("error"):
        return "repair"
    if state["cursor"] >= len(state["plan"]):
        return "finish"
    return "execute"

builder = StateGraph(State)
builder.add_node("plan", plan_node)
builder.add_node("execute", execute_node)
builder.add_node("check", check_node)
builder.add_node("repair", lambda s: {"error": None})
builder.add_edge(START, "plan")
builder.add_edge("plan", "execute")
builder.add_edge("execute", "check")
builder.add_conditional_edges("check", route, {"execute": "execute", "repair": "repair", "finish": END})
builder.add_edge("repair", "execute")
graph = builder.compile(checkpointer=InMemorySaver())

# 运行时必须给 thread_id，否则无法恢复
graph.invoke({"messages": [], "plan": [], "cursor": 0, "error": None},
             config={"configurable": {"thread_id": "demo-001"}})
```

> 这段代码是**结构示意**：不同 LangGraph 版本的 State 定义、Checkpointer 导入路径可能不同。
> 复制前先对照官方文档；不要把本文当 API 参考。

### 2.3 Reducer：State 最容易踩的坑

- 默认行为是“覆盖”。
- 多条消息/多个子任务结果需要“追加”时，必须显式声明 reducer（如 `operator.add` 或自定义合并函数）。
- 并发分支写同一个 key 时，没有 reducer 会互相覆盖；有 reducer 也要保证合并顺序可解释。

**判据**：如果一个 key 会被两个以上节点写，就必须定义合并规则，否则不要并行。

### 2.4 Checkpoint：不是“日志”，是“可恢复的执行现场”

| 要存 | 不要存 |
|---|---|
| 消息、计划、游标、错误、人工确认结果 | 大模型权重、原始大文件、密钥明文 |
| 产物引用（路径/对象存储 key） | 全量向量库快照 |
| 节点版本与图版本 | 与业务无关的调试噪声 |

工程要求：

1. `thread_id` 由网关生成，不能由用户任意指定。
2. 每次图结构变更，升级 `graph_version`；旧 checkpoint 不保证可恢复。
3. 设 TTL 与归档策略；否则存储会无限增长。
4. 恢复时先校验 checkpoint 与当前图版本是否兼容。

### 2.5 Interrupt：人工介入的正确位置

适合中断的节点：

- 对外发送（邮件、报价、工单）
- 删除/覆盖/付款等不可逆操作
- 高风险数值结论（仿真结果、医疗建议）
- 计划变更（子任务超过预算）

不适合：

- 每个工具调用都中断（人会被烦死）
- 纯读取、可重试的操作

**模式**：`执行到关键节点 → interrupt( payload) → 人确认/修改 → resume(Command)`。
确认结果要写回 State，不能只存在前端。

### 2.6 子图与 Subagent

| 方式 | 适用 | 代价 |
|---|---|---|
| 子图（Subgraph） | 子流程与主流程共享部分状态，需要统一 checkpoint | 状态耦合，调试复杂 |
| 独立 Subagent | 子任务上下文独立，结果只需摘要回传 | 需要并发、超时、聚合、错误隔离 |
| 工具内调用 | 子任务很短、无需多步 | 不适合长任务 |

**判据**：子任务是否需要“自己的上下文与预算”？需要 → 独立 Subagent；只是主流程的一段 → 子图。

## 3. 四种常用拓扑

### 3.1 Planner → Executor → Checker（推荐做复杂任务）

```
plan → execute → check ──ok──→ finish
         ↑          │
         └──repair──┘
```

- 适合：报告生成、参数扫描、仿真前处理。
- 关键：Checker 必须独立于 Executor（不同提示/不同模型/规则校验），否则自己检查自己等于没检查。
- 终止条件：最大轮数、最大 token、最大时长、连续失败次数，四者取先到。

### 3.2 Supervisor（主管分派）

```
supervisor → worker A
           → worker B
           → worker C
           ← 结果汇总
```

- 适合：多领域子任务（检索、计算、写作）。
- 风险：Supervisor 误判导致死循环；必须限制分派次数与总预算。

### 3.3 Map-Reduce（批量并行）

```
split → [worker × N] → reduce
```

- 适合：多工况、多文件、多候选方案。
- 风险：N 太大导致限流/成本爆炸；要设并发上限与失败重试上限。

### 3.4 Human-in-the-loop（审批）

```
draft → review(interrupt) → approved → publish
                          → rejected → draft
```

- 适合：对外内容、合同、报价、高风险操作。
- 关键：拒绝原因要结构化写回，否则下一轮还会犯同样的错。

## 4. 与 LangChain、CrewAI 的边界

| 维度 | LangChain（LCEL） | LangGraph | CrewAI |
|---|---|---|---|
| 核心抽象 | 管道/组件 | 状态图 | 角色团队 |
| 适合 | 线性 RAG、简单链 | 有状态、可恢复、需人工介入 | 快速搭多角色 Demo |
| 控制力 | 中 | 高 | 中 |
| 可恢复 | 弱 | 强（Checkpoint） | 取决于封装 |
| 学习曲线 | 低 | 中高 | 低 |
| 生产建议 | 简单链路 | 复杂业务流程 | 原型/短流程 |

> 选型不是“哪个更强”，而是“你的流程是否需要显式状态、恢复与人工介入”。需要 → LangGraph；不需要 → 更轻的方案。

## 5. 失败模式

| 现象 | 根因 | 处理 |
|---|---|---|
| 图跑飞/死循环 | 条件边没有终止条件 | 加最大轮数、最大时长、连续失败阈值 |
| 状态越跑越大 | 把所有工具输出塞进 State | 大结果存对象存储，State 只存引用与摘要 |
| 并发结果互相覆盖 | 多节点写同一 key，无 reducer | 定义 reducer 或改为串行 |
| 恢复后行为不一致 | 图版本/提示版本变了 | checkpoint 记录版本；升级时拒绝旧 checkpoint |
| 人工确认后仍执行旧计划 | 确认结果没写回 State | resume 时用 `Command` 更新 State，并重新校验 |
| 单测写不了 | 节点里直接调外部 API/读全局变量 | 依赖注入；节点只做纯变换，副作用放适配器 |
| 成本失控 | 每个节点都用最强模型 | 分层模型：规划用强模型，抽取/格式化用便宜模型 |

## 6. 验收清单

- [ ] 每个节点有明确的输入/输出与失败返回
- [ ] 每条条件边都有终止条件与默认分支
- [ ] State 中无大对象、无密钥明文
- [ ] 有 `thread_id` 隔离与 checkpoint TTL
- [ ] 至少一个节点可单测（不依赖真实 LLM）
- [ ] 有最大轮数/最大时长/最大成本三道闸
- [ ] 人工介入节点有“拒绝原因”回写
- [ ] 图版本与提示版本可追溯

## 7. 与 Mini-DeerFlow 的映射

| 课程模块 | LangGraph 对应 |
|---|---|
| Lead Agent | 主图 |
| Middleware 链 | 节点前后钩子/子图 |
| Subagent | 独立子图或独立执行器 |
| Thread 目录 | State 存 `thread_id`，节点通过 Sandbox 访问 |
| Artifacts | State 存引用，产物写对象存储 |
| 可观测性 | 每个节点发事件，带 `trace_id`/`node`/`status` |

## 8. 关联文档

- 上游（先读）：[[220-AI工程与智能体学习/010-基础理论/01-LLM-原理与局限]]、[[220-AI工程与智能体学习/030-实战笔记/01-大模型基础与Prompt/02-Prompt-工程-进阶]]、[[220-AI工程与智能体学习/010-基础理论/04-上下文工程]]
- 下游（接着读）：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/00-课纲与里程碑]]、[[220-AI工程与智能体学习/040-框架选型/01-Agent框架选型-2026]]
- 对照/归档：[[220-AI工程与智能体学习/090-归档-历史快照/技术栈旧版/01-LangChain-0.x-核心组件-历史快照]]
- 术语：[[220-AI工程与智能体学习/_meta/02-术语表]]
