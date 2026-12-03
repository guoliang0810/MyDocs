---
title: 220 AI Engineering & Agents · English Index
tags: [MOC, EN, Index]
status: active
updated: 2026-11-23
owner: Liu Guoliang
version: 1.1
---

# 220 AI Engineering & Agents · English Index

> A working knowledge base for turning LLM demos into **deliverable, operable, testable agent systems**.
> Chinese is primary; this page is the English entry point.

## 1. Reading paths

| Path | For | Sequence |
|---|---|---|
| A | Beginner | LLM limits → Prompt → Course overview → Syllabus → Daily |
| B | Engineer | Agent axioms → Framework choice → LangGraph → RAG → Eval |
| C | Instructor | Syllabus → Teacher guide → Student handbook → Acceptance library → Reference architecture |

## 2. Core documents

| Area | Document | What it gives you |
|---|---|---|
| LLM limits | [[220-AI工程与智能体学习/010-基础理论/01-LLM-原理与局限]] | Six hard limits and mitigations |
| Prompting | [[220-AI工程与智能体学习/010-基础理论/02-Prompt-工程-进阶]] | Prompt layers, injection defense, versioning |
| Agent axioms | [[220-AI工程与智能体学习/010-基础理论/03-Agent-工程公理]] | Five axioms, capability boundary, failure classes |
| Context | [[220-AI工程与智能体学习/010-基础理论/04-上下文工程]] | Context budget, compression, memory split |
| RAG | [[220-AI工程与智能体学习/030-实战笔记/02-RAG检索增强生成/01-RAG-架构与实战]] | Five-stage pipeline, hybrid search, evals, ACL |
| State graphs | [[220-AI工程与智能体学习/030-实战笔记/03-LangGraph开发实战/01-LangGraph-核心概念]] | State, checkpoint, interrupt, topologies |
| Evaluation | [[220-AI工程与智能体学习/030-实战笔记/04-评测与可观测/01-Agent评测与可观测]] | Four-level eval, trace schema, regression |
| Security | [[220-AI工程与智能体学习/030-实战笔记/05-安全与权限/01-Agent安全工程]] | Threat model, permission matrix, sandbox |
| Tools/MCP | [[220-AI工程与智能体学习/030-实战笔记/06-工具与协议设计/01-工具与MCP设计]] | Tool contract, idempotency, MCP boundaries |
| Framework choice | [[220-AI工程与智能体学习/040-框架选型/01-Agent框架选型-2026]] | Weighted matrix, anti-patterns, lock-in |

Full summaries: [[00-English-Summaries]].

## 3. Five judgments

1. An agent is not a longer prompt; it needs state, tools, boundaries, and observability.
2. Frameworks do not guarantee correctness; tools, validation, and evals do.
3. RAG bottlenecks are retrieval and evaluation, not generation.
4. A local sandbox is not a security boundary; use containers/VMs for hostile input.
5. A course is judged by runnable artifacts, not by days lectured.

## 4. Status

- 63 documents; baseline snapshot + audit script.
- Round 1: structure/links/terminology; Round 2: code companions, security, tools, delivery; Round 3: runnable example, English summaries, go-live checklist.
- Metrics and gaps: [[220-AI工程与智能体学习/_meta/audit/round5-report]].

## 5. Related

- Chinese index: [[00-知识库索引]]
- Standards: [[220-AI工程与智能体学习/_meta/00-知识库规范]]
- Glossary: [[220-AI工程与智能体学习/_meta/02-术语表]]
