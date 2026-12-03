"""FastAPI 适配层：可选依赖。核心逻辑在 core.py，可单独测试。"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .core import Runtime, Sandbox, Store, ToolRegistry

BASE = Path(os.getenv("MINI_DEERFLOW_DATA", "./data")).resolve()
STORE = Store()
TOOLS = ToolRegistry(Sandbox(BASE / "threads"), STORE)
RUNTIME = Runtime(STORE, TOOLS.sandbox, TOOLS)

app = FastAPI(title="Mini-DeerFlow")


class ThreadCreate(BaseModel):
    title: str = "untitled"
    tenant: str = "demo"


class MessageCreate(BaseModel):
    content: str


def ok(data):
    return {"data": data, "error": None}


def fail(code: str, message: str = ""):
    return {"data": None, "error": {"code": code, "message": message}}


@app.get("/health")
def health():
    return ok({"ok": True})


@app.post("/threads", status_code=201)
def create_thread(body: ThreadCreate):
    t = STORE.create_thread(body.title, body.tenant)
    return ok({"thread_id": t.thread_id, "title": t.title, "tenant": t.tenant})


@app.get("/threads")
def list_threads():
    return ok([{"thread_id": t.thread_id, "title": t.title} for t in STORE.threads.values()])


@app.post("/threads/{thread_id}/messages")
def post_message(thread_id: str, body: MessageCreate):
    try:
        STORE.get_thread(thread_id)
    except KeyError:
        raise HTTPException(404, detail={"code": "THREAD_NOT_FOUND"})
    result = RUNTIME.run(thread_id, body.content)
    if not result.get("ok"):
        return fail(result.get("error_code", "RUNTIME_ERROR"))
    return ok(result)


@app.get("/threads/{thread_id}/artifacts")
def list_artifacts(thread_id: str):
    try:
        STORE.get_thread(thread_id)
    except KeyError:
        raise HTTPException(404, detail={"code": "THREAD_NOT_FOUND"})
    return ok([{"artifact_id": a.artifact_id, "title": a.title, "path": a.path}
               for a in STORE.artifacts[thread_id]])


@app.get("/threads/{thread_id}/artifacts/{artifact_id}")
def download_artifact(thread_id: str, artifact_id: str):
    for a in STORE.artifacts.get(thread_id, []):
        if a.artifact_id == artifact_id:
            return FileResponse(a.path, filename=f"{a.title}.md")
    raise HTTPException(404, detail={"code": "ARTIFACT_NOT_FOUND"})
