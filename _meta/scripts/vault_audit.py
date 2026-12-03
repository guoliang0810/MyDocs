#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vault audit: link graph, frontmatter, stats, naming.

Usage: python vault_audit.py [--json out.json] [--root .]
Exit code 0 always (report tool).
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

EXCLUDE_DIRS = {".git", ".obsidian", ".build", ".agents", ".claudian",
                "node_modules", "__pycache__", ".playwright-mcp", "video-deps"}
EXCLUDE_SUFFIX = {".z3bak", ".Z3DRW", ".Z3PRT", ".Z3ASM", ".dwg", ".step",
                  ".pyc", ".bak", ".dwl", ".dwl2", ".msi"}
ARCHIVE_HINTS = ("_archive", "090-归档", "_baseline", "_交付物", "_工程")

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
WIKI_RE = re.compile(r"!?\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
MDLINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*)$", re.M)
TABLE_RE = re.compile(r"^\|(.+)\|\s*$", re.M)
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\S", re.M)
NUM_RE = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?%?")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
CHECK_RE = re.compile(r"^\s*[-*+]\s+\[[ xX]\]", re.M)


def is_excluded(path, root):
    rel = os.path.relpath(path, root)
    parts = rel.split(os.sep)
    for p in parts[:-1]:
        if p in EXCLUDE_DIRS:
            return True
    return False


def is_archive(rel):
    return any(h in rel for h in ARCHIVE_HINTS)


def read(p):
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            with open(p, "r", encoding=enc) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    with open(p, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def parse_fm(text):
    m = FM_RE.match(text)
    if not m:
        return None, text
    fm = {}
    for line in m.group(1).splitlines():
        mm = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if mm:
            fm[mm.group(1)] = mm.group(2).strip().strip('"').strip("'")
    return fm, text[m.end():]


def strip_code(text):
    """Remove fenced code blocks and inline code so placeholder links don't count."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    text = re.sub(r"`[^`\n]*`", "", text)
    return text


def count_units(body):
    """Structured information units: headings + table data rows + list items + numbers."""
    heads = len(HEAD_RE.findall(body))
    rows = 0
    for line in TABLE_RE.findall(body):
        cells = line.split("|")
        if all(re.fullmatch(r"\s*:?-{2,}:?\s*", c or "") for c in cells if c is not None):
            continue
        rows += 1
    rows = max(0, rows - body.count("|---") * 1)
    lists = len(LIST_RE.findall(body))
    nums = len(NUM_RE.findall(body))
    checks = len(CHECK_RE.findall(body))
    return {"headings": heads, "table_rows": rows, "list_items": lists,
            "numbers": nums, "checkboxes": checks,
            "units": heads + rows + lists + nums}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    root = os.path.abspath(a.root)

    md = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            if not fn.lower().endswith(".md"):
                continue
            if is_excluded(p, root):
                continue
            md.append(p)

    rels = {os.path.relpath(p, root).replace("\\", "/") for p in md}
    by_base = defaultdict(list)
    for r in rels:
        by_base[os.path.basename(r)[:-3]].append(r)

    docs = {}
    links = []
    for p in md:
        rel = os.path.relpath(p, root).replace("\\", "/")
        text = read(p)
        fm, body = parse_fm(text)
        chars = len(re.sub(r"\s", "", body))
        cjk = len(CJK_RE.findall(body))
        units = count_units(body)
        docs[rel] = {
            "path": rel,
            "basename": os.path.basename(rel)[:-3],
            "archive": is_archive(rel),
            "fm": fm or {},
            "has_fm": fm is not None,
            "h1": (HEAD_RE.findall(body) or [("", "")])[0][1],
            "h1_count": sum(1 for lv, _ in HEAD_RE.findall(body) if len(lv) == 1),
            "chars": chars, "cjk": cjk, "units": units["units"],
            "density": round(units["units"] * 1000 / chars, 1) if chars else 0,
            "unit_breakdown": units,
        }
        linkbody = strip_code(body)
        for m in WIKI_RE.finditer(linkbody):
            links.append({"src": rel, "target": m.group(1).strip(),
                          "kind": "wiki", "raw": m.group(0)})
        for m in MDLINK_RE.finditer(linkbody):
            t = m.group(1).strip()
            if re.match(r"^(https?:|mailto:|tel:|#)", t):
                continue
            links.append({"src": rel, "target": t, "kind": "md", "raw": m.group(0)})

    def resolve(t):
        t = t.strip().rstrip("\\")          # 去掉表格转义产生的尾随反斜杠，再转路径分隔符
        t = t.replace("\\", "/")
        if t.startswith("./"):
            t = t[2:]
        cands = []
        if "/" in t:
            base = t[:-3] if t.lower().endswith(".md") else t
            for c in (base + ".md", base):
                if c in rels:
                    cands.append(c)
            # suffix match (Obsidian also resolves by path suffix)
            if not cands:
                for r in rels:
                    if r == base + ".md" or r.endswith("/" + base + ".md"):
                        cands.append(r)
        else:
            base = t[:-3] if t.lower().endswith(".md") else t
            for r in rels:
                if os.path.basename(r)[:-3] == base:
                    cands.append(r)
        return cands

    broken, ambiguous, ok = [], [], []
    for l in links:
        c = resolve(l["target"])
        if not c:
            broken.append(l)
        elif len(c) > 1 and "/" not in l["target"].replace("\\", "/"):
            ambiguous.append({**l, "candidates": c})
        else:
            ok.append({**l, "resolved": c[0]})

    def is_arch(rel):
        return is_archive(rel)

    broken_active = [b for b in broken if not is_arch(b["src"])]
    broken_archive = [b for b in broken if is_arch(b["src"])]

    active = {r: d for r, d in docs.items() if not d["archive"]}
    arch = {r: d for r, d in docs.items() if d["archive"]}

    def agg(sub):
        chars = sum(d["chars"] for d in sub.values())
        units = sum(d["units"] for d in sub.values())
        return {"docs": len(sub), "chars": chars, "units": units,
                "density": round(units * 1000 / chars, 1) if chars else 0}

    fm_missing = [r for r, d in active.items() if not d["has_fm"]]
    fm_missing_keys = []
    for r, d in active.items():
        miss = [k for k in ("title", "tags", "status", "updated") if not d["fm"].get(k)]
        if miss:
            fm_missing_keys.append({"path": r, "missing": miss})
    status_count = Counter(d["fm"].get("status", "(none)") for d in active.values())

    out = {
        "root": root,
        "scanned": len(docs),
        "summary": {"active": agg(active), "archive": agg(arch),
                    "all": agg(docs)},
        "links": {"total": len(links), "ok": len(ok), "broken": len(broken),
                  "broken_active": len(broken_active), "broken_archive": len(broken_archive),
                  "ambiguous": len(ambiguous)},
        "broken": broken,
        "broken_active": broken_active,
        "ambiguous": ambiguous,
        "fm_missing": fm_missing,
        "fm_missing_keys": fm_missing_keys,
        "status": dict(status_count),
        "docs": docs,
    }
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)

    s = out["summary"]
    print(f"scanned md: {len(docs)}  active: {s['active']['docs']}  archive: {s['archive']['docs']}")
    print(f"active chars: {s['active']['chars']:,}  units: {s['active']['units']:,}  density: {s['active']['density']}/kchar")
    print(f"links: {len(links)}  ok: {len(ok)}  broken: {len(broken)}（活跃 {len(broken_active)} / 归档 {len(broken_archive)}）  ambiguous: {len(ambiguous)}")
    print(f"frontmatter missing: {len(fm_missing)}  frontmatter missing keys: {len(fm_missing_keys)}")
    print("status:", dict(status_count))
    if broken_active:
        print("\n-- broken (active, first 30) --")
        for b in broken_active[:30]:
            print(f"  {b['src']}  ->  {b['target']}")
    if ambiguous:
        print("\n-- ambiguous (all) --")
        for b in ambiguous:
            print(f"  {b['src']}  ->  {b['target']}   {b['candidates']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
