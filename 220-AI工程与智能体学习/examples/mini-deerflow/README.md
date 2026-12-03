---
title: Mini-DeerFlow 示例仓库
tags: [示例, 代码, 课程]
status: active
updated: 2026-11-23
owner: 刘国亮
---

# Mini-DeerFlow（最小可运行示例）

> 21 天课程的“参考骨架”：线程隔离、工具边界、plan→execute→check、产物下载。
> 核心逻辑不依赖第三方库；FastAPI 只是适配层。

## 1. 目录

```
mini-deerflow/
  app/
    core.py        # Store / Sandbox / ToolRegistry / Runtime（stdlib）
    main.py        # FastAPI 适配层（可选依赖）
  tests/
    test_core.py   # stdlib unittest，可直接跑
  scripts/
    smoke.py       # 端到端自检（不依赖 FastAPI）
  requirements.txt
  pyproject.toml
  .env.example
```

## 2. 运行核心测试（无需安装依赖）

```bash
python -m unittest discover -s tests -v
```

预期：5 个用例通过。

## 3. 运行 API（需要 FastAPI）

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

```bash
curl -s localhost:8000/health
curl -s -X POST localhost:8000/threads -H 'Content-Type: application/json' -d '{"title":"demo"}'
curl -s -X POST localhost:8000/threads/<thread_id>/messages \
  -H 'Content-Type: application/json' -d '{"content":"写一份热设计报告"}'
curl -s localhost:8000/threads/<thread_id>/artifacts
```

```bash
python -m pip install -r requirements-dev.txt
pytest -q
```

> 未安装 fastapi 时，`tests/test_api.py` 自动跳过；`tests/test_core.py` 不需要任何依赖。

## 4. API

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/health` | 健康检查 |
| POST | `/threads` | 创建线程 |
| GET | `/threads` | 线程列表 |
| POST | `/threads/{id}/messages` | 运行一次任务 |
| GET | `/threads/{id}/artifacts` | 产物列表 |
| GET | `/threads/{id}/artifacts/{aid}` | 下载产物 |

## 5. 边界（故意不做）

- 不做真实 LLM 调用：`search` 返回 mock，保证测试可复现。
- 不做数据库：内存 Store，重启即丢。
- 不做完整鉴权：只演示线程隔离与路径沙箱。
- 不做并发/子代理：留给 Day11 扩展。

## 6. 从示例到课程

| 课程 Day | 在示例上改什么 |
|---|---|
| Day02 | 把 `ToolRegistry.search` 换成 `LLMClient` |
| Day04 | 给工具加 schema/错误码 |
| Day05 | 已有 `Sandbox`，加产物元数据/下载 |
| Day06 | 在 `Runtime.run` 前后加 middleware |
| Day07 | 把 `BASE` 改成 per-thread 目录 |
| Day11 | 把 plan 的步骤改成并发 |
| Day13 | 给 `Sandbox` 加命令白名单 |
| Day17 | 给每一步加 trace/event |
| Day18 | 给工具加 scope 校验 |

## 7. 关联

- 参考架构：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/04-Mini-DeerFlow参考架构]]
- 代码补编：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/05-每日代码骨架补编（上）Day02-Day11]]、[[220-AI工程与智能体学习/020-agent学习教程/课程资料/06-每日代码骨架补编（下）Day12-Day21]]
- 验收：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/03-每日验收与故障库]]
