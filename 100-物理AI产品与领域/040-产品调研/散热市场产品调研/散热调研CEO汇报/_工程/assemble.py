# -*- coding: utf-8 -*-
"""装配最终 PPT：按逻辑顺序合并页面并渲染。

顺序：
  01 封面
  02 目录
  03 一页看懂
  04 section 一（推翻三条）
  05-09 推翻三条内容 + 后果
  10 section 二（真正的问题）
  11-15 真问题内容
  16 section 三（市场与钱）
  17-20 市场与钱
  21 section 四（那道门）
  22-23 门与预算
  24-25 产品定义与位置
  26 五件不知道
  27-28 D1/D2/D3
  29 ending

  ⭐ 新增：30-35（AI 能力边界与护城河）插在 03 之后 → 编号变为 04-09
      36（护城河章节过渡）插在 25 之后
"""
import io, os, re, subprocess, sys

SLIDEP = r'C:////Users////liuguoliang////.workbuddy////binaries////node////versions////22.22.2-6////slidep.cmd'
if not os.path.exists(SLIDEP):
    SLIDEP = r'C:////Users////liuguoliang////.workbuddy////binaries////node////versions////22.22.2-6////slidep'

BASE = os.path.dirname(os.path.abspath(__file__))
SLIDES = os.path.join(BASE, 'slides')
OUT_PPTX = os.path.join(BASE, '散热调研CEO汇报.pptx')

# 最终顺序（含新章节）
ORDER = (
    [1, 2, 3]
    + [30, 31, 32, 33]          # AI 能力边界（新增）
    + [4, 5, 6, 7, 8, 9]
    + [10, 11, 12, 13, 14, 15]
    + [16, 17, 18, 19, 20]
    + [21, 22, 23]
    + [24, 25]
    + [36]                      # 护城河章节过渡（新增）
    + [34, 35]                  # 护城河与切入（新增）
    + [26, 27, 28, 29]
)
# 新增页使用 @@PG@@ / @@TOTAL@@ 占位符；旧页用 "N / 29" 字样

print("total pages: %d" % len(ORDER))

# 重新编号页脚与标题里的页码
def renumber(src, newno, total):
    s = src
    s = re.sub(r'(\d+) / 29', '%d / %d' % (newno, total), s)
    s = s.replace('@@PG@@', str(newno)).replace('@@TOTAL@@', str(total))
    return s


def build():
    # 1) 复制并重编号到 build/ 目录
    build_dir = os.path.join(BASE, 'build')
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
    total = len(ORDER)
    for newno, oldno in enumerate(ORDER, start=1):
        src = os.path.join(SLIDES, '%02d.slide' % oldno)
        dst = os.path.join(build_dir, '%02d.slide' % newno)
        s = io.open(src, encoding='utf-8').read()
        s = renumber(s, newno, total)
        # 修复 <br/> → <br />
        s = s.replace('<br/>', '<br />')
        io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
    return build_dir


def render(build_dir):
    out = os.path.join(BASE, '散热调研CEO汇报_new.pptx')
    subprocess.run([SLIDEP, 'create', out], cwd=BASE,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fails = []
    for i in range(1, len(ORDER) + 1):
        f = os.path.join(build_dir, '%02d.slide' % i)
        r = subprocess.run([SLIDEP, 'upsert-dsl', out, '--dsl-file', f],
                           cwd=BASE, capture_output=True, text=True)
        ok = '"ok":true' in r.stdout
        if not ok:
            fails.append((i, r.stdout[-200:]))
    return out, fails


if __name__ == '__main__':
    bd = build()
    out, fails = render(bd)
    print("rendered -> %s" % out)
    if fails:
        print("FAILED pages:")
        for i, msg in fails:
            print("  p%02d %s" % (i, msg))
    else:
        print("all pages rendered OK")
