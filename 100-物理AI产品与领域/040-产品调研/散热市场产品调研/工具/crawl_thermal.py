#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""散热目标企业抓取器（长三角 / 珠三角）

用途：把公开企业名录页里的"公司名 + 城市 + 主营"抓成结构化 CSV，
      字段与 `数据与证据/目标企业库-长三角珠三角-2026-11.csv` 对齐，可直接合并。

只抓公开页面上的公司名与主营描述，不抓联系人、电话、邮箱（合规）。
请遵守目标站点 robots.txt 与使用条款；默认 1.2 秒/请求。

用法：
    python crawl_thermal.py --site 11467 --city shenzhen --cat 8407 --pages 1-10 --out sz.csv
    python crawl_thermal.py --site 1688  --url-file urls.txt --out b2b.csv
    python crawl_thermal.py --merge sz.csv b2b.csv --dedup --tag --out merged.csv

依赖：Python 3.8+ 标准库。
"""
import argparse
import csv
import html
import os
import re
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urljoin

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

# 顺企网城市子域 + 类目：8407=散热系统, 6066=车灯, 5344=暖气片/散热器
CITY_SUB = {
    "shenzhen": "shenzhen", "dongguan": "dongguan", "guangzhou": "guangzhou",
    "foshan": "foshan", "suzhou": "suzhou", "kunshan": "suzhou",
    "changzhou": "changzhou", "ningbo": "ningbo", "taizhou": "taizhou",
    "hangzhou": "hangzhou", "wuxi": "wuxi", "nanjing": "nanjing",
}

# 区县 -> 集群（用于 --tag）
CLUSTER = [
    ("企石", "企石AI散热"), ("东坑", "东坑AI服务器"), ("长安", "东莞散热"),
    ("横沥", "东莞散热"), ("石排", "东莞散热"), ("大岭山", "东莞散热"),
    ("清溪", "东莞散热"), ("大朗", "东莞散热"), ("东城", "东莞散热"),
    ("宝安", "深圳散热"), ("龙华", "深圳散热"), ("龙岗", "深圳散热"),
    ("昆山", "昆山散热器"), ("张浦", "昆山散热器"), ("周市", "昆山散热器"),
    ("吴中", "苏州散热"), ("工业园区", "苏州散热"),
    ("新北", "常州车灯"), ("孟河", "常州车灯"), ("慈溪", "宁波车灯"),
    ("余姚", "宁波车灯"), ("北仑", "宁波车灯"), ("鄞州", "宁波车灯"),
    ("天台", "台州热管理"), ("温岭", "台州热管理"), ("临海", "台州车灯"),
]

FIELDS = ["名称", "股票代码", "省", "市", "区县", "集群", "细分", "类型", "规模备注", "来源", "等级"]


def fetch(url, delay=1.2, retries=2, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept-Language": "zh-CN,zh;q=0.9"})
    for i in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
            for enc in ("utf-8", "gb18030", "gbk"):
                try:
                    return raw.decode(enc)
                except UnicodeDecodeError:
                    continue
            return raw.decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                print(f"  [!] {e.code} 被限流：{url}", file=sys.stderr)
                return ""
            if i == retries:
                print(f"  [!] HTTP {e.code} {url}", file=sys.stderr)
                return ""
        except Exception as e:  # noqa: BLE001
            if i == retries:
                print(f"  [!] {e} {url}", file=sys.stderr)
                return ""
        time.sleep(delay * (i + 2))
    return ""


def parse_11467(page_html, city, cat):
    """顺企网列表页：<a href="//www.11467.com/qiye/xxxx.htm">公司名</a>"""
    out = []
    for m in re.finditer(r'<a[^>]+href="([^"]*?/(?:qiye|company)/[^"]*?)"[^>]*>([^<]{2,40})</a>', page_html):
        name = html.unescape(m.group(2)).strip()
        if len(name) < 4 or any(k in name for k in ("更多", "下一页", "首页", "登录", "注册")):
            continue
        out.append({"名称": name, "省": "", "市": city, "区县": "", "集群": "",
                    "细分": "散热/车灯" if cat in ("8407", "6066") else "待分",
                    "类型": "待核", "规模备注": "", "来源": "顺企网", "等级": "C"})
    return out


def parse_1688(page_html, city):
    """1688 公司黄页：公司名多在 title 或 a 文本里"""
    out = []
    for m in re.finditer(r'<a[^>]+title="([^"]{4,40})"[^>]*>', page_html):
        name = html.unescape(m.group(1)).strip()
        if not re.search(r"(公司|厂|有限|科技|电子|精密|散热|五金)", name):
            continue
        out.append({"名称": name, "省": "", "市": city, "区县": "", "集群": "",
                    "细分": "待分", "类型": "待核", "规模备注": "",
                    "来源": "1688", "等级": "C"})
    return out


def tag_cluster(row):
    blob = " ".join(str(row.get(k, "")) for k in ("区县", "市", "名称"))
    for kw, cluster in CLUSTER:
        if kw in blob:
            row["集群"] = row["集群"] or cluster
            break
    return row


def load_csv(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save_csv(rows, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    print(f"saved {len(rows)} rows -> {path}")


def crawl_11467(city, cat, pages, delay):
    """从列表首页开始，顺着"下一页"翻页，最多 len(pages) 页。"""
    url = f"https://www.11467.com/{city}/search/{cat}.htm"
    rows, seen_urls = [], set()
    for i in range(len(list(pages))):
        if url in seen_urls:
            break
        seen_urls.add(url)
        print(f"[{i + 1}] {url}")
        page = fetch(url, delay=delay)
        if not page:
            break
        got = parse_11467(page, city, cat)
        print(f"    +{len(got)}")
        rows.extend(got)
        m = re.search(r'<a[^>]+href="([^"]+)"[^>]*>\s*(?:下一页|下页|&gt;)', page)
        if not m:
            break
        url = urljoin(url, html.unescape(m.group(1)))
        time.sleep(delay)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", choices=["11467", "1688"])
    ap.add_argument("--city", default="shenzhen")
    ap.add_argument("--cat", default="8407")
    ap.add_argument("--pages", default="1-5", help="如 1-10 或 1,3,5")
    ap.add_argument("--url-file", help="每行一个 URL（1688 用）")
    ap.add_argument("--merge", nargs="*", help="合并若干 CSV")
    ap.add_argument("--dedup", action="store_true")
    ap.add_argument("--tag", action="store_true", help="按区县打集群标签")
    ap.add_argument("--delay", type=float, default=1.2)
    ap.add_argument("--out", default="out.csv")
    a = ap.parse_args()

    if a.merge:
        rows = []
        for p in a.merge:
            rows.extend(load_csv(p))
        if a.dedup:
            seen, uniq = set(), []
            for r in rows:
                k = re.sub(r"\s+", "", r.get("名称", ""))
                if k and k not in seen:
                    seen.add(k)
                    uniq.append(r)
            rows = uniq
        if a.tag:
            rows = [tag_cluster(r) for r in rows]
        save_csv(rows, a.out)
        return

    if a.site == "1688":
        rows = []
        urls = [u.strip() for u in open(a.url_file, encoding="utf-8") if u.strip()] if a.url_file else []
        for u in urls:
            page = fetch(u, delay=a.delay)
            rows.extend(parse_1688(page, a.city))
            time.sleep(a.delay)
    else:
        if "-" in a.pages:
            s, e = a.pages.split("-")
            pages = range(int(s), int(e) + 1)
        else:
            pages = [int(x) for x in a.pages.split(",")]
        rows = crawl_11467(a.city, a.cat, pages, a.delay)

    if a.tag:
        rows = [tag_cluster(r) for r in rows]
    save_csv(rows, a.out)


if __name__ == "__main__":
    main()
