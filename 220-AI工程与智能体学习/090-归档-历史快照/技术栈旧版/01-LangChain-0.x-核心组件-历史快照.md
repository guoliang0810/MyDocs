---
title: LangChain 0.x 核心组件（历史快照）
tags: [归档, LangChain, 历史快照]
status: archive
updated: 2026-11-23
owner: 刘国亮
source: 原 030-实战笔记/03-LangChain开发实战/01-LangChain核心组件.md（完整旧文见基线快照）
confidence: low
---

# LangChain 0.x 核心组件（历史快照）

> [!WARNING] 历史快照 — 代码 API 已全部废弃，不用于新项目
> **核查日期**：2026-10-26
> **处理**：完整旧文已留存于 `090-归档-历史快照/_baseline-2026-11-22/`；本文只保留“组件分类学 + 迁移映射”。
> **现行替代**：[[030-实战笔记/03-LangGraph开发实战/01-LangGraph-核心概念]]。

## 1. 迁移映射

| 旧写法 | 现状 | 替代 |
|---|---|---|
| `initialize_agent` | 已弃用 | `create_agent` 或 LangGraph |
| `AgentType.ZERO_SHOT_REACT_DESCRIPTION` | 已弃用 | `create_agent(..., tools=...)` |
| `LLMChain` | 已弃用 | LCEL `prompt \| model \| parser` |
| `SequentialChain` | 已弃用 | LCEL 管道 |
| `RouterChain` | 已弃用 | `RunnableBranch` |
| `ConversationBufferMemory` | 已弃用 | `RunnableWithMessageHistory` |

## 2. 仍然有效的分类学

| 组件 | 作用 | 今天用什么 |
|---|---|---|
| Model I/O | 模型/提示/解析 | 任意 SDK + Pydantic |
| Retrieval | 加载/切分/向量库/检索 | RAG 五段流水线 |
| Chains | 线性编排 | LCEL 或普通函数 |
| Memory | 对话状态 | 外部 State/Checkpoint |

## 3. 教训

- 不要在教程里写“可复制代码”却不锁版本；API 一废弃，文档就变成负债。
- 组件分类学比具体 API 更长寿；保留“为什么这样分层”，删掉“怎么调这个函数”。
- 复杂 Agent 优先用显式状态图（LangGraph），不要用高层 Agent 抽象掩盖控制流。

## 4. 关联

- 替代：[[030-实战笔记/03-LangGraph开发实战/01-LangGraph-核心概念]]
- 课程：[[020-agent学习教程/每日/Day03]]
- 索引：[[00-知识库索引]]
