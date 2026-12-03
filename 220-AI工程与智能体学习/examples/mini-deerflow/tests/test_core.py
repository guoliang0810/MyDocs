from __future__ import annotations

import shutil
import sys
import unittest
import uuid
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from app.core import Runtime, Sandbox, Store, ToolRegistry


class MiniDeerFlowTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = BASE / ".tmp" / f"test-{uuid.uuid4().hex[:8]}"
        self.tmp.mkdir(parents=True, exist_ok=True)
        self.root = self.tmp / "threads"
        self.store = Store()
        self.sandbox = Sandbox(self.root)
        self.tools = ToolRegistry(self.sandbox, self.store)
        self.runtime = Runtime(self.store, self.sandbox, self.tools)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_run_creates_artifact(self) -> None:
        t = self.store.create_thread("demo")
        result = self.runtime.run(t.thread_id, "写一份热设计报告")
        self.assertTrue(result["ok"])
        art = result["artifact"]
        self.assertTrue(Path(art["path"]).exists())
        self.assertEqual(len(self.store.messages[t.thread_id]), 2)

    def test_path_escape(self) -> None:
        with self.assertRaises(PermissionError):
            self.sandbox.safe_path("../../etc/passwd")

    def test_extension_not_allowed(self) -> None:
        with self.assertRaises(ValueError):
            self.sandbox.write_text("artifacts/x.exe", "x")

    def test_unknown_tool(self) -> None:
        t = self.store.create_thread("demo")
        r = self.tools.call("nope", t.thread_id, {})
        self.assertFalse(r["ok"])
        self.assertEqual(r["error_code"], "TOOL_NOT_FOUND")

    def test_tenant_message_isolated(self) -> None:
        a = self.store.create_thread("A")
        b = self.store.create_thread("B")
        self.store.add_message(a.thread_id, "user", "hello")
        self.assertEqual(len(self.store.messages[b.thread_id]), 0)


if __name__ == "__main__":
    unittest.main()
