---
title: Mini-DeerFlow 参考架构
tags: [课程, 架构, 参考实现, Mini-DeerFlow]
status: active
updated: 2026-11-22
owner: 刘国亮
version: 1.0
---

# Mini-DeerFlow 参考架构

> 这是 21 天课程的“目标架构”，不是唯一答案。
> 用途：当你在 Day16 画架构图时，有一个可对照的基线；当你在 Day21 答辩时，知道该讲哪些边界。

## 1. 总览

```
Client
  │ HTTP/SSE
  ▼
Gateway（鉴权/校验/统一响应/限流）
  │
  ▼
Runtime（状态图 + Middleware 链）
  │            │
  │            ├── Tools（read/write/search/report）
  │            ├── Subagents（并发/超时/聚合）
  │            └── Memory（短期摘要 + 长期事实）
  ▼
Sandbox（路径虚拟化/命令白名单/资源限制）
  │
  ▼
Storage（workspace/uploads/artifacts/checkpoint/event）
```

## 2. 模块职责

| 模块 | 输入 | 输出 | 依赖 | 不做什么 |
|---|---|---|---|---|
| Gateway | HTTP 请求 | JSON/SSE | Runtime | 不写编排 |
| Runtime | thread_id + 消息 | 事件/产物 | Tools/Subagents/Memory | 不直接读文件 |
| Tools | 结构化参数 | 结构化结果 | Sandbox/外部 API | 不写跨工具流程 |
| Sandbox | 虚拟路径/命令 | 文件/执行结果 | OS/容器 | 不做业务判断 |
| Memory | 事实/查询 | 事实列表 | DB/向量库 | 不存全量对话 |
| Subagents | 子任务 | 结果摘要 | Runtime/LLM | 不直接对外 |
| Storage | 读写请求 | 持久化 | DB/对象存储 | 不写业务逻辑 |

## 3. 数据模型（最小）

```python
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class Thread:
    thread_id: str
    tenant_id: str
    title: str
    created_at: datetime
    status: str = "active"       # active|archived|deleted

@dataclass
class Message:
    message_id: str
    thread_id: str
    role: str                    # user|assistant|tool|system
    content: str
    created_at: datetime
    trace_id: str | None = None

@dataclass
class Artifact:
    artifact_id: str
    thread_id: str
    title: str
    path: str                    # 虚拟路径
    type: str                    # md|json|png
    size: int
    created_at: datetime
    created_by: str              # agent|user|tool

@dataclass
class Event:
    event_id: str
    thread_id: str
    trace_id: str
    type: str                    # step|tool|artifact|error|interrupt
    payload: dict
    created_at: datetime
```

## 4. 核心接口（Python Protocol）

### 4.1 LLMClient

```python
class LLMClient(Protocol):
    def chat(self, messages: list[dict], tools: list[dict] | None = None,
             temperature: float = 0.2, timeout: float = 60) -> dict: ...
```

要求：

- 返回统一结构：`content`、`tool_calls`、`usage`、`model`。
- 超时/限流/5xx 分类；可重试的才重试。
- 记录 `prompt_version`、`model`、`tokens`。

### 4.2 Tool

```python
class Tool(Protocol):
    name: str
    description: str
    schema: dict          # JSON Schema
    def run(self, args: dict, ctx: ToolContext) -> ToolResult: ...
```

`ToolContext` 至少包含：`tenant_id`、`thread_id`、`trace_id`、`sandbox`、`memory`、`user_scope`。

`ToolResult`：

```python
@dataclass
class ToolResult:
    ok: bool
    data: dict | None
    error_code: str | None
    error_message: str | None
    latency_ms: int
```

### 4.3 Sandbox

```python
class Sandbox(Protocol):
    def read_file(self, virtual_path: str) -> bytes: ...
    def write_file(self, virtual_path: str, content: bytes) -> str: ...
    def list_dir(self, virtual_path: str) -> list[dict]: ...
    def execute(self, cmd: list[str], timeout: int = 30) -> dict: ...
```

要求：路径先 `resolve()` 再校验前缀；命令用参数数组；资源上限。

### 4.4 Memory

```python
class Memory(Protocol):
    def add(self, tenant_id: str, thread_id: str, fact: dict) -> str: ...
    def search(self, tenant_id: str, query: str, k: int = 5) -> list[dict]: ...
    def delete(self, tenant_id: str, fact_id: str) -> bool: ...
```

要求：tenant 隔离、来源、置信度、TTL、去重。

### 4.5 SubagentExecutor

```python
class SubagentExecutor(Protocol):
    def submit(self, task: dict, ctx: dict) -> str: ...       # 返回 task_id
    def get(self, task_id: str) -> dict: ...                  # 状态/结果
    def cancel(self, task_id: str) -> bool: ...
```

要求：并发上限、超时、取消、部分失败聚合、幂等键。

## 5. Gateway API（最小）

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/health` | 健康检查 |
| POST | `/threads` | 创建线程 |
| GET | `/threads/{id}` | 线程信息 |
| POST | `/threads/{id}/messages` | 发消息（同步/流式） |
| GET | `/threads/{id}/messages` | 历史 |
| POST | `/threads/{id}/uploads` | 上传 |
| GET | `/threads/{id}/artifacts` | 产物列表 |
| GET | `/threads/{id}/artifacts/{aid}` | 下载 |
| GET | `/threads/{id}/events` | 事件（轮询/SSE） |
| GET | `/tools` | 工具列表 |

统一响应：

```json
{"data": {}, "error": null}
{"data": null, "error": {"code": "THREAD_NOT_FOUND", "message": "..."}}
```

## 6. Runtime 状态

```python
state = {
    "thread_id": str,
    "tenant_id": str,
    "messages": list,          # reducer: append
    "summary": str,            # 压缩后的历史
    "plan": list,
    "cursor": int,
    "step_results": dict,
    "artifacts": list,
    "error": str | None,
    "loop_count": int,
    "budget": {"tokens": int, "deadline": float},
}
```

**规则**：大对象（文件/向量）不放 state，放引用；跨节点写的 key 必须有 reducer。

## 7. 错误模型

| 层级 | 错误码示例 | 处理 |
|---|---|---|
| 网关 | `AUTH_REQUIRED`、`RATE_LIMITED` | 401/429 |
| 线程 | `THREAD_NOT_FOUND` | 404 |
| 工具 | `TOOL_TIMEOUT`、`TOOL_BAD_ARGS` | 重试/回传模型 |
| 沙箱 | `PATH_OUTSIDE_SANDBOX` | 403 |
| 模型 | `MODEL_OVERLOADED` | 退避/切备选 |
| 编排 | `MAX_STEPS_EXCEEDED` | 停止/转人工 |
| 预算 | `BUDGET_EXCEEDED` | 降级/拒答 |

## 8. 配置分层

```
默认值（代码） → 环境变量（部署） → 请求级（租户/线程） → 实验开关
```

优先级从低到高；最终配置要能打印/审计。密钥只从环境/密钥管理注入，不入库、不入日志。

## 9. 测试策略

| 层 | 测什么 | 工具 |
|---|---|---|
| 单元 | 节点/工具/路径校验 | pytest |
| 契约 | API 响应结构/错误码 | schemathesis/pytest |
| 集成 | 一次完整任务 | 测试 harness |
| 回归 | 评测集 | 自建 runner |
| 故障 | 超时/500/越权 | mock/fault injection |

## 10. 部署

| 形态 | 适合 | 注意 |
|---|---|---|
| 单机 | 课程/演示 | 无高可用 |
| 容器 | 生产 | 资源限制/健康检查 |
| 云托管 | 快速上线 | 数据出境/锁定 |
| 私有化 | 金融/工业 | 依赖/升级/运维 |

## 11. 与 21 天的映射

| 模块 | 对应 Day |
|---|---|
| Gateway | Day01/10/16 |
| Runtime/状态图 | Day03/06/12 |
| Tools | Day04/14 |
| Sandbox | Day05/13 |
| Memory | Day08/09 |
| Subagents | Day11 |
| 可观测 | Day17 |
| 安全 | Day18 |
| 成本 | Day19 |
| 测试 | Day15 |
| 答辩 | Day21 |

## 12. 非目标（明确不做）

- 不做通用低代码平台。
- 不做完整 DeerFlow 前端。
- 不做多租户计费。
- 不做生产级高可用（课程版）。
- 不追求“支持所有模型/工具”，只做可扩展接口。

## 13. 验收清单

- [ ] 每个模块有明确输入/输出/依赖
- [ ] 关键接口可替换（模型/工具/存储）
- [ ] 错误码统一，前端能处理
- [ ] 路径/权限/预算有硬约束
- [ ] 有单元/契约/集成/回归测试
- [ ] 能画出一张数据流图
- [ ] 能讲清三个取舍（为什么这样拆）

## 14. 关联文档

- 课纲：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/00-课纲与里程碑]]
- 验收：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/03-每日验收与故障库]]
- 状态图：[[220-AI工程与智能体学习/030-实战笔记/03-LangGraph开发实战/01-LangGraph-核心概念]]
- 评测：[[220-AI工程与智能体学习/030-实战笔记/04-评测与可观测/01-Agent评测与可观测]]
