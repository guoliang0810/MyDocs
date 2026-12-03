#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""log_lint.py — 校验 600 工作日志是否符合《日志规范与质量门槛》。

用法:
  python log_lint.py [--root <vault>] [--all]
默认只检查 020-日志 下的真实日志（跳过 模板/示例/反面）；--all 含示例与模板。
退出码: 0 全合格 / 1 存在不合格 / 2 解析错误。
"""
import argparse
import os
import re
import sys
from datetime import datetime

ROLES = {"PM", "PjM", "RD", "MFG", "ALG", "MOD", "SIM", "SALES", "FDE", "PMO",
         "UR", "QLT", "PRE", "DATA"}
GATES = {"G0", "G1", "G2", "G3", "G4", "—"}
VIS = {"internal", "customer-shareable"}
BANNED = ["顺利", "沟通良好", "差不多了", "基本完成", "持续跟进", "有序推进"]
SKIP_NAMES = ("模板", "示例", "反面", "00-")
SKIP_ALWAYS = ("00-", "反面")          # 规则文档与反面教材永不评分
TPL_MARKS = ("模板",)                  # 模板只查结构，不评分
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
D_RE = re.compile(r"D-\d{2}A?")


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


def section(body, name):
    """Return text under a heading that starts with `name`, up to next heading of same/higher level."""
    lines = body.splitlines()
    out, grab, level = [], False, 0
    for ln in lines:
        h = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if h:
            if grab and len(h.group(1)) <= level:
                break
            if not grab and name in h.group(2):
                grab, level = True, len(h.group(1))
                continue
        if grab:
            out.append(ln)
    return "\n".join(out)


def load_d_ids(vault):
    p = os.path.join(vault, "500-模板与规范", "00-索引", "02-角色-交付物-门禁矩阵.md")
    if not os.path.exists(p):
        return set()
    s = open(p, encoding="utf-8").read()
    return set(D_RE.findall(s))


def strip_code(s):
    s = re.sub(r"^```.*?^```", "", s, flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", s)


def score(fm, body, d_ids):
    issues, pts = [], 0
    head = []
    # 1) frontmatter 必填与枚举
    for k in ("title", "date", "role", "status"):
        if not fm.get(k):
            issues.append(f"缺 front matter 字段: {k}")
    role_raw = fm.get("role", "")
    roles = [r.strip() for r in role_raw.split("+") if r.strip()]
    if not roles:
        issues.append("role 为空（枚举：PM/PjM/RD/MFG/ALG/MOD/SIM/SALES/FDE/PMO/UR/QLT/PRE/DATA）")
    for r in roles:
        if r not in ROLES:
            issues.append(f"role 非法: {r}")
    if fm.get("gate") and fm["gate"] not in GATES:
        issues.append(f"gate 非法: {fm['gate']}（应为 G0–G4 或 —）")
    if fm.get("visibility") and fm["visibility"] not in VIS:
        issues.append(f"visibility 非法: {fm['visibility']}")

    # 2) 必备分区
    body_nc = strip_code(body)
    for sec in ("事实", "接口", "下一步"):
        if sec not in body_nc:
            issues.append(f"缺分区: {sec}")

    # 3) 事实：含数字或路径的条目数 → 0–3 分
    fact = section(body_nc, "事实")
    anchors = [l for l in fact.splitlines()
               if re.match(r"\s*[-*+]\s+\S", l) and (re.search(r"\d", l) or ".md" in l or "/" in l)]
    pts += 3 if len(anchors) >= 3 else (2 if len(anchors) == 2 else (1 if anchors else 0))
    if not anchors:
        issues.append("事实分区无可核验条目（无数字/路径）")

    # 4) 决策：决定+理由 → 0–2 分
    dec = section(body_nc, "决策")
    has_dec = "决定" in dec
    has_why = ("理由" in dec) or ("原因" in dec)
    pts += 2 if (has_dec and has_why) else (1 if has_dec else 0)
    if not has_dec:
        issues.append("无决策记录（或未写'未决 + 卡在谁'）")

    # 5) 接口：格式 `<角色>-<内容>-<日期>-…` → 0–2 分
    iface = section(body_nc, "接口")
    ok_iface = [l for l in iface.splitlines()
                if re.match(r"\s*[-*+]\s*(我等|我欠)", l) and DATE_RE.search(l)]
    raw_iface = [l for l in iface.splitlines() if re.match(r"\s*[-*+]\s*(我等|我欠)", l)]
    pts += 2 if len(ok_iface) >= 2 else (1 if ok_iface else 0)
    for l in raw_iface:
        if DATE_RE.search(l) is None:
            issues.append(f"接口项无承诺日期: {l.strip()[:40]}")
        if l.count("-") < 3:
            issues.append(f"接口项未用三段式（角色-内容-日期-阻塞）: {l.strip()[:40]}")

    # 6) 空话 → 1 分
    hits = [w for w in BANNED if w in body_nc]
    if hits:
        issues.append("空话/不可核验词: " + "、".join(hits))
    else:
        pts += 1

    # 7) 资产 → 0–2 分
    if re.search(r"L[1-4][：:]|回流", body_nc):
        pts += 2
    elif "本周无" in body_nc:
        pts += 2
    else:
        issues.append("无资产记录（或未写'本周无'）")

    # 8) D 编号有效性
    for d in set(D_RE.findall(body_nc)):
        if d_ids and d not in d_ids:
            issues.append(f"D 编号不在权威矩阵中: {d}")

    return pts, issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    vault = os.path.abspath(a.root)
    base = os.path.join(vault, "600-工作日志与记录", "020-日志")
    d_ids = load_d_ids(vault)
    if not d_ids:
        print("[warn] 未读到 D 编号矩阵，跳过 D 校验")

    files = []
    for dp, _, fns in os.walk(base):
        for fn in fns:
            if not fn.endswith(".md"):
                continue
            if any(k in fn for k in SKIP_ALWAYS):
                continue
            if not a.all and any(k in fn for k in SKIP_NAMES):
                continue
            files.append(os.path.join(dp, fn))
    if not files:
        print("没有待检查的日志（用 --all 检查模板与示例）")
        return 0

    bad = 0
    print(f"{'文件':<52} {'分':>3}  问题")
    print("-" * 100)
    for p in sorted(files):
        rel = os.path.relpath(p, vault)
        text = open(p, encoding="utf-8-sig").read()
        fm, body = parse_fm(text)
        if fm is None:
            print(f"{rel:<52} {0:>3}  缺 front matter")
            bad += 1
            continue
        if any(k in os.path.basename(p) for k in TPL_MARKS):
            n_sec = len(re.findall(r"^##\s+\S", body, re.M))
            miss = []
            if n_sec < 4:
                miss.append(f"分区过少({n_sec})")
            if "自检" not in body:
                miss.append("缺自检表")
            miss_fm = [k for k in ("title", "tags") if not fm.get(k)]
            status = "TPL-OK" if not miss and not miss_fm else "TPL-BAD"
            if status == "TPL-BAD":
                bad += 1
            print(f"{rel:<52} {'-':>3}  {status} {'; '.join(miss + miss_fm)}")
            continue
        # 门禁记录：结构与三选一结论，不按日课评分
        if "判定结论" in body:
            miss = [s for s in ("证据清单", "签字", "自检") if s not in body]
            if not re.search(r"通过|不通过", body):
                miss.append("无三选一结论")
            status = "GT-OK" if not miss else "GT-BAD"
            if status == "GT-BAD":
                bad += 1
            print(f"{rel:<52} {'-':>3}  {status} {'; '.join(miss)}")
            continue
        # 周结：偏差 / 下周 / 自检
        if "周结" in os.path.basename(p) or "## 一、本周事实" in body:
            miss = [s for s in ("偏差", "下周", "自检") if s not in body]
            if not re.search(r"决定|决策", body):
                miss.append("无决策")
            status = "WK-OK" if not miss else "WK-BAD"
            if status == "WK-BAD":
                bad += 1
            print(f"{rel:<52} {'-':>3}  {status} {'; '.join(miss)}")
            continue
        # 事件复盘：时间线 / 根因 / 拦截 / 自检
        if "INC" in os.path.basename(p) or "事件复盘" in body:
            miss = [s for s in ("时间线", "根因", "拦截", "自检") if s not in body]
            status = "IN-OK" if not miss else "IN-BAD"
            if status == "IN-BAD":
                bad += 1
            print(f"{rel:<52} {'-':>3}  {status} {'; '.join(miss)}")
            continue
        # 文件名日期与 front matter 一致
        fn_date = DATE_RE.search(os.path.basename(p))
        if fn_date and fm.get("date") and fm["date"][:10] != fn_date.group(0):
            issues = [f"文件名日期 {fn_date.group(0)} 与 date {fm['date']} 不一致"]
            pts = 0
        else:
            pts, issues = score(fm, body, d_ids)
        if pts < 6:
            bad += 1
        flag = "OK " if pts >= 6 else "LOW"
        print(f"{rel:<52} {pts:>3}  {flag} {'; '.join(issues[:3])}")
        if len(issues) > 3:
            print(f"{'':<52}      ...另有 {len(issues)-3} 条")
    print("-" * 100)
    print(f"共 {len(files)} 个文件，不合格 {bad} 个（阈值 6/10）")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
