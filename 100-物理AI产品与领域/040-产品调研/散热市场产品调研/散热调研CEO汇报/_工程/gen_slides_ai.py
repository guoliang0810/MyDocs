# -*- coding: utf-8 -*-
"""第二阶段：新增「AI 能力边界与护城河」章节（30–35 页）

设计原则（用户新要求）：
- **正式页面只展示数据**：标题改为事实/数字陈述，删除页面上的结论性断言
- **结论与演讲稿 → 演讲者备注**（由 add_notes.py 注入）
"""
import io, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location(
    "g2", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_slides2.py"))
# gen_slides2.py 会在导入时写文件，这里避免副作用：直接复用其模板常量
import re
src = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_slides2.py"),
              encoding='utf-8').read()

# 抽取模板与工具函数（到 "P = {}" 之前）
head = src.split("P = {}")[0]
ns = {'__file__': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen_slides2.py')}
exec(compile(head, "gen_head", "exec"), ns)

page = ns['page']
section = ns['section']
tbl = ns['tbl']
card = ns['card']
t = ns['t']
ul = ns['ul']
C = ns['C']
OUT = ns['OUT']

NEW = {}

# ============ 04 章：AI 能力边界 ============
# 31–35 页由 write_ai_pages.py 直接生成 .slide 文件（避免 Python 字符串转义问题）
NEW[30] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "04", "AI 在工业落地只有三种形态 —— 加速计算 · 设计空间探索 · 文档自动化",
    "一手来源：39 条 JD 词频 + 11 条 AI 反例 ｜ 讲稿 五 · 3分钟", 30).replace('@@L@@', "".join([
    tbl(['形态', '做什么', '行业实证', '样本'], [
        ['加速计算', '把一次仿真压到分钟级', 'PhysicsX：单段传统仿真 >24h → AI 预测秒级', '1'],
        ['设计空间探索', '代理模型连完整 CFD，多参数寻优', 'Cadence：代理预测 vs 完整 CFD 相关系数 0.93', '1'],
        ['文档与流程自动化', '写报告、建库、跑批', '宁德时代：一维速算模型 + 仿真自动化工具', '2'],
    ], [1.2, 1.9, 2.4, 0.5], 165, 14),
    card('但工业 AI 的需求侧占比极低', ul([
        '39 条已核验 JD 中，AI／机器学习／代理模型／降阶模型 出现 <b>3 条 = 7.7%</b>',
        '脚本/编程要求 7 条 = <b>17.9%</b>',
        '⭐ 零脚本要求 <b>28 条 = 71.8%</b>',
        'Siemens / Cadence / Altair / nTop / SimScale 在甲方 JD 中出现 <b>0 次</b>',
    ], 14), accent=C['red']),
])).replace('@@R@@', "".join([
    card('真正在用 AI 仿真的是谁（11 条反例）', ul([
        '<b>中久数创</b>（中物院）— 仿真软件中 AI 大模型功能设计、降阶模型开发',
        '<b>昂科 ACROVIEW</b>（半导体测试设备）— 多尺度热仿真，预测误差压至 10% 内',
        '<b>云道智能</b> — 全面 GPU 化、深度融合 AI 的多物理场 PaaS（伏图）',
        '<b>东方电气</b>（10000+ 人）— AI 算法融合开发、仿真加速、参数反演',
        '<b>合肥水泥院</b> — 代理模型/降阶模型支撑工程分析',
        '<b>宁德时代</b> — 三维新方法 + 一维速算模型 + 自动化代码',
    ], 13), accent=C['main']),
    card('⭐ 结构特征', t('这 11 条<b>全部</b>集中在 CAE 软件厂商、科研院所、<b>研究型岗位</b>，<br/>以及有专职团队的大厂 —— <b style="color:#8A1E1E">没有一个是普通散热件甲方的普遍现状</b>。', 14, C['ink'], True), accent=C['gold']),
]))

for i in sorted(NEW.keys()):
    fn = os.path.join(OUT, "%02d.slide" % i)
    with io.open(fn, 'w', encoding='utf-8', newline='\n') as f:
        f.write(NEW[i])
    print("wrote %02d.slide (%d chars)" % (i, len(NEW[i])))
