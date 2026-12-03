#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cross_check_600.py — 600 库内部四源一致性校验。

四个"真相源"必须一致：
  A. 文件系统（010-角色日志标准/6xx-*.md）
  B. README 的角色表
  C. 100-角色日志标准索引的角色表
  D. 00-角色日志速查卡的角色表

同时校验：每个 6xx 的 paired_standard 是否存在；文档内 D 编号是否在 500 矩阵中。
用法: python cross_check_600.py [--root <vault>]
退出码: 0 一致 / 1 有差异
"""
import argparse
import os
import re
import sys

ROLE_DIR = os.path.join("600-工作日志与记录", "010-角色日志标准")
FM_RE = re.compile(r"^---\s*\n(.*?)\n---", re.S)
LINK6 = re.compile(r"\[\[600-工作日志与记录/010-角色日志标准/(6\d{2}-[^\]|#]+)")
LINK5 = re.compile(r"\[\[(500-模板与规范/100-角色作业标准/1\d{2}[^\]|#]*)")
CODE_RE = re.compile(r"`([A-Z][A-Za-z]{1,4})`")
D_RE = re.compile(r"D-\d{2}A?")


def read(p):
    return open(p, encoding="utf-8-sig").read()


def fm_of(text):
    m = FM_RE.match(text)
    if not m:
        return {}
    d = {}
    for line in m.group(1).splitlines():
        mm = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if mm:
            d[mm.group(1)] = mm.group(2).strip().strip('"').strip("'")
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    rdir = os.path.join(root, ROLE_DIR)

    files = sorted(f for f in os.listdir(rdir)
                   if re.match(r"6\d{2}-.*\.md$", f))
    file_names = {f[:-3] for f in files}
    print(f"A. 文件系统：{len(files)} 个角色标准")

    readme = read(os.path.join(root, "600-工作日志与记录", "README.md"))
    index = read(os.path.join(rdir, "100-角色日志标准索引.md"))
    card = read(os.path.join(rdir, "00-角色日志速查卡.md"))

    def links(text):
        return {m.group(1).split("/")[-1].strip() for m in LINK6.finditer(text)}

    b, c = links(readme), links(index)
    d_codes = set(CODE_RE.findall(card.split("## 二")[0]))  # 只看角色表部分
    b_codes = set(CODE_RE.findall(index.split("## 二")[0]))
    print(f"B. README 角色表：{len(b)} 条链接")
    print(f"C. 索引角色表：{len(c)} 条链接，{len(b_codes)} 个角色码")
    print(f"D. 速查卡角色表：{len(d_codes)} 个角色码")

    bad = 0
    for name, s in (("README", b), ("索引", c)):
        miss = file_names - s
        extra = s - file_names
        if miss:
            print(f"  [差异] {name} 缺少: {sorted(miss)}")
            bad += 1
        if extra:
            print(f"  [差异] {name} 指向不存在的文件: {sorted(extra)}")
            bad += 1
    if b_codes != d_codes:
        print(f"  [差异] 索引与速查卡角色码不一致: 仅索引={sorted(b_codes - d_codes)} 仅速查卡={sorted(d_codes - b_codes)}")
        bad += 1

    # paired_standard 与 D 编号
    d_ids = set()
    p500 = os.path.join(root, "500-模板与规范", "00-索引", "02-角色-交付物-门禁矩阵.md")
    if os.path.exists(p500):
        d_ids = set(D_RE.findall(read(p500)))
    for f in files:
        text = read(os.path.join(rdir, f))
        fm = fm_of(text)
        code = fm.get("role_code", "").strip('"')
        pref = f.split("-")[0]
        if code and code != pref:
            print(f"  [差异] {f}: role_code={code} 与文件名前缀 {pref} 不一致")
            bad += 1
        m = LINK5.search(text)
        if not m:
            print(f"  [差异] {f}: 未链接到 500 的配套作业标准")
            bad += 1
        else:
            target = m.group(1).strip()
            if not os.path.exists(os.path.join(root, target + ".md")):
                print(f"  [差异] {f}: 配套标准不存在 -> {target}")
                bad += 1
        if d_ids:
            for d in sorted(set(D_RE.findall(text))):
                if d not in d_ids:
                    print(f"  [差异] {f}: D 编号不在 500 矩阵中 -> {d}")
                    bad += 1

    print()
    if bad:
        print(f"结论：发现 {bad} 处不一致")
        return 1
    print("结论：四源一致，配套标准与 D 编号全部有效")
    return 0


if __name__ == "__main__":
    sys.exit(main())
