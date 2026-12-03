---
title: Microsoft Agent 生态（历史快照）
tags: [归档, Microsoft, MAF, AutoGen, 历史快照]
status: archive
updated: 2026-11-23
owner: 刘国亮
source: 原 Microsoft-Autonomous-Agents.md（完整旧文见基线快照）
confidence: low
---

# Microsoft Agent 生态（历史快照）

> [!WARNING] 历史快照 — 原文件缺关键生态变更，不作为当前事实来源
> **核查日期**：2026-10-26（原始）；2026-11-23 压缩
> **原文件问题**：未提 AutoGen/Semantic Kernel 维护模式；未提 MAF 1.0 GA；Magentic-One 角色不全。

## 1. 已核实

| 事实 | 说明 |
|---|---|
| Copilot Studio 源自 Power Virtual Agents | 2023-11 品牌停用/演进 |
| Autonomous Agents | 可后台触发流程，不只是聊天 |
| Dynamics 365 / M365 Copilot 整合 | 销售、客服、供应链、Teams/Word |
| Magentic-One 角色 | Orchestrator / WebSurfer / FileSurfer / Coder / ComputerTerminal |
| MAF 1.0 GA | 2026-04-02；AutoGen + Semantic Kernel 收敛 |
| AutoGen / Semantic Kernel | 已进入维护模式 |

## 2. 已证伪/存疑

| 原文表述 | 核查结果 | 教训 |
|---|---|---|
| “AutoGen 2.0 有改进” | 已维护模式，2.0 不是主线 | 不用旧版本代表现状 |
| 未提 SK 停更 | 已停更/维护 | 生态变更要跟踪 |
| 未提 MAF 1.0 GA | 2026-04-02 GA | 继任者必须写 |
| Magentic-One 只有 4 角色 | 漏 ComputerTerminal | 清单要核对 |

## 3. 工程启示

- 选 MAF 的理由通常是 Azure/.NET 生态与合规，不是“多智能体更强”。
- 框架进入维护模式不等于立刻不能用，但新特性/补丁/社区答案会滞后。
- 多智能体按“能力”分工，不按“人格”分工；角色越少越好。

## 4. 来源

- [Microsoft DevBlogs: MAF at BUILD 2026](https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-at-build-2026-announce/)

## 5. 关联

- 框架选型：[[040-框架选型/01-Agent框架选型-2026]]
- 工程公理：[[010-基础理论/03-Agent-工程公理]]
- 索引：[[00-知识库索引]]
