#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""link_doctor.py — 断链只读诊断：按成因分类 + 给出修复候选（不修改任何文件）。

用法:
  python _meta/scripts/link_doctor.py [--root .] [--out report.md] [--min-score 0.80]
输出: markdown 报告（默认打印到 stdout）
退出码: 0 始终（诊断工具）
"""
import argparse
import difflib
import os
import re
import sys
from collections import Counter, defaultdict

EXCLUDE_DIRS = {".git", ".obsidian", ".build", ".agents", ".claudian",
                "node_modules", "__pycache__", ".playwright-mcp", "video-deps"}
WIKI_RE = re.compile(r"!?\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
MD_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
PLACEHOLDERS = {"...", "…", "???", "xxx"}

# 已知的历史前缀迁移（旧 → 新），按最长匹配优先
PREFIX_MAP = [
    ("200-FDE交付与客户/", "200-FDE交付与客户学习/"),
    ("300-AI工程与智能体/020-DeerFlow课程包/", "220-AI工程与智能体学习/020-agent学习教程/"),
    ("300-AI工程与智能体/", "220-AI工程与智能体学习/"),
    ("100-物理AI产品与领域/02-", "100-物理AI产品与领域/020-"),
    ("230-工业设计仿真制造学习/02-", "230-工业设计仿真制造学习/020-"),
]


def norm(s):
    return re.sub(r"[\s\-_./\\（）()、·]", "", s).lower()


def strip_code(text):
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", text)


def prefer_live(paths):
    """优先返回非归档副本（避免把引用修到 _baseline/090-归档 里）。"""
    live = [p for p in paths if "_baseline" not in p and "090-归档" not in p and "_archive" not in p]
    return live or paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default=None)
    ap.add_argument("--include-archive", action="store_true",
                    help="同时统计归档件（_baseline / 090-归档 / _archive）内部断链")
    ap.add_argument("--min-score", type=float, default=0.80)
    a = ap.parse_args()
    root = os.path.abspath(a.root)

    md = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in EXCLUDE_DIRS]
        for fn in fns:
            if fn.lower().endswith(".md"):
                p = os.path.join(dp, fn)
                rel = os.path.relpath(p, root).replace("\\", "/")
                if not a.include_archive and any(k in rel for k in ("_baseline", "090-归档", "_archive")):
                    continue
                md.append(p)
    rels = {os.path.relpath(p, root).replace("\\", "/") for p in md}
    by_base = defaultdict(list)
    by_norm = defaultdict(list)
    for r in rels:
        b = os.path.basename(r)[:-3]
        by_base[b].append(r)
        by_norm[norm(b)].append(r)

    def resolve(t):
        t = t.strip().rstrip("\\")
        t = t.replace("\\", "/").lstrip("./")
        base = t[:-3] if t.lower().endswith(".md") else t
        if "/" in base:
            if base + ".md" in rels:
                return [base + ".md"]
            return prefer_live([r for r in rels if r == base + ".md" or r.endswith("/" + base + ".md")])
        return prefer_live(by_base.get(base, []))

    broken = []
    for p in md:
        rel = os.path.relpath(p, root).replace("\\", "/")
        try:
            text = open(p, encoding="utf-8-sig").read()
        except UnicodeDecodeError:
            continue
        text = strip_code(text)
        targets = [m.group(1).strip().rstrip("\\") for m in WIKI_RE.finditer(text)]
        targets += [m.group(1).strip().rstrip("\\") for m in MD_RE.finditer(text)]
        for t in targets:
            if re.match(r"^(https?:|mailto:|tel:|#)", t):
                continue
            if not resolve(t):
                broken.append((rel, t))

    # 按 target 聚合
    agg = defaultdict(list)
    for src, t in broken:
        agg[t].append(src)

    rows = []
    for t, srcs in agg.items():
        cands, cause = [], ""
        if t in PLACEHOLDERS or "相对库根路径" in t:
            cause = "占位符"
        else:
            for old, new in PREFIX_MAP:
                if t.startswith(old):
                    np = new + t[len(old):]
                    if resolve(np):
                        cands.append((np, 1.0))
            if not cands:
                base = os.path.basename(t.replace("\\", "/"))
                base = base[:-3] if base.lower().endswith(".md") else base
                live_exact = prefer_live(by_base.get(base, []))
                live_norm = prefer_live(by_norm.get(norm(base), []))
                if live_exact:
                    cands.append((live_exact[0], 0.99))
                elif live_norm:
                    cands.append((live_norm[0], 0.95))
                else:
                    for h in difflib.get_close_matches(base, list(by_base.keys()), n=2, cutoff=a.min_score):
                        sc = difflib.SequenceMatcher(None, norm(base), norm(h)).ratio()
                        cands.append((prefer_live(by_base[h])[0], round(sc, 2)))
            cause = "可修复" if cands else "目标缺失"
        rows.append({"target": t, "count": len(srcs), "sources": srcs,
                     "cause": cause, "cands": cands})

    rows.sort(key=lambda r: (-r["count"], r["cause"], r["target"]))
    cause_counter = Counter(r["cause"] for r in rows)
    link_total = sum(r["count"] for r in rows)

    out = []
    w = out.append
    w("# 断链诊断报告（只读）\n")
    w(f"- 扫描：{len(rels)} 篇 md（默认排除归档件：_baseline / 090-归档 / _archive）")
    w(f"- 断链：**{link_total}** 处，涉及 **{len(rows)}** 个目标\n")
    w("## 一、按成因\n")
    w("| 成因 | 目标数 | 断链数 | 处理策略 |")
    w("|---|---:|---:|---|")
    strat = {"占位符": "删除或替换为真实链接", "可修复": "按候选批量替换",
             "目标缺失": "新建文档或删除引用（需人工判断）",
             "可改名/改路径修复": "按候选批量替换"}
    for c, n in cause_counter.most_common():
        cnt = sum(r["count"] for r in rows if r["cause"] == c)
        w(f"| {c} | {n} | {cnt} | {strat.get(c,'—')} |")
    w("\n## 二、明细（按出现次数降序）\n")
    w("| # | 断链目标 | 次数 | 成因 | 建议修复 | 置信 |")
    w("|---:|---|---:|---|---|---:|")
    for i, r in enumerate(rows, 1):
        cand = r["cands"][0] if r["cands"] else "—"
        sc = r["cands"][0][1] if r["cands"] else "—"
        tgt = r["target"].replace("|", "\\|")[:60]
        w(f"| {i} | `{tgt}` | {r['count']} | {r['cause']} | `{cand}` | {sc} |")
    w("\n## 三、出现位置样例（前 12 个目标）\n")
    for r in rows[:12]:
        w(f"### `{r['target']}`（{r['count']} 处）")
        for s in r["sources"][:4]:
            w(f"- {s}")
        w("")

    text = "\n".join(out)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, "w", encoding="utf-8").write(text)
        print(f"written: {a.out}")
        print(f"broken links: {link_total}, targets: {len(rows)}, causes: {dict(cause_counter)}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
