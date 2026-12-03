# -*- coding: utf-8 -*-
import os, re, io, json, collections

ROOT = "."
BASE = os.path.join(ROOT, "200-FDE交付与客户学习")

md_files = []
for dp, dn, fn in os.walk(ROOT):
    if ".git" in dp or ".obsidian" in dp or ".trash" in dp or ".build" in dp or "node_modules" in dp:
        continue
    for f in fn:
        if f.endswith(".md"):
            md_files.append(os.path.join(dp, f))

by_base = collections.defaultdict(list)
for p in md_files:
    n=os.path.basename(p); by_base[n[:-3] if n.endswith(".md") else n].append(p)

targets = []
for dp, dn, fn in os.walk(BASE):
    for f in fn:
        if f.endswith(".md"):
            targets.append(os.path.join(dp, f))

def stats(path):
    t = io.open(path, encoding="utf-8").read()
    chars = len(re.sub(r"\s", "", t))
    tbl_rows = len([l for l in t.split("\n") if l.strip().startswith("|") and not re.match(r"^\|[\s\-\|:]+\|$", l.strip())])
    bullets = len([l for l in t.split("\n") if re.match(r"^\s*([-*]|\d+\.)\s+", l)])
    checks = t.count("- [ ]") + t.count("- [x]")
    return chars, tbl_rows, bullets, checks

print("=== 链接校验 ===")
bad = 0
for p in sorted(targets):
    t = io.open(p, encoding="utf-8").read()
    for m in re.finditer(r"\[\[([^\]]+)\]\]", t):
        raw = m.group(1)
        name = raw.split("|")[0].split("#")[0].strip()
        base = os.path.basename(name)
        base = base[:-3] if base.endswith(".md") else base
        ok = base in by_base
        if not ok:
            bad += 1
            print("  BROKEN %-46s -> %s" % (os.path.basename(p), raw))
print("broken links:", bad)

print("\n=== 文档统计（200 库，不含归档）===")
tot_c = tot_t = tot_b = tot_k = 0
rows = []
for p in sorted(targets):
    rel = os.path.relpath(p, BASE)
    if rel.startswith("090-"):
        continue
    c, tr, b, k = stats(p)
    tot_c += c; tot_t += tr; tot_b += b; tot_k += k
    dens = (tr + b + k) / (c / 1000.0) if c else 0
    rows.append((rel, c, tr, b, k, dens))
    print("%-52s chars=%5d tbl=%3d list=%3d chk=%2d dens=%5.1f" % (rel, c, tr, b, k, dens))

print("\nTOTAL chars=%d table_rows=%d bullets=%d checks=%d" % (tot_c, tot_t, tot_b, tot_k))
print("TOTAL density (items/1k chars) = %.2f" % ((tot_t + tot_b + tot_k) / (tot_c / 1000.0)))

print("\n=== 归档件 ===")
arc = os.path.join(BASE, "090-归档-原始底稿")
for f in sorted(os.listdir(arc)):
    print("  ", f)
