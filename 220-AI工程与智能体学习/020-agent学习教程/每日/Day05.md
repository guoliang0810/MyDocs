---
title: Day05（4×45min）：Artifacts 产物系统 + 本地 Sandbox（文件读写边界）
tags: [课程, Day05]
status: active
updated: 2026-11-22
owner: 刘国亮
---

# Day05（4×45min）：Artifacts 产物系统 + 本地 Sandbox（文件读写边界）

## 今日目标
- 定义“产物（artifact）”的元数据与落盘规则
- 让 Agent 能把结果写入 artifacts 并通过 API 下载/查看
- 实现 LocalSandboxProvider：限制读写在 thread 目录内（防路径穿越）

---

## 第1节（45min）：什么是 Artifacts（为什么 DeerFlow 很强调它）

### 课件
1. 对话只是过程，产物才是交付（markdown、json、图片、代码）
2. 产物需要：可追溯（谁生成）、可复现（输入是什么）、可下载（API）
3. 元数据最小集合：id、thread_id、path、type、created_at

### 当堂练习
- 设计 3 种 artifact type：`report.md`、`data.json`、`plan.md`

---

## 第2节（45min）：实现 artifacts 存储（先简单：文件系统）

### 课件
1. 为什么用每线程目录：隔离、清理、权限边界
2. 为什么要“虚拟路径”：对外统一 `/mnt/user-data/...`（概念先有）

### 课堂跟做
规则建议：
- 每个 thread 有目录：`artifacts/{thread_id}/`
- 文件名：`YYYYMMDD-HHMMSS-title.md`（或 uuid）
- 写入前：校验扩展名/type（白名单）
新增 API（示例）：
- `GET /threads/{thread_id}/artifacts`：列元数据
- `GET /threads/{thread_id}/artifacts/{artifact_id}`：取内容或下载

---

## 第3节（45min）：LocalSandboxProvider（最小安全边界）

### 课件
1. Sandbox 抽象：`read_file/write_file/list_dir/execute_command`
2. 初学者先做 Local 版：核心是路径校验 + 限制能力集
3. 路径穿越攻击：`../../secret` 怎么拦

### 课堂跟做
实现本地沙箱（建议能力）
- `read_file(path)`
- `write_file(path, content)`
- `list_dir(path)`
硬规则：
- 只能访问 thread 的 `workspace/ uploads/ artifacts/` 子目录
- `..`、绝对路径、盘符跳转一律拒绝
当堂练习：
- 试一次写入合法路径成功
- 试一次 `../` 路径失败，并返回统一错误结构

---

## 第4节（45min）：把 artifacts 写入变成一个工具（write_artifact）

### 课件
1. 为什么 artifacts 写入也要走工具：可控、可审计、可复用
2. 让模型产出结构化：标题、摘要、正文、引用（先约束格式）

### 课堂跟做
新增工具：
- `write_artifact(title, content, extension="md") -> artifact_meta`
内部调用 LocalSandboxProvider 写文件，并返回元数据给模型。

---

## 第3节补充：最小实现（可直接改造）

### 1) 路径校验：先 resolve，再判断前缀
```python
from pathlib import Path
class LocalSandbox:
    def __init__(self, thread_root: Path):
        self.root = thread_root.resolve()
        self.allowed = [(self.root / d).resolve() for d in ("workspace", "uploads", "artifacts")]
        for d in self.allowed:
            d.mkdir(parents=True, exist_ok=True)
    def _resolve(self, virtual_path: str) -> Path:
        # 对外用 /workspace/a.txt；对内映射到 thread_root/workspace/a.txt
        rel = virtual_path.lstrip("/\\")
        candidate = (self.root / rel).resolve()
        if not any(candidate.is_relative_to(base) for base in self.allowed):
            raise PermissionError("PATH_OUTSIDE_SANDBOX")
        return candidate
    def write_file(self, virtual_path: str, content: str) -> Path:
        p = self._resolve(virtual_path)
        if p.suffix.lower() not in {".md", ".json", ".txt", ".csv"}:
            raise ValueError("EXTENSION_NOT_ALLOWED")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p
```
**为什么先 `resolve()`**：`..`、绝对路径、软链接都可能在字符串层面看起来合法；解析成真实路径后再判断前缀，才能拦住。

### 2) 产物元数据
```python
from datetime import datetime, timezone
import re, uuid
def make_artifact_meta(thread_id: str, title: str, path: Path, ext: str) -> dict:
    slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fa5-]+", "-", title).strip("-")[:40] or "artifact"
    return {
        "artifact_id": f"art_{uuid.uuid4().hex[:12]}",
        "thread_id": thread_id,
        "title": title,
        "path": str(path),
        "type": ext.lstrip("."),
        "size": path.stat().st_size,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "slug": slug,
    }
```

### 3) API 契约
```text
GET /threads/{thread_id}/artifacts
→ 200 {"data":[{"artifact_id","title","type","size","created_at"}],"error":null}
GET /threads/{thread_id}/artifacts/{artifact_id}
→ 200 文件流（Content-Disposition: attachment）
→ 404 {"data":null,"error":{"code":"ARTIFACT_NOT_FOUND"}}
POST /threads/{thread_id}/artifacts
body: {"title":"...","content":"...","extension":"md"}
→ 201 {"data":{...meta...},"error":null}
→ 400 {"data":null,"error":{"code":"EXTENSION_NOT_ALLOWED"}}
→ 403 {"data":null,"error":{"code":"PATH_OUTSIDE_SANDBOX"}}
```

### 4) 必测用例
| 用例 | 输入 | 预期 |
|---|---|---|
| 合法写入 | `/workspace/report.md` | 201，文件存在 |
| 路径穿越 | `../../secret.txt` | 403 `PATH_OUTSIDE_SANDBOX` |
| 绝对路径 | `C:\Windows\win.ini` | 403 |
| 软链接 | 指向外部目录的链接 | 403（resolve 后不在前缀内） |
| 非法扩展名 | `evil.exe` | 400 `EXTENSION_NOT_ALLOWED` |
| 超大文件 | 10MB 文本 | 413/400（按你的限制） |
| 跨线程读取 | A 的 thread_id 读 B 的产物 | 404/403 |
> 判分点：路径穿越用例必须**现场演示**；只写“我做了校验”不算。

---

## 当天作业

### 必做
- artifacts 按 thread 落盘，并能通过 API 列出与读取
- LocalSandboxProvider 完成路径边界防护（至少防 `..`）
- `write_artifact` 工具可用（演示：让 agent 生成一份 `report.md`）

### 选做
- artifacts 元数据写入一个 `index.json`（每 thread 一份）
- 增加 `delete_artifact`（谨慎：需要权限/确认）

### 提交物
- `artifacts/{thread_id}/...` 至少 1 个 markdown 产物
- `scripts/smoke.md`：演示一次“生成产物→API 下载→本地打开”

### 自测
- 你能解释：为什么 sandbox 的第一要务是“边界”吗？
- 你能解释：为什么产物比对话更接近“工程交付”吗？

---

## 本日速查
| 项 | 内容 |
|---|---|
| 产出 | 定义“产物（artifact）”的元数据与落盘规则 |
| 验收 | artifacts 按 thread 落盘，并能通过 API 列出与读取 |
| 故障 | 路径穿越 → resolve + 前缀校验 |
| 前置 | 完成上一天作业，环境可启动 |
| 加练 | 改一个参数/加一个边界，写进 README |
| 提交 | 代码 + README + smoke/测试 |

## 关联
- 上一天：[[220-AI工程与智能体学习/020-agent学习教程/每日/Day04]]
- 下一天：[[220-AI工程与智能体学习/020-agent学习教程/每日/Day06]]
- 教师提示：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/01-教师总教案]]
- 验收与故障：[[220-AI工程与智能体学习/020-agent学习教程/课程资料/03-每日验收与故障库]]
