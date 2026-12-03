#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""库健康与指标检查（可复跑）

用法：
    python lib_health.py <库根目录> [--json 输出路径]

输出：
  1. 规模指标：文档数、有效字数、结构化信息单元、密度
  2. 结构指标：断链、孤儿文档、无出链文档、大文档
  3. 一致性指标：关键数字在"结论层/口径层"之外重复出现的次数

设计原则：只读，不改任何文档；结果可 diff（每轮对比）。
"""
import argparse
import io
import json
import os
import re
import sys

SKIP_DIR_PREFIX = ("_archive", ".dsh-office-")
SKIP_DIRS = {"__pycache__", "090-历史归档", "_工程", "_治理", ".git", ".obsidian"}

# 应当"只在一处维护"的关键数字（结论层/口径对照/数据文档之外出现即提示）
KEY_NUMBERS = ["2,281", "2281", "400–600", "400-600", "24.7%", "3.64", "14.75", "74.94", "1,040"]

# 允许出现关键数字的文档（唯一维护处）
ALLOWED = ("04-结论唯一层", "02-产品代际与口径对照", "产业集群与企业底数", "外部数据补充",
           "散热市场研究报告", "03-可判定规则总表",
           "作业标准", "CEO汇报稿", "汇报骨架", "作业方案", "用户研究报告",
           "迭代日志", "结论唯一层", "待办", "目标调整建议书")


def iter_docs(root):
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        parts = [] if rel == "." else rel.split(os.sep)
        if any(p.startswith(SKIP_DIR_PREFIX) or p in SKIP_DIRS for p in parts):
            continue
        for fn in fns:
            if fn.endswith(".md"):
                yield os.path.join(dp, fn), os.path.relpath(os.path.join(dp, fn), root)


def _count_checks():
    """从本文件源码数红灯项数，避免手写常量落后。"""
    import re as _r
    src = io.open(__file__, encoding="utf-8").read()
    return len(_r.findall(r"red\.append\(", src))


EXPECTED_CHECKS = _count_checks()  # 自动统计，不再硬编码

REQUIRED_FM = ("title", "status", "updated")
LEVEL_OR_TYPE = ("evidence_level", "type")


def _fm_missing(s):
    """返回缺失的 front matter 字段名列表；无 front matter 则全缺。"""
    if not s.startswith("---"):
        return list(REQUIRED_FM) + ["evidence_level|type"]
    end = s.find("\n---", 3)
    if end < 0:
        return list(REQUIRED_FM) + ["evidence_level|type"]
    fm = s[3:end]
    missing = [k for k in REQUIRED_FM if not re.search(r"^%s:" % k, fm, re.M)]
    if not any(re.search(r"^%s:" % k, fm, re.M) for k in LEVEL_OR_TYPE):
        missing.append("evidence_level|type")
    return missing


def strip_ws(s):
    return re.sub(r"\s", "", s)


def analyze(root):
    docs = {}
    for path, rel in iter_docs(root):
        s = io.open(path, encoding="utf-8", errors="replace").read()
        lines = s.split("\n")
        docs[os.path.splitext(os.path.basename(path))[0]] = {
            "rel": rel,
            "chars": len(strip_ws(s)),
            "heads": len([l for l in lines if re.match(r"^#{1,6}\s", l)]),
            "tables": len([l for l in lines if l.strip().startswith("|")]),
            "bullets": len([l for l in lines if re.match(r"^\s*(?:[-*+]|\d+\.)\s", l)]),
            "numbers": len(re.findall(r"\d+(?:\.\d+)?", s)),
            # 先剥掉行内代码，避免把 `[[` 这类示例当成链接
            "out": [m.group(1).strip() for m in re.finditer(r"\[\[([^\]|#]+)", re.sub(r"`[^`\n]*`", "", s))],
            "in": 0,
            "exempt_type": bool(re.search(r"^type:\s*(index|log)", s, re.M)),
            "fm_missing": _fm_missing(s),
            "has_bom": s.startswith("\ufeff") or io.open(path, "rb").read(3) == b"\xef\xbb\xbf",
            "has_boundary": bool(re.search(r"(本文边界|本文不负责|^#{1,6}[^\n]*边界)", s, re.M)),
            "has_level": bool(re.search(r"(证据等级|evidence_level|等级说明|\*\*等级\*\*|等级：|等级:)", s)),
            "key_number_hits": [n for n in KEY_NUMBERS if n in s],
            "dup_level_decl": len(re.findall(r"\*\*等级\*\*", s)),
            "dup_boundary_decl": len(re.findall(r"本文边界", s)),
            "text": s,
        }
    # 目标解析：精确名 → 后缀匹配（支持 00-库总览.md 被 [[库总览]] 引用）
    def resolve(target):
        b = os.path.basename(target)
        if b in docs:
            return b
        for key in docs:
            if key.endswith(b):
                return key
        return None

    # inbound
    for k, v in docs.items():
        for t in v["out"]:
            hit = resolve(t)
            if hit and hit != k:
                docs[hit]["in"] += 1
    # link integrity（支持三种解析：库内路径、全库路径、按 basename/别名 解析）
    base_names = set(docs.keys())
    broken = []
    for k, v in docs.items():
        for t in v["out"]:
            if not t or "..." in t:
                continue
            if os.path.exists(os.path.join(root, t.replace("/", os.sep) + ".md")):
                continue
            if os.path.exists(os.path.join(os.path.dirname(root), t.replace("/", os.sep) + ".md")):
                continue
            if resolve(t):
                continue
            broken.append([v["rel"], t])
    # duplicate key numbers
    dup = []
    for k, v in docs.items():
        if any(a in v["rel"] for a in ALLOWED):
            continue
        if v["key_number_hits"]:
            dup.append([v["rel"], v["key_number_hits"]])
    units = sum(v["heads"] + v["tables"] + v["bullets"] + v["numbers"] for v in docs.values())
    chars = sum(v["chars"] for v in docs.values())
    return {
        "totals": {
            "docs": len(docs), "chars": chars, "units": units,
            "density": round(units / (chars / 1000), 1) if chars else 0,
        },
        "structure": {
            "broken_links": len(broken),
            "orphans": [v["rel"] for v in docs.values() if v["in"] == 0],
            "no_outlinks": [v["rel"] for v in docs.values() if not v["out"]],
            "big_docs": sorted([[v["rel"], v["chars"]] for v in docs.values() if v["chars"] > 15000],
                               key=lambda x: -x[1]),
        },
        "consistency": {
            "duplicate_key_numbers": dup,
            "docs_with_boundary": sum(1 for v in docs.values() if v["has_boundary"]),
            "docs_with_level": sum(1 for v in docs.values() if v["has_level"]),
            "applicable_docs": sum(1 for v in docs.values() if not v["exempt_type"]),
            "applicable_with_boundary": sum(1 for v in docs.values() if v["has_boundary"] and not v["exempt_type"]),
            "applicable_with_level": sum(1 for v in docs.values() if v["has_level"] and not v["exempt_type"]),
            "bom_files": [v["rel"] for v in docs.values() if v.get("has_bom")],
            "frontmatter_incomplete": [[v["rel"], v["fm_missing"]] for v in docs.values() if v["fm_missing"]],
            "duplicate_declarations": [[v["rel"], v["dup_level_decl"], v["dup_boundary_decl"]]
                                       for v in docs.values()
                                       if (not v["exempt_type"]) and (v["dup_level_decl"] > 1 or v["dup_boundary_decl"] > 1)],
        },
        "details": {k: {kk: vv for kk, vv in v.items() if kk != "text"} for k, v in docs.items()},
        "broken_list": broken[:50],
    }












# 关键口径：概念 → 允许出现的数字（不是唯一值，是"同概念不该出现别的数"）
KEY_FACTS = [
    ("接活天花板", ["750"]),
    ("雇一个热设计", ["21"]),
    ("热设计工程师年成本", ["21"]),
    ("单席位年费", ["3", "10"]),
]






CN_NUM = "零一二三四五六七八九十"




# 已知豁免：待作者补边界（见 08-待办 B5–B7）
BOUNDARY_EXEMPT = set()  # R98 起清空：三篇已补标准块




STATUS_ALLOWED = {"active", "action-required", "ready", "deprecated", "archive"}




ENTRY_PAGES = [
    "00-库总览", "10-三十秒读完整库", "11-库状态一页纸",
    "13-库使用FAQ", "14-90轮总览", "15-百轮小结",
]








def check_evidence_source(root):
    """数据与证据/ 下的文件必须有「来源：」头（前 40 行内）。"""
    out = []
    for dp, dns, fns in os.walk(root):
        if "数据与证据" not in dp:
            continue
        if any(p.startswith(("_archive", ".dsh-office-")) for p in dp.split(os.sep)):
            continue
        for fn in fns:
            if not fn.lower().endswith((".md", ".csv", ".txt")):
                continue
            p = os.path.join(dp, fn)
            head = io.open(p, encoding="utf-8", errors="replace").read(4000)
            if "来源：" not in head:
                out.append([os.path.relpath(p, root), "缺「来源：」四要素"])
    return out

def check_numbering_gaps(root):
    """规则/结论/决策三套编号必须连续、无幽灵号。"""
    import re as _re
    out = []
    idx = os.path.join(root, "00-索引")
    # 1) 规则 1..N
    p = os.path.join(idx, "03-可判定规则总表.md")
    if os.path.exists(p):
        s = io.open(p, encoding="utf-8", errors="replace").read()
        nums = set(int(m.group(1)) for m in _re.finditer(r"^\| (\d{1,2}) \|", s, _re.M))
        if nums:
            gaps = [i for i in range(1, max(nums) + 1) if i not in nums]
            if gaps:
                out.append(["03-规则总表", "缺编号 %s" % ",".join(map(str, gaps[:8]))])
    # 2) 决策：以 14-90轮总览 的清单为准，反向核对 05 是否齐全
    p_ref = os.path.join(idx, "14-90轮总览.md")
    p_doc = os.path.join(idx, "05-决策记录.md")
    if os.path.exists(p_ref) and os.path.exists(p_doc):
        ref = io.open(p_ref, encoding="utf-8", errors="replace").read()
        doc = io.open(p_doc, encoding="utf-8", errors="replace").read()
        expected = set(m.group(1) for m in _re.finditer(r"D-(\d{3})", ref))
        actual = set(m.group(1) for m in _re.finditer(r"D-(\d{3})", doc))
        miss = sorted(expected - actual)
        if miss:
            out.append(["05-决策记录", "缺 %s" % ",".join("D-" + x for x in miss[:8])])
    # 3) 结论：五组齐全
    p = os.path.join(idx, "04-结论唯一层.md")
    if os.path.exists(p):
        s = io.open(p, encoding="utf-8", errors="replace").read()
        for pre, n in (("M", 6), ("C", 5), ("P", 5), ("K", 5), ("E", 4)):
            have = set(int(m.group(1)) for m in _re.finditer("^\\| %s(\\d) \\|" % pre, s, _re.M))
            miss = [i for i in range(1, n + 1) if i not in have]
            if miss:
                out.append(["04-结论唯一层", "缺 %s" % ",".join("%s%d" % (pre, i) for i in miss[:8])])
    return out

def check_updated_stale(root):
    """front-matter 的 updated 不得落后于文件真实修改日期。"""
    import re as _re
    import datetime as _dt
    out = []
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        parts = [] if rel == "." else rel.split(os.sep)
        if any(p.startswith(("_archive", ".dsh-office-")) or p in ("__pycache__", "_治理") for p in parts):
            continue
        for fn in fns:
            if not fn.endswith(".md"):
                continue
            p = os.path.join(dp, fn)
            s = io.open(p, encoding="utf-8", errors="replace").read()
            m = _re.search(r"^updated:\s*(\d{4}-\d{2}-\d{2})", s, _re.M)
            if not m:
                continue
            upd = m.group(1)
            mt = _dt.date.fromtimestamp(os.path.getmtime(p)).isoformat()
            if mt > upd:
                out.append([os.path.relpath(p, root), "updated %s < mtime %s" % (upd, mt)])
    return out

def check_entry_reachability(root):
    """入口页两两可达：每个入口页都必须链到其余入口页。"""
    import re as _re
    out = []
    idx = os.path.join(root, "00-索引")
    texts = {}
    for name in ENTRY_PAGES:
        p = os.path.join(idx, name + ".md")
        if not os.path.exists(p):
            continue
        s = io.open(p, encoding="utf-8", errors="replace").read()
        texts[name] = _re.sub(r"`[^`\n]*`", "", s)
    for name, s in texts.items():
        missing = []
        for other in texts:
            if other == name:
                continue
            if other not in s:
                missing.append(other)
        if missing:
            out.append([name, "缺链 " + "、".join(m[:8] for m in missing)])
    return out

def check_status_enum(root):
    """front-matter 的 status 必须是五个枚举值之一（说明写 status_note）。"""
    import re as _re
    out = []
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        parts = [] if rel == "." else rel.split(os.sep)
        if any(p.startswith(("_archive", ".dsh-office-")) or p in ("__pycache__", "_治理") for p in parts):
            continue
        for fn in fns:
            if not fn.endswith(".md"):
                continue
            p = os.path.join(dp, fn)
            s = io.open(p, encoding="utf-8", errors="replace").read()
            m = _re.search(r"^status:\s*(.+)$", s, _re.M)
            if not m:
                continue
            v = m.group(1).strip().strip('"').strip("'")
            if v not in STATUS_ALLOWED:
                out.append([os.path.relpath(p, root), "status=%s" % v[:20]])
    return out

def check_boundary_callout(root):
    """长文档（≥1.5 万字）必须有标准边界 callout，用章节代替也算缺。"""
    import re as _re
    out = []
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        parts = [] if rel == "." else rel.split(os.sep)
        if any(p.startswith(("_archive", ".dsh-office-")) or p in ("__pycache__", "_治理", "90-迭代日志") for p in parts):
            continue
        for fn in fns:
            if not fn.endswith(".md"):
                continue
            base = os.path.splitext(fn)[0]
            if base in BOUNDARY_EXEMPT:
                continue
            p = os.path.join(dp, fn)
            s = io.open(p, encoding="utf-8", errors="replace").read()
            if _re.search(r"^type:\s*(index|log|archive|template)", s, _re.M):
                continue
            if len(_re.sub(r"\s", "", s)) < 15000:
                continue
            if "本文边界" not in s:
                out.append([os.path.relpath(p, root), "长文档缺标准边界块"])
    return out

def check_chapter_numbering(root):
    """章节编号连续性：一、二、三…不得跳号（无编号标题不参与）。"""
    import re as _re
    out = []
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        parts = [] if rel == "." else rel.split(os.sep)
        if any(p.startswith(("_archive", ".dsh-office-")) or p in ("__pycache__", "_治理", "90-迭代日志") for p in parts):
            continue
        for fn in fns:
            if not fn.endswith(".md"):
                continue
            p = os.path.join(dp, fn)
            s = io.open(p, encoding="utf-8", errors="replace").read()
            if _re.search(r"^type:\s*(log|archive)", s, _re.M):
                continue
            seq = []
            for line in s.split("\n"):
                m = _re.match(r"^#{1,2}\s*([零一二三四五六七八九十]+)、", line)
                if m and m.group(1) in CN_NUM:
                    seq.append(CN_NUM.index(m.group(1)))
            if len(seq) < 2:
                continue
            for i in range(len(seq) - 1):
                if seq[i + 1] != seq[i] + 1:
                    out.append([os.path.relpath(p, root),
                                "第%d章后跳到第%d章" % (seq[i], seq[i + 1])])
                    break
    return out

def check_section_indexes(root):
    """分区索引是否覆盖本目录全部文档（规则 37 的延伸）。"""
    out = []
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        parts = [] if rel == "." else rel.split(os.sep)
        if any(p.startswith(("_archive", ".dsh-office-")) or p in ("__pycache__", "_治理") for p in parts):
            continue
        idx = None
        for f in fns:
            if f == "00-索引.md" or (f.endswith("索引.md") and "迭代" not in f):
                idx = f
                break
        if not idx or not parts:
            continue
        s = io.open(os.path.join(dp, idx), encoding="utf-8", errors="replace").read()
        for f in fns:
            if not f.endswith(".md") or f == idx:
                continue
            base = os.path.splitext(f)[0]
            if base not in s:
                out.append([os.path.join(rel, idx), "未收录 " + base])
    return out

def check_key_facts(root):
    """跨文档关键数字一致性：概念后紧跟的数字必须在允许集合内。

    匹配前先剥掉括号内容与加粗符号，避免把括号里的单价误当成主数字。
    """
    import re as _re
    out = []
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        parts = [] if rel == "." else rel.split(os.sep)
        if any(p.startswith(("_archive", ".dsh-office-")) or p in ("__pycache__", "_治理") for p in parts):
            continue
        for fn in fns:
            if not fn.endswith(".md") or "迭代日志" in fn:
                continue
            p = os.path.join(dp, fn)
            s = io.open(p, encoding="utf-8", errors="replace").read()
            for raw in s.split("\n"):
                line = raw.replace("*", "")
                line = _re.sub(r"（[^）]*）|\([^)]*\)", "", line)
                for concept, allowed in KEY_FACTS:
                    idx = line.find(concept)
                    if idx < 0:
                        continue
                    tail = line[idx:idx + 25]
                    m = _re.search(r"(\d+(?:\.\d+)?)\s*万", tail)
                    if not m:
                        continue
                    n = m.group(1)
                    if not any(n.startswith(a) for a in allowed):
                        out.append([os.path.relpath(p, root), "%s 后为 %s 万" % (concept, n)])
                    # 同句再扫第二个数字（如「天花板 750 万，做到 700 万就够」）
                    for m2 in _re.finditer(r"(\d+(?:\.\d+)?)\s*万", tail):
                        n2 = m2.group(1)
                        if n2 != n and not any(n2.startswith(a) for a in allowed):
                            out.append([os.path.relpath(p, root), "%s 同句出现 %s 万" % (concept, n2)])
                            break
    return out


def check_structure_rules(root):
    """规则 35（边界三行齐）与规则 37（索引类必标 type）。"""
    import re as _re
    out = []
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        parts = [] if rel == "." else rel.split(os.sep)
        if any(p.startswith(("_archive", ".dsh-office-")) or p in ("__pycache__", "_治理") for p in parts):
            continue
        for fn in fns:
            if not fn.endswith(".md"):
                continue
            p = os.path.join(dp, fn)
            s = io.open(p, encoding="utf-8", errors="replace").read()
            relp = os.path.relpath(p, root)
            typ = _re.search(r"^type:\s*(\w+)", s, _re.M)
            typ = typ.group(1) if typ else ""

            # 规则 37：文件名含「索引」或目录 00-索引 必须有 type
            if ("索引" in fn or os.sep + "00-索引" + os.sep in os.sep + relp) and typ not in ("index", "log", "archive"):
                out.append([relp, "规则37：索引类缺 type"])

            # 规则 35：有边界块的，块内必须有 负责/不负责/等级 三行（日志/归档豁免）
            if typ in ("log", "archive", "index", "template"):
                continue
            i = s.find("本文边界")
            if i < 0:
                continue
            block = s[i:i + 400]
            missing = [k for k in ("负责", "不负责", "等级") if k not in block]
            if missing:
                out.append([relp, "规则35：边界缺 " + "/".join(missing)])
    return out

def check_version_sync(root):
    """核对 00-库总览 的 version 是否等于最新一期迭代日志编号。"""
    import re as _re
    logs_dir = os.path.join(root, "00-索引", "90-迭代日志")
    if not os.path.isdir(logs_dir):
        return None
    nums = []
    for fn in os.listdir(logs_dir):
        m = _re.search(r"迭代日志-R(\d+)\.md$", fn)
        if m:
            nums.append(int(m.group(1)))
    if not nums:
        return None
    latest = max(nums)
    p = os.path.join(root, "00-索引", "00-库总览.md")
    if not os.path.exists(p):
        return None
    s = io.open(p, encoding="utf-8", errors="replace").read()
    m = _re.search(r"^version:\s*R(\d+)", s, _re.M)
    if not m:
        return ["00-库总览", "无 version 字段，最新日志 R%d" % latest]
    cur = int(m.group(1))
    if cur != latest:
        return ["00-库总览", "version R%d → 应为 R%d" % (cur, latest)]
    return None

def check_entry_pages(root, docs_count, chars):
    """核对入口页（摘要/状态页）里声明的规模数字是否与实测一致。

    只检查"总规模"表述，跳过目标值、分类计数（如 N 篇达标/日志/索引/结论）。
    """
    out = []
    targets = [
        os.path.join(root, "00-索引", "10-三十秒读完整库.md"),
        os.path.join(root, "00-索引", "11-库状态一页纸.md"),
    ]
    actual_wan = chars / 10000
    skip_words = ("达标", "日志", "索引", "结论", "文档清单", "篇数", "基线", "目标", "3×", "175", "可对外")
    for p in targets:
        if not os.path.exists(p):
            continue
        s = io.open(p, encoding="utf-8", errors="replace").read()
        rel = os.path.relpath(p, root)
        for line in s.split("\n"):
            if any(w in line for w in skip_words):
                continue
            for m in re.finditer(r"(\d{2,3})\s*篇", line):
                v = int(m.group(1))
                if abs(v - docs_count) > max(3, docs_count * 0.05):
                    out.append([rel, "篇数 %d→%d" % (v, docs_count)])
            if "strict" in line:
                m2 = re.search(r"(\d+)\s*项", line)
                if m2 and int(m2.group(1)) != EXPECTED_CHECKS:
                    out.append([rel, "检查项数 %s→%d" % (m2.group(1), EXPECTED_CHECKS)])
            for m in re.finditer(r"(\d+(?:\.\d+)?)\s*万字", line):
                v = float(m.group(1))
                if abs(v - actual_wan) > max(0.8, actual_wan * 0.08):
                    out.append([rel, "字数 %.1f→%.1f" % (v, actual_wan)])
    return out


def check_conclusions(root):
    """统计结论唯一层的结论条数与状态分布（避免手算）。"""
    p = os.path.join(root, "00-索引", "04-结论唯一层.md")
    if not os.path.exists(p):
        return {}
    s = io.open(p, encoding="utf-8", errors="replace").read()
    rows = []
    for l in s.split("\n"):
        if re.match(r"^\| [MCPKE]\d \|", l):
            cols = [c.strip() for c in l.strip("|").split("|")]
            if len(cols) == 6:
                rows.append(cols)
    status = {}
    for c in rows:
        st = c[5]
        status[st] = status.get(st, 0) + 1
    return {"count": len(rows), "status": status}


def check_cards(root):
    """速查卡体检：字数声明是否过期、§ 引用的章节是否还存在。"""
    import re as _re
    out = []
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        parts = [] if rel == "." else rel.split(os.sep)
        if any(p.startswith(("_archive", ".dsh-office-")) or p in ("__pycache__", "_治理") for p in parts):
            continue
        for fn in fns:
            if not fn.endswith(".md") or "迭代日志" in fn:
                continue
            p = os.path.join(dp, fn)
            s = io.open(p, encoding="utf-8", errors="replace").read()
            i = s.find("速查卡")
            if i < 0:
                continue
            block = s[i:i + 600]
            relp = os.path.relpath(p, root)
            m = _re.search(r"(\d+(?:\.\d+)?)\s*万字", block)
            if m:
                claimed = float(m.group(1))
                actual = round(len(_re.sub(r"\s", "", s)) / 10000, 1)
                if abs(actual - claimed) > max(0.5, claimed * 0.3):
                    out.append([relp, "字数 %.1f→%.1f" % (claimed, actual)])
            refs = set(_re.findall(r"§([零一二三四五六七八九十]+|\d+(?:\.\d+)?)", block))
            heads = [l for l in s.split("\n") if _re.match(r"^#{1,4}\s", l)]
            for r in refs:
                ok = False
                for h in heads:
                    if not r.isdigit() and _re.match(r"^#{1,4}\s*%s、" % r, h):
                        ok = True
                        break
                    if _re.match(r"^#{1,4}\s*%s[\s、.]" % _re.escape(r), h):
                        ok = True
                        break
                if not ok:
                    out.append([relp, "§%s 不存在" % r])
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--json", default="")
    ap.add_argument("--strict", action="store_true", help="有红灯则退出码 2")
    ap.add_argument("--human", action="store_true", help="只输出一句话结论")
    a = ap.parse_args()
    res = analyze(os.path.abspath(a.root))
    res["consistency"]["stale_cards"] = check_cards(os.path.abspath(a.root))
    res["consistency"]["conclusions"] = check_conclusions(os.path.abspath(a.root))
    res["consistency"]["structure_rule_violations"] = check_structure_rules(os.path.abspath(a.root))
    res["consistency"]["key_fact_drift"] = check_key_facts(os.path.abspath(a.root))
    res["consistency"]["evidence_source"] = check_evidence_source(os.path.abspath(a.root))
    res["consistency"]["numbering_gaps"] = check_numbering_gaps(os.path.abspath(a.root))
    res["consistency"]["updated_stale"] = check_updated_stale(os.path.abspath(a.root))
    res["consistency"]["entry_reachability"] = check_entry_reachability(os.path.abspath(a.root))
    res["consistency"]["status_enum"] = check_status_enum(os.path.abspath(a.root))
    res["consistency"]["boundary_callout"] = check_boundary_callout(os.path.abspath(a.root))
    res["consistency"]["chapter_numbering"] = check_chapter_numbering(os.path.abspath(a.root))
    res["consistency"]["section_index_gaps"] = check_section_indexes(os.path.abspath(a.root))
    _vs = check_version_sync(os.path.abspath(a.root))
    res["consistency"]["version_mismatch"] = [_vs] if _vs else []
    res["consistency"]["entry_mismatch"] = check_entry_pages(
        os.path.abspath(a.root), res["totals"]["docs"], res["totals"]["chars"])
    out = json.dumps(res, ensure_ascii=False, indent=1)
    if a.json:
        io.open(a.json, "w", encoding="utf-8").write(out)
    if a.human:
        tot = res["totals"]
        c = res["consistency"]
        weak = c.get("weak_links", [])
        cc = c.get("conclusions", {})
        print("库体检：%d 篇 / %.1f 万字 / 密度 %.1f ｜ 断链 %d ｜ 孤儿 %d ｜ 弱连接 %d ｜ 过期卡片 %d ｜ 结论 %d 条" % (
            tot["docs"], tot["chars"] / 10000, tot["density"],
            res["structure"]["broken_links"], len(res["structure"]["orphans"]),
            len(weak), len(c.get("stale_cards", [])), cc.get("count", 0)))
        return 0
    print(json.dumps({"totals": res["totals"],
                      "structure": {k: (len(v) if isinstance(v, list) else v)
                                    for k, v in res["structure"].items()},
                      "consistency": {"dup_docs": len(res["consistency"]["duplicate_key_numbers"]),
                                      "with_boundary": res["consistency"]["docs_with_boundary"],
                                      "with_level": res["consistency"]["docs_with_level"]}},
                     ensure_ascii=False))
    red = []
    c = res["consistency"]
    if res["structure"]["broken_links"]:
        red.append("broken_links=%d" % res["structure"]["broken_links"])
    if c.get("evidence_source"):
        red.append("evidence_source=%d" % len(c["evidence_source"]))
    if c.get("numbering_gaps"):
        red.append("numbering_gaps=%d" % len(c["numbering_gaps"]))
    if c.get("updated_stale"):
        red.append("updated_stale=%d" % len(c["updated_stale"]))
    if c.get("entry_reachability"):
        red.append("entry_reachability=%d" % len(c["entry_reachability"]))
    if c.get("status_enum"):
        red.append("status_enum=%d" % len(c["status_enum"]))
    if c.get("boundary_callout"):
        red.append("boundary_callout=%d" % len(c["boundary_callout"]))
    if c.get("chapter_numbering"):
        red.append("chapter_numbering=%d" % len(c["chapter_numbering"]))
    if c.get("section_index_gaps"):
        red.append("section_index_gaps=%d" % len(c["section_index_gaps"]))
    if c.get("key_fact_drift"):
        red.append("key_fact_drift=%d" % len(c["key_fact_drift"]))
    if c.get("structure_rule_violations"):
        red.append("structure_rules=%d" % len(c["structure_rule_violations"]))
    if c.get("version_mismatch"):
        red.append("version_mismatch=%s" % c["version_mismatch"][0][1])
    if c.get("entry_mismatch"):
        red.append("entry_mismatch=%d" % len(c["entry_mismatch"]))
    if c.get("bom_files"):
        red.append("bom=%d" % len(c["bom_files"]))
    if c.get("frontmatter_incomplete"):
        red.append("frontmatter_incomplete=%d" % len(c["frontmatter_incomplete"]))
    if c.get("applicable_with_boundary", 0) < c.get("applicable_docs", 0):
        red.append("boundary %d/%d" % (c["applicable_with_boundary"], c["applicable_docs"]))
    if c.get("applicable_with_level", 0) < c.get("applicable_docs", 0):
        red.append("level %d/%d" % (c["applicable_with_level"], c["applicable_docs"]))
    if c.get("stale_cards"):
        red.append("stale_cards=%d" % len(c["stale_cards"]))
    if c.get("duplicate_declarations"):
        red.append("duplicates=%d" % len(c["duplicate_declarations"]))
    if red:
        print("STRICT-FAIL: " + "; ".join(red))
        if a.strict:
            return 2
    else:
        tot = res["totals"]
        weak = res["consistency"].get("weak_links", [])
        tail = ("；但有 %d 篇内容文档仅被引用一次，建议补入链" % len(weak)) if weak else ""
        print("一句话结论：库是干净的——%d 篇文档、%.1f 万字、密度 %.1f，无断链、无缺字段、无过期卡片%s。" %
              (tot["docs"], tot["chars"] / 10000, tot["density"], tail))
    return 0


if __name__ == "__main__":
    sys.exit(main())
