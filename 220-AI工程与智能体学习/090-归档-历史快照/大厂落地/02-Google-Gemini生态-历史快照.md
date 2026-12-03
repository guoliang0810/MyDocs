---
title: Google Gemini 生态（历史快照）
tags: [归档, Google, Gemini, 历史快照]
status: archive
updated: 2026-11-23
owner: 刘国亮
source: 原 Google-Gemini-Eco.md（完整旧文见基线快照）
confidence: low
---

# Google Gemini 生态（历史快照）

> [!WARNING] 历史快照 — 原文件含虚构产品名，不作为当前事实来源
> **核查日期**：2026-10-26（原始）；2026-11-23 压缩
> **原文件问题**：虚构“Google Workspace Agents”“Android Intent 扩展”；把 Vertex AI Agent Builder 当现状。

## 1. 已核实

| 事实 | 说明 |
|---|---|
| Workspace Studio | 原 Workspace Flows；GA 日期以官方为准 |
| Android App Extensions | 让 Gemini 调用 App 能力的机制；不是“Intent 扩展” |
| Gemini Enterprise Agent Platform | Google Cloud 已推出；Vertex AI Agent Builder 品牌/入口调整 |
| Project Astra | 实时视频理解与记忆的研究方向 |
| Search Grounding | 用 Google 搜索给回答接地 |
| Gemini 原生多模态 | 文本/图像/音频/视频；具体上限以官方为准 |

## 2. 已证伪/存疑

| 原文表述 | 核查结果 | 教训 |
|---|---|---|
| “Google Workspace Agents” | 无此名；是 Workspace Studio | 产品名查官方 |
| “Android Intent 扩展” | 是 Android App Extensions | 不要直译/造名 |
| “Vertex AI Agent Builder” | 已更名/重组 | 品牌会退役 |
| “Gemini 2.0 / 3.0” | 正式名 Gemini 3，无 3.0 | 版本号不要加小数点 |
| “Gemini Nano 内置三星旗舰” | 部分不实 | 生态合作分开说 |

## 3. 工程启示

- 生态绑定越深，迁移成本越高；模型/工具/存储/鉴权要可替换。
- Grounding 降幻觉，但不是事实保证；仍要引用与校验。
- 端侧适合隐私/低延迟/离线；复杂规划仍要云端。

## 4. 来源

- [Google Cloud: Introducing Gemini Enterprise Agent Platform](https://cloud.google.com/blog/products/ai-machine-learning/introducing-gemini-enterprise-agent-platform)
- [Google Cloud: Vertex AI Agent Builder](https://cloud.google.com/blog/products/ai-machine-learning/more-ways-to-build-and-scale-ai-agents-with-vertex-ai-agent-builder)
- [Google Workspace: Introducing Workspace Studio](https://workspace.google.com/blog/product-announcements/introducing-google-workspace-studio-agents-for-everyday-work)

## 5. 关联

- 框架选型：[[040-框架选型/01-Agent框架选型-2026]]
- 工程公理：[[010-基础理论/03-Agent-工程公理]]
- 索引：[[00-知识库索引]]
