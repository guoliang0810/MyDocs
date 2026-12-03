---
title: OpenAI Agent 演进（历史快照）
tags: [归档, OpenAI, Operator, Assistants, 历史快照]
status: archive
updated: 2026-11-23
owner: 刘国亮
source: 原 OpenAI-Operator.md（完整旧文见基线快照）
confidence: low
---

# OpenAI Agent 演进（历史快照）

> [!WARNING] 历史快照 — 原文件含虚构 API 版本，不作为当前事实来源
> **核查日期**：2026-10-26（原始）；2026-11-23 压缩
> **原文件问题**：虚构“Assistants API v3”；把 Operator 写成“代号”；把 Routines 当 Swarm 原语；能力归属写错。

## 1. 已核实

| 事实 | 说明 |
|---|---|
| Operator 是正式产品名 | 2025-01-23 研究预览；使用自己的浏览器；Pro 用户（美国） |
| 不接管用户本地电脑 | 只在浏览器沙箱中操作 |
| 后续并入 ChatGPT agent | 独立站 sunset；具体日期以 OpenAI 公告为准 |
| Assistants API 仅 v1/v2 | 已弃用；官方 FAQ 称 2026 年 8 月移除 |
| Responses API 承接新能力 | 文件检索、代码解释、分支等 |
| Swarm 原语是 Agents + Handoffs | Routines 是 client-side pattern |

## 2. 已证伪/存疑

| 原文表述 | 核查结果 | 教训 |
|---|---|---|
| “Assistants API v3 (2026)” | 不存在 | 版本号查 release notes |
| “Operator 代号” | 是正式产品名 | 产品名不要猜 |
| “接管用户电脑” | 只操作自己的浏览器 | 能力边界写清 |
| “Routines + Handoffs 是原语” | 原语是 Agents + Handoffs | 不要把 pattern 当原语 |
| 分支/File Search 属 Assistants API | 属 Responses API | 能力归属核对 |

## 3. 工程启示

- 依赖厂商 API 要维护“弃用日历”，并保留可切换的备选。
- 多智能体的核心是 handoff（谁接、传什么、失败退回给谁），不是“一群 Agent 聊天”。
- Computer Use 必须用独立浏览器/沙箱；高风险动作人工确认。

## 4. 来源

- [OpenAI: Introducing Operator](https://openai.com/index/introducing-operator/)
- [OpenAI Help: Assistants API (v2) FAQ](https://help.openai.com/en/articles/8550641-assistants-api-v2-faq)
- [OpenAI: Assistants migration guide](https://developers.openai.com/api/docs/assistants/migration)

## 5. 关联

- 框架选型：[[040-框架选型/01-Agent框架选型-2026]]
- 工程公理：[[010-基础理论/03-Agent-工程公理]]
- 索引：[[00-知识库索引]]
