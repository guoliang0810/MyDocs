"""端到端自检：不依赖 FastAPI/网络。

用法：
    python scripts/smoke.py
"""

from __future__ import annotations

import shutil
import sys
import uuid
from pathlib import Path

# 允许从仓库根目录直接运行
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import Runtime, Sandbox, Store, ToolRegistry  # noqa: E402


def main() -> int:
    base = Path(__file__).resolve().parents[1]
    tmp = base / ".tmp" / f"smoke-{uuid.uuid4().hex[:8]}"
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        store = Store()
        sandbox = Sandbox(tmp / "threads")
        tools = ToolRegistry(sandbox, store)
        runtime = Runtime(store, sandbox, tools)

        thread = store.create_thread("smoke")
        result = runtime.run(thread.thread_id, "写一份热设计报告")

        assert result["ok"], result
        artifact = result["artifact"]
        assert Path(artifact["path"]).exists(), artifact
        assert len(store.messages[thread.thread_id]) == 2
        print("SMOKE OK")
        print("thread:", thread.thread_id)
        print("artifact:", artifact["artifact_id"], artifact["title"])
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
