#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
220-AI工程与智能体学习 知识库审计脚本。

用途：
  1. 统计文件规模、结构化信息量、信息密度；
  2. 检查 frontmatter、H1、代码围栏、wiki 链接、Markdown 本地链接；
  3. 输出 JSON + Markdown 报告，供每轮迭代对比。

用法：
  python _meta/tools/kb_audit.py --root . --label baseline
  python _meta/tools/kb_audit.py --root . --label r1
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".obsidian", ".git", ".trash", "_baseline-2026-11-22", "_meta",
    "node_modules", "__pycache__", ".venv", "venv",
}

WIKI_RE = re.compile(r"\[\[([^\]]+)\]\]")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$", re.M)
TABLE_ROW_RE = re.compile(r"^\|.+\|\s*$", re.M)
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(.{12,})$", re.M)
CODE_FENCE_RE = re.compile(r"```")
NORM_RE = re.compile(r"(必须|禁止|不得|应当|判定|门槛|阈值|失败|风险|如果|当.{0,12}时|注意|前提|约束|回滚|降级)")
UNIT_RE = re.compile(r"(\d+(?:\.\d+)?\s*(?:%|ms|s|秒|分钟|小时|天|周|月|年|KB|MB|GB|token|次|个|条|倍|℃|°C|mm|kg|W|V|A))")
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)


def rel_posix(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def read_text(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "gb18030"):
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def strip_code(text: str) -> str:
    """把围栏代码块替换为空行，避免把代码注释当成标题/表格/列表。"""
    out = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else line)
    return "\n".join(out)


def count_units(text: str) -> dict[str, int]:
    clean = strip_code(text)
    headings = len(HEADING_RE.findall(clean))
    table_rows = 0
    for line in clean.splitlines():
        s = line.strip()
        if not s.startswith("|") or not s.endswith("|"):
            continue
        if re.match(r"^\|[\s:\-\|]+\|$", s):
            continue
        table_rows += 1
    list_items = len(LIST_ITEM_RE.findall(clean))
    code_blocks = len(CODE_FENCE_RE.findall(text)) // 2
    norms = len(NORM_RE.findall(clean))
    units = len(UNIT_RE.findall(clean))
    structured = headings + table_rows + list_items + code_blocks
    info_points = table_rows + list_items + code_blocks + norms + units
    return {
        "headings": headings,
        "table_rows": table_rows,
        "list_items": list_items,
        "code_blocks": code_blocks,
        "norm_markers": norms,
        "unit_mentions": units,
        "structured_units": structured,
        "info_points": info_points,
    }


def normalize(text: str) -> str:
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[#*`>\-|\[\]()]", "", text)
    return text.lower()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--label", default="run")
    ap.add_argument("--out", default="_meta/audit")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    out_dir = root / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    all_md = sorted(
        p for p in root.rglob("*.md")
        if not any(part in SKIP_DIRS for part in p.parts)
    )
    # 指标只统计知识正文，不统计 _meta；但链接解析需要 _meta 与跨库文件
    metric_md = [p for p in all_md if "_meta" not in p.parts]
    link_files = [
        p for p in root.rglob("*")
        if p.is_file() and p.suffix in (".md", ".py")
        and not any(part in SKIP_DIRS for part in p.parts)
    ]

    # 全库文件名索引，用于解析 wiki link
    by_name: dict[str, list[Path]] = defaultdict(list)
    by_rel: dict[str, Path] = {}
    for p in link_files:
        by_name[p.stem].append(p)
        by_rel[rel_posix(p, root)] = p
    vault = root.parent

    def target_exists(target: str) -> bool:
        raw = target.strip()
        if not raw:
            return True
        # 带扩展名：按路径精确找
        if Path(raw).suffix in (".md", ".py", ".json", ".txt"):
            return (root / raw).exists() or (vault / raw).exists()
        # 不带扩展名：先按路径找 .md，再按文件名找
        for base in (root, vault):
            if (base / f"{raw}.md").exists() or (base / raw).exists():
                return True
        return Path(raw).name in by_name

    files: list[dict[str, Any]] = []
    issues: list[dict[str, str]] = []
    norm_map: dict[str, list[str]] = defaultdict(list)

    total_chars = 0
    total_struct = 0
    total_info = 0

    for p in metric_md:
        rel = rel_posix(p, root)
        text = read_text(p)
        chars = len(text)
        non_ws = len(re.sub(r"\s", "", text))
        lines = text.count("\n") + 1
        u = count_units(text)
        total_chars += chars
        total_struct += u["structured_units"]
        total_info += u["info_points"]

        h1 = len(re.findall(r"^#\s+", strip_code(text), re.M))
        fm = FRONTMATTER_RE.match(text)
        fences = len(CODE_FENCE_RE.findall(text))
        norm_map[normalize(text)].append(rel)

        if not fm:
            issues.append({"type": "missing_frontmatter", "file": rel, "detail": "缺少 YAML frontmatter"})
        if h1 != 1:
            issues.append({"type": "h1_count", "file": rel, "detail": f"H1 数量={h1}"})
        if fences % 2 != 0:
            issues.append({"type": "code_fence", "file": rel, "detail": "代码围栏数量为奇数"})

        wiki = WIKI_RE.findall(text)
        for raw in wiki:
            target = raw.split("|")[0].split("#")[0].strip()
            if not target:
                continue
            if target.startswith("300-AI工程与智能体"):
                issues.append({
                    "type": "wiki_stale_prefix",
                    "file": rel,
                    "detail": raw,
                })
                continue
            if target_exists(target):
                continue
            if "/" in target and Path(target).name in by_name:
                issues.append({"type": "wiki_path_mismatch", "file": rel, "detail": raw})
            else:
                issues.append({"type": "wiki_broken", "file": rel, "detail": raw})

        for raw in MD_LINK_RE.findall(text):
            link = raw.strip()
            if not link or link.startswith(("http://", "https://", "mailto:", "#")):
                continue
            link = link.split("#")[0]
            if link.endswith(".md"):
                link = link[:-3]
            if (p.parent / link).exists() or (root / link).exists():
                continue
            issues.append({"type": "md_link_broken", "file": rel, "detail": raw})

        files.append({
            "path": rel,
            "chars": chars,
            "non_ws_chars": non_ws,
            "lines": lines,
            "h1": h1,
            "has_frontmatter": bool(fm),
            **u,
            "wiki_links": len(wiki),
            "md_links": len(MD_LINK_RE.findall(text)),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
        })

    # 重复内容
    duplicates = []
    for h, paths in norm_map.items():
        if len(paths) > 1 and len(h) > 200:
            duplicates.append(paths)

    # 目录统计
    dir_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"files": 0, "chars": 0, "info_points": 0})
    for f in files:
        top = f["path"].split("/")[0] if "/" in f["path"] else "(root)"
        dir_stats[top]["files"] += 1
        dir_stats[top]["chars"] += f["chars"]
        dir_stats[top]["info_points"] += f["info_points"]

    # 高价值信息点：表格行 + 代码块 + 规则标记 + 带单位数字
    high_value = sum(
        f["table_rows"] + f["code_blocks"] + f["norm_markers"] + f["unit_mentions"]
        for f in files
    )

    summary = {
        "label": args.label,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "root": str(root),
        "files": len(files),
        "chars": total_chars,
        "non_ws_chars": sum(f["non_ws_chars"] for f in files),
        "structured_units": total_struct,
        "info_points": total_info,
        "high_value_points": high_value,
        "structure_density_per_1k": round(total_struct / max(total_chars / 1000, 1e-9), 2),
        "info_density_per_1k": round(total_info / max(total_chars / 1000, 1e-9), 2),
        "high_value_density_per_1k": round(high_value / max(total_chars / 1000, 1e-9), 2),
        "avg_chars_per_file": round(total_chars / max(len(files), 1), 1),
        "issues": len(issues),
        "issue_counts": dict(Counter(i["type"] for i in issues)),
        "duplicate_groups": len(duplicates),
        "dir_stats": dict(dir_stats),
        "top_files_by_info": [
            {"path": f["path"], "info_points": f["info_points"], "chars": f["chars"]}
            for f in sorted(files, key=lambda x: -x["info_points"])[:10]
        ],
    }

    (out_dir / f"{args.label}.json").write_text(
        json.dumps({"summary": summary, "files": files, "issues": issues, "duplicates": duplicates},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    lines = [
        f"# 知识库审计报告（{args.label}）",
        "",
        f"- 生成时间：{summary['generated_at']}",
        f"- 文件数：{summary['files']}",
        f"- 总字符：{summary['chars']:,}",
        f"- 结构化单元：{summary['structured_units']:,}",
        f"- 信息点：{summary['info_points']:,}",
        f"- 高价值信息点：{summary['high_value_points']:,}",
        f"- 结构密度：{summary['structure_density_per_1k']} / 千字",
        f"- 信息密度：{summary['info_density_per_1k']} / 千字",
        f"- 高价值密度：{summary['high_value_density_per_1k']} / 千字",
        f"- 问题数：{summary['issues']}",
        f"- 重复组：{summary['duplicate_groups']}",
        "",
        "## 问题分布",
        "",
        "| 类型 | 数量 |",
        "|---|---:|",
    ]
    for k, v in sorted(summary["issue_counts"].items(), key=lambda x: -x[1]):
        lines.append(f"| {k} | {v} |")

    lines += ["", "## 目录统计", "", "| 目录 | 文件 | 字符 | 信息点 |", "|---|---:|---:|---:|"]
    for k, v in sorted(dir_stats.items()):
        lines.append(f"| {k} | {v['files']} | {v['chars']:,} | {v['info_points']:,} |")

    lines += ["", "## 信息点 Top 10", "", "| 文档 | 信息点 | 字符 |", "|---|---:|---:|"]
    for f in summary["top_files_by_info"]:
        lines.append(f"| `{f['path']}` | {f['info_points']} | {f['chars']:,} |")

    lines += ["", "## 问题明细（前 100 条）", ""]
    for i in issues[:100]:
        lines.append(f"- `{i['type']}` — `{i['file']}` — {i['detail']}")

    (out_dir / f"{args.label}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
