# -*- coding: utf-8 -*-
"""重写 gen_slides_ai.py 中 31–35 页：把 DSL 字符串里的 Python 调用改为占位符注入。

根因：DSL 是 JSX 风格，`{t(...)}` 会被解析为 JS 表达式，运行时 t 未定义。
正确做法：DSL 里只放 `@@X@@` 占位符，Python 侧用 .replace() 注入已渲染好的片段。
"""
import io, os, re

BASE = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(BASE, 'gen_slides_ai.py')
s = io.open(p, encoding='utf-8').read()

# ---------- 通用：把 DSL 字符串中的 {t('...', args)} 转为 @@T<n>@@ ----------
# 为避免复杂的手工重写，改用「渲染后回填」策略：
# 1) 把所有 {t(...)} 替换为唯一占位符
# 2) 在文件末尾统一渲染并 .replace()

CALL_T = re.compile(r"\{t\(((?:[^()]|\([^()]*\))*)\)\}")

used = []


def make_repl():
    def _rep(m):
        used.append(m.group(1))
        return "@@PT%d@@" % (len(used) - 1)
    return _rep


# 逐段处理：找到每个 NEW[n] = page(""" ... """) 块
def process_block(src, block_id):
    """把 block 内 DSL 三引号字符串中的 {t(...)} 换成占位符，并把渲染结果回填。"""
    # 定位块
    marker = "NEW[%d] = page(" % block_id
    i = src.find(marker)
    if i < 0:
        return src, 0
    # 找到三引号开始与结束
    q1 = src.find('"""', i)
    q2 = src.find('"""', q1 + 3)
    dsl = src[q1 + 3:q2]
    if "{t(" not in dsl:
        return src, 0
    calls = []

    def _r(m):
        calls.append(m.group(1))
        return "@@PT%d@@" % (len(calls) - 1)

    new_dsl = CALL_T.sub(_r, dsl)
    src = src[:q1 + 3] + new_dsl + src[q2:]
    return src, calls


# 记录每块待渲染的调用，供末尾统一处理
BLOCK_CALLS = {}
for bid in (31, 32, 33, 34, 35):
    s, calls = process_block(s, bid)
    if calls:
        BLOCK_CALLS[bid] = calls

# 在文件末尾（写文件循环之前）插入渲染逻辑
marker = "for i in sorted(NEW.keys()):"
inject = '''# ---------- 渲染占位符中的 Python 调用 ----------
import re as _re
_ARG = _re.compile(r"'((?:[^'\\\\]|\\\\.)*)'")


def _render_call(expr):
    """把 t('text', fs, color, bold, lh) 或 tbl([...]) 调用渲染为 DSL 片段。"""
    expr = expr.strip()
    if expr.startswith("t("):
        body = expr[2:-1]
        parts, cur, q, buf = [], 0, None, []
        for ch in body:
            if q:
                buf.append(ch)
                if ch == q:
                    q = None
            elif ch in "'\\"":
                q = ch
                buf.append(ch)
            elif ch == ',':
                parts.append(''.join(buf).strip())
                buf = []
            else:
                buf.append(ch)
        parts.append(''.join(buf).strip())
        args = []
        for idx, a in enumerate(parts):
            m = _ARG.match(a)
            if m and m.end() == len(a):
                args.append(m.group(1).replace("\\\\'", "'"))
            else:
                args.append(a)
        fs = int(args[1]) if len(args) > 1 else 15
        color = args[2] if len(args) > 2 else None
        bold = (args[3].strip() == 'True') if len(args) > 3 else False
        lh = float(args[4]) if len(args) > 4 else 1.5
        return t(args[0], fs, color, bold, lh)
    return expr


for _bid, _calls in BLOCK_CALLS.items():
    _cur = NEW[_bid]
    for _i, _c in enumerate(_calls):
        _cur = _cur.replace("@@PT%d@@" % _i, _render_call(_c))
    NEW[_bid] = _cur

'''
s = s.replace(marker, inject + marker)
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print("patched, blocks:", list(BLOCK_CALLS.keys()))
