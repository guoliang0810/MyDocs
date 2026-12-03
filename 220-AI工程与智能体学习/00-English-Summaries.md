---
title: English Summaries
tags: [EN, Summary, Index]
status: active
updated: 2026-11-23
owner: Liu Guoliang
version: 1.0
---

# English Summaries

> One-screen English map of the core documents. Full text is in Chinese; use these lines to decide what to read.

## 1. Core documents

| Document | One-line summary | Key takeaway |
|---|---|---|
| [[220-AI工程与智能体学习/010-基础理论/01-LLM-原理与局限]] | Why LLMs fail in engineering | Six hard limits: hallucination, arithmetic, instruction decay, knowledge cutoff, non-determinism, prompt injection |
| [[220-AI工程与智能体学习/010-基础理论/02-Prompt-工程-进阶]] | Prompt as a program | Specify task, input, constraints, output schema, and failure handling; version and evaluate |
| [[220-AI工程与智能体学习/010-基础理论/03-Agent-工程公理]] | Agent boundaries and failure taxonomy | Five axioms; reliability ≤ weakest link; permissions live in code, not prompts |
| [[220-AI工程与智能体学习/010-基础理论/04-上下文工程]] | What enters the context window | Budget layers, six compression methods, memory vs context |
| [[220-AI工程与智能体学习/030-实战笔记/02-RAG检索增强生成/01-RAG-架构与实战]] | RAG as a five-stage pipeline | Chunk → index → retrieve → augment → evaluate; ACL filtering is mandatory |
| [[220-AI工程与智能体学习/030-实战笔记/03-LangGraph开发实战/01-LangGraph-核心概念]] | State graphs for agents | State, node, edge, checkpointer, interrupt; four topologies |
| [[220-AI工程与智能体学习/030-实战笔记/04-评测与可观测/01-Agent评测与可观测]] | How to prove it works | Unit/trajectory/end-to-end/online eval; trace schema; regression gates |
| [[220-AI工程与智能体学习/030-实战笔记/05-安全与权限/01-Agent安全工程]] | Agent security | Threat model, six defense layers, permission matrix, sandbox, audit |
| [[220-AI工程与智能体学习/030-实战笔记/06-工具与协议设计/01-工具与MCP设计]] | Tool contracts | Eight-part contract: name, description, schema, return, timeout, idempotency, permission, version |
| [[220-AI工程与智能体学习/040-框架选型/01-Agent框架选型-2026]] | Framework selection | Weighted decision matrix; no “best” framework, only fit |

## 2. Five judgments

1. An agent is not a longer prompt; it needs state, tools, boundaries, and observability.
2. Frameworks do not guarantee correctness; tools, validation, and evals do.
3. RAG bottlenecks are retrieval and evaluation, not generation.
4. A local sandbox is not a security boundary; use containers/VMs for hostile input.
5. A course is judged by runnable artifacts, not by days lectured.

## 3. How to use

- Start with [[00-Index-EN]] for paths.
- Use [[00-知识库索引]] for the full Chinese map.
- For metrics and gaps, see [[220-AI工程与智能体学习/_meta/audit/round5-report]].

## 4. Related

- [[00-Index-EN]]
- [[00-知识库索引]]
- [[220-AI工程与智能体学习/_meta/02-术语表]]
