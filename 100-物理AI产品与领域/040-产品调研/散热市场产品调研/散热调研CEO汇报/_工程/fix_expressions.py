# -*- coding: utf-8 -*-
"""后处理器：把生成的 .slide 文件中残留的 Python 表达式渲染为正确 DSL。

背景：gen_slides2.py 中有若干页在 DSL 三引号字符串里手写了 `{t(...)}` / `{tbl(...)}`。
这些在 DSL 里会被当作 JSX 表达式解析 → 运行时报 `t is not defined`。

本脚本扫描 .slide 文件，把这些表达式求值并替换为渲染好的 DSL 片段。
"""
import io, os, re, glob, sys

BASE = os.path.dirname(os.path.abspath(__file__))
SLIDES = os.path.join(BASE, 'slides')

# 复用 gen_slides2 的渲染函数（但只取其头部，避免执行写文件逻辑）
src = io.open(os.path.join(BASE, 'gen_slides2.py'), encoding='utf-8').read()
head = src.split("P = {}")[0]
ns = {'__file__': os.path.join(BASE, 'gen_slides2.py')}
exec(compile(head, "gen_head", "exec"), ns)
t = ns['t']
tbl = ns['tbl']
card = ns['card']
ul = ns['ul']
C = ns['C']


def split_args(body):
    parts, buf, q, depth = [], [], None, 0
    for ch in body:
        if q:
            buf.append(ch)
            if ch == q and (len(buf) < 2 or buf[-2] != '\\'):
                q = None
        elif ch in "'\"":
            q = ch
            buf.append(ch)
        elif ch in '([{':
            depth += 1
            buf.append(ch)
        elif ch in ')]}':
            depth -= 1
            buf.append(ch)
        elif ch == ',' and depth == 0:
            parts.append(''.join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    parts.append(''.join(buf).strip())
    return parts


def lit(a):
    """把 Python 字面量参数转成值。"""
    a = a.strip()
    try:
        return eval(a, {"__builtins__": {}}, {"C": C})
    except Exception:
        return a


def render(expr):
    expr = expr.strip()
    if expr.startswith('t('):
        p = split_args(expr[2:-1])
        txt = lit(p[0])
        fs = int(lit(p[1])) if len(p) > 1 else 15
        color = lit(p[2]) if len(p) > 2 else None
        bold = bool(lit(p[3])) if len(p) > 3 else False
        lh = float(lit(p[4])) if len(p) > 4 else 1.5
        return t(txt, fs, color, bold, lh)
    if expr.startswith('tbl('):
        p = split_args(expr[4:-1])
        headers = lit(p[0])
        rows = lit(p[1])
        widths = lit(p[2]) if len(p) > 2 and p[2] else None
        h = int(lit(p[3])) if len(p) > 3 and p[3] else 250
        fs = int(lit(p[4])) if len(p) > 4 and p[4] else 15
        return tbl(headers, rows, widths, h, fs)
    if expr.startswith('card('):
        p = split_args(expr[5:-1])
        title = lit(p[0])
        body = p[1]
        # body 可能是 {t(...)} 或字符串
        m = re.match(r'^\s*\{(.+)\}\s*$', body, re.S)
        if m:
            body = render(m.group(1))
        else:
            body = t(lit(body))
        rest = {}
        for i, kw in enumerate(['accent', 'bg', 'border', 'tfs', 'tcolor'], start=1):
            if len(p) > i and p[i].strip():
                rest[kw] = lit(p[i])
        return card(title, body, **rest)
    if expr.startswith('ul('):
        p = split_args(expr[3:-1])
        items = lit(p[0])
        fs = int(lit(p[1])) if len(p) > 1 else 15
        color = lit(p[2]) if len(p) > 2 else None
        gap = lit(p[3]) if len(p) > 3 else '7px'
        return ul(items, fs, color, gap)
    return expr


# 匹配 {name( ... )} —— 支持嵌套括号
PAT = re.compile(r'\{(t|tbl|card|ul)\(')


def find_block(s, start):
    """从 '(' 开始找配对的 ')'，返回结束位置（含）。"""
    i = start
    depth = 0
    q = None
    while i < len(s):
        ch = s[i]
        if q:
            if ch == q and (i == 0 or s[i - 1] != '\\'):
                q = None
        elif ch in "'\"":
            q = ch
        elif ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def process(text):
    out = []
    i = 0
    changed = 0
    while True:
        m = PAT.search(text, i)
        if not m:
            out.append(text[i:])
            break
        out.append(text[i:m.start()])
        open_paren = m.end() - 1
        close = find_block(text, open_paren)
        if close < 0:
            out.append(text[m.start():])
            break
        inner = text[m.start() + 1:close + 1]
        try:
            rendered = render(inner)
            out.append(rendered)
            changed += 1
        except Exception as e:
            out.append(text[m.start():close + 1])
            print("   render failed: %s -> %s" % (inner[:60], e))
        i = close + 1
    return ''.join(out), changed


total_files = 0
total_blocks = 0
for f in sorted(glob.glob(os.path.join(SLIDES, '*.slide'))):
    s = io.open(f, encoding='utf-8').read()
    if not PAT.search(s):
        continue
    new, cnt = process(s)
    if cnt:
        io.open(f, 'w', encoding='utf-8', newline='\n').write(new)
        total_files += 1
        total_blocks += cnt
        print("fixed %s (%d blocks)" % (os.path.basename(f), cnt))

print("files: %d, blocks: %d" % (total_files, total_blocks))
