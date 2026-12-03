# -*- coding: utf-8 -*-
"""修复文本节点中的裸 '<' —— JSX 会把 '< 1.2' 解析为标签开始。

策略：扫描 .slide 文件，找出所有 Text 元素的文本内容，
把其中非标签的 '<' 替换为 '&lt;'。
"""
import io, os, re, glob

BASE = os.path.dirname(os.path.abspath(__file__))
SLIDES = os.path.join(BASE, 'slides')

# 合法标签白名单
ALLOWED = ('br', 'b', 'i', 'span', 'p', 'sub', 'sup')

TEXT_RE = re.compile(
    r'(<Text[^>]*>)(.*?)(</Text>)', re.S)


def fix_text(inner):
    """把文本中的裸 '<' 转义，但保留合法标签。"""
    def repl(m):
        tag = m.group(1)
        if '<' in tag:
            return m.group(0)
        out = []
        i = 0
        while i < len(inner):
            if inner[i] == '<':
                m2 = re.match(r'<(/?)([a-zA-Z]+)', inner[i:])
                if m2 and m2.group(2).lower() in ALLOWED:
                    out.append(inner[i:])
                    i += 1
                    continue
                out.append('&lt;')
                i += 1
            else:
                out.append(inner[i])
                i += 1
        return tag + ''.join(out) + '</Text>'
    return TEXT_RE.sub(repl, inner)


total = 0
files = 0
for f in sorted(glob.glob(os.path.join(SLIDES, '*.slide'))):
    s = io.open(f, encoding='utf-8').read()
    new, cnt = fix_text(s), 0
    # 统计替换数
    for a, b in zip(re.findall(r'<Text[^>]*>.*?</Text>', s, re.S),
                    re.findall(r'<Text[^>]*>.*?</Text>', new, re.S)):
        if a != b:
            cnt += 1
    if new != s:
        io.open(f, 'w', encoding='utf-8', newline='\n').write(new)
        files += 1
        total += cnt
        print("fixed %s (%d text nodes)" % (os.path.basename(f), cnt))

print("files: %d, text nodes: %d" % (files, total))
