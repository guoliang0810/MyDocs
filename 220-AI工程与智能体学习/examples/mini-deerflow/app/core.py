"""Mini-DeerFlow core: 不依赖第三方库，可直接用 unittest 跑。

设计目标：
- 线程隔离：每个 thread 一个 workspace。
- 工具边界：工具只能通过 Sandbox 访问文件。
- 运行时：plan → execute → check，带最大步数。
- 可测试：不依赖真实 LLM / 网络。
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Thread:
    thread_id: str
    tenant: str
    title: str
    created_at: str = field(default_factory=now_iso)


@dataclass
class Artifact:
    artifact_id: str
    thread_id: str
    title: str
    path: str
    created_at: str = field(default_factory=now_iso)


class Store:
    """内存存储；生产替换为 DB/对象存储。"""

    def __init__(self) -> None:
        self.threads: dict[str, Thread] = {}
        self.messages: dict[str, list[dict[str, Any]]] = {}
        self.artifacts: dict[str, list[Artifact]] = {}

    def create_thread(self, title: str, tenant: str = "demo") -> Thread:
        t = Thread(thread_id=f"thr_{uuid.uuid4().hex[:12]}", tenant=tenant, title=title)
        self.threads[t.thread_id] = t
        self.messages[t.thread_id] = []
        self.artifacts[t.thread_id] = []
        return t

    def get_thread(self, thread_id: str) -> Thread:
        if thread_id not in self.threads:
            raise KeyError("THREAD_NOT_FOUND")
        return self.threads[thread_id]

    def add_message(self, thread_id: str, role: str, content: str) -> dict[str, Any]:
        self.get_thread(thread_id)
        msg = {"message_id": f"msg_{uuid.uuid4().hex[:10]}",
               "role": role, "content": content, "created_at": now_iso()}
        self.messages[thread_id].append(msg)
        return msg

    def add_artifact(self, thread_id: str, title: str, path: str) -> Artifact:
        self.get_thread(thread_id)
        a = Artifact(artifact_id=f"art_{uuid.uuid4().hex[:12]}",
                     thread_id=thread_id, title=title, path=path)
        self.artifacts[thread_id].append(a)
        return a


class Sandbox:
    """线程级路径沙箱：先 resolve，再判断前缀。"""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        for d in ("workspace", "uploads", "artifacts"):
            (self.root / d).mkdir(parents=True, exist_ok=True)

    def safe_path(self, virtual_path: str) -> Path:
        rel = virtual_path.lstrip("/\\")
        p = (self.root / rel).resolve()
        if p != self.root and self.root not in p.parents:
            raise PermissionError("PATH_OUTSIDE_SANDBOX")
        return p

    def write_text(self, virtual_path: str, content: str) -> Path:
        p = self.safe_path(virtual_path)
        if p.suffix.lower() not in {".md", ".txt", ".json", ".csv"}:
            raise ValueError("EXTENSION_NOT_ALLOWED")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p

    def read_text(self, virtual_path: str) -> str:
        return self.safe_path(virtual_path).read_text(encoding="utf-8")

    def list_dir(self, virtual_path: str) -> list[str]:
        p = self.safe_path(virtual_path)
        return sorted(x.name for x in p.iterdir()) if p.exists() else []


class ToolRegistry:
    """工具注册表：schema 由调用方保证，这里做最小校验与错误码。"""

    def __init__(self, sandbox: Sandbox, store: Store) -> None:
        self.sandbox = sandbox
        self.store = store
        self.tools: dict[str, Callable[..., dict[str, Any]]] = {
            "search": self.search,
            "write_artifact": self.write_artifact,
        }

    def search(self, thread_id: str, query: str) -> dict[str, Any]:
        # 课程版：返回可控的 mock 结果；生产替换为真实检索
        return {"ok": True, "data": {"items": [f"mock result for: {query}"]}}

    def write_artifact(self, thread_id: str, title: str, content: str) -> dict[str, Any]:
        slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fa5-]+", "-", title).strip("-")[:40] or "artifact"
        rel = f"artifacts/{thread_id}/{slug}-{uuid.uuid4().hex[:6]}.md"
        path = self.sandbox.write_text(rel, content)
        art = self.store.add_artifact(thread_id, title, str(path))
        return {"ok": True, "data": {"artifact_id": art.artifact_id,
                                     "title": art.title, "path": art.path}}

    def call(self, name: str, thread_id: str, args: dict[str, Any]) -> dict[str, Any]:
        if name not in self.tools:
            return {"ok": False, "error_code": "TOOL_NOT_FOUND"}
        try:
            return self.tools[name](thread_id=thread_id, **args)
        except TypeError as e:
            return {"ok": False, "error_code": "BAD_ARGS", "detail": str(e)}
        except PermissionError as e:
            return {"ok": False, "error_code": str(e)}
        except Exception as e:  # noqa: BLE001 - 课程版统一兜底
            return {"ok": False, "error_code": "TOOL_ERROR", "detail": str(e)}


class Runtime:
    """最小 plan → execute → check；不依赖 LangGraph，便于测试。"""

    def __init__(self, store: Store, sandbox: Sandbox, tools: ToolRegistry,
                 max_steps: int = 6) -> None:
        self.store = store
        self.sandbox = sandbox
        self.tools = tools
        self.max_steps = max_steps

    def plan(self, text: str) -> list[dict[str, Any]]:
        return [
            {"id": "s1", "tool": "search", "args": {"query": text[:80]}},
            {"id": "s2", "tool": "write_artifact",
             "args": {"title": "report", "content": f"# Report\n\n{text}\n"}},
        ]

    def run(self, thread_id: str, text: str) -> dict[str, Any]:
        self.store.add_message(thread_id, "user", text)
        plan = self.plan(text)
        results: list[dict[str, Any]] = []
        for i, step in enumerate(plan):
            if i >= self.max_steps:
                return {"ok": False, "error_code": "MAX_STEPS", "results": results}
            r = self.tools.call(step["tool"], thread_id, step["args"])
            results.append({"step": step["id"], **r})
            if not r.get("ok"):
                return {"ok": False, "error_code": "STEP_FAILED", "results": results}

        art = results[-1].get("data", {})
        self.store.add_message(thread_id, "assistant", f"已生成产物：{art.get('title')}")
        return {"ok": True, "results": results, "artifact": art}
