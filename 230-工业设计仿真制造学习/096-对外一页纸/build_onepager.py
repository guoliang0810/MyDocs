# -*- coding: utf-8 -*-
"""生成对外一页纸（A4 · 单页）——只用已确认可对外的数字。"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(OUT_DIR, "FEMAI-能力一页纸-2026-11-23.docx")

PRIMARY = RGBColor(0x19, 0x3B, 0x5B)
GOLD = RGBColor(0xB0, 0x7D, 0x1F)
TEXT = RGBColor(0x24, 0x2D, 0x36)
MUTED = RGBColor(0x5B, 0x6B, 0x7B)
FONT = "微软雅黑"

doc = Document()
sec = doc.sections[0]
sec.page_height = Cm(29.7)
sec.page_width = Cm(21.0)
sec.top_margin = Cm(1.3)
sec.bottom_margin = Cm(1.1)
sec.left_margin = Cm(1.8)
sec.right_margin = Cm(1.8)

style = doc.styles["Normal"]
style.font.name = FONT
style.font.size = Pt(9.5)
style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)


def set_run(run, size=9.5, bold=False, color=TEXT, font=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)


def para(text, size=9.5, bold=False, color=TEXT, space_before=0, space_after=2,
         align=WD_ALIGN_PARAGRAPH.LEFT, line=1.18):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line
    r = p.add_run(text)
    set_run(r, size, bold, color)
    return p


def rule(color="E7ECF0", space_after=4):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(space_after)
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    pPr.append(pbdr)


def table(headers, rows, widths, size=8):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        r = p.add_run(h)
        set_run(r, size, True, RGBColor(0xFF, 0xFF, 0xFF))
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "193B5B")
        hdr[i]._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            r = p.add_run(val)
            set_run(r, size, i == 0, TEXT)
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
    return t


# 页眉
para("清航飞迈（FEMAI）｜工程物理 AI 引擎", 8.5, False, MUTED, space_after=1)
rule("193B5B", 5)

# 标题
para("把热与结构设计，压缩到分钟级验证", 19, True, PRIMARY, space_after=3)
para("FEMAI 用物理 AI 把高保真仿真训成秒级模型，让设计探索从“试三版”变成“试五十版”。",
     10, False, TEXT, space_after=1)
rule("E7ECF0", 5)

# 一
para("一、三个可直接验收的能力", 11.5, True, PRIMARY, space_before=2, space_after=3)
table(
    ["能力", "客户现状", "我们交付什么", "可验证结果（同工况口径）"],
    [
        ["① 散热快速预测与结构优化",
         "一轮热方案迭代约 1 周；改一版几何要重算",
         "存量 CAD 变可编辑 → 结构变体生成 → GPU 共形传热 + 物理约束神经算子",
         "单方案评估 周级 → 分钟级；CHT 同网格同硬件加速 5–10 倍；同重量约束下散热性能 +10%；材料用量 −10~20%"],
        ["② 跌落与结构闭环验证",
         "跌落单次数小时且只能算单一姿态；改模代价高",
         "生成式结构 → 代理模型多姿态扫描 → 实测回灌校正 → 公差闭环",
         "跌落 数小时/单姿态 → 秒级/姿态；关键力学响应对标误差 ≤5%；单方案评估 天级 → 分钟级"],
        ["③ 复杂装配体干涉与运动",
         "干涉靠二维图纸或物理试装，返工 1–2 轮",
         "装配约束建模 → 全行程运动仿真 → 四级干涉检查 → 关键性能评估",
         "研发周期 −70%；方案迭代效率 5×；关键性能指标落在允许带内 90%+；沟通成本 −80%"],
    ],
    widths=[2.9, 4.2, 4.7, 5.6],
)
para("注：均为我方在具体项目中的交付结果，口径为“同工况、同测点/同网格”；不是行业平均值，也不代表任意新结构都能达到。",
     7.5, False, MUTED, space_before=2, space_after=4)

# 二
para("二、合作方式：先证明，再扩大", 11.5, True, PRIMARY, space_before=3, space_after=3)
table(
    ["阶段", "内容", "周期", "客户需要提供"],
    [
        ["① 对标验证", "拿一个已完成实测的件，用同工况跑一遍，出偏差与归因", "1 周", "几何、材料、边界、一次实测数据"],
        ["② 项目评估", "针对在研型号做多方案评估与优化，出可评审报告", "2–4 周", "工况矩阵与验收判据"],
        ["③ 平台/部署", "按团队规模上工作流；数据不出域可选离线算力盒", "按需", "IT 环境与数据规范"],
    ],
    widths=[2.4, 7.2, 1.8, 6.0],
)
para("我们不承诺“替代”成熟求解器：我们做设计早期的快速探索与方案筛选，最终签字仍可由高保真复核或实测确认。",
     8, False, TEXT, space_before=2, space_after=4)

# 三
para("三、资质与生态", 11.5, True, PRIMARY, space_before=3, space_after=2)
for line in [
    "· 清华大学航天航空学院庄茁院士创办；20 余人，清北占比 90%+，产研人员占 80%",
    "· 英伟达 Physical AI 全栈合作伙伴；入选 NVIDIA Inception",
    "· 国家人工智能中试基地“AI 辅助结构设计”唯一承接单位；入驻清华 AIcosmos 平台",
    "· 已服务：联通集团、传音、vivo、比亚迪；商飞、成飞、沈飞及多家航天院所",
]:
    para(line, 8.5, False, TEXT, space_after=1)

# 四
para("四、常被问到的三个问题", 11.5, True, PRIMARY, space_before=4, space_after=2)
table(
    ["问题", "直答"],
    [
        ["能替代 Ansys / Abaqus 吗？", "不替代。我们做设计早期的快速探索与方案筛选，结果可导出给成熟求解器复核。"],
        ["我们没有数据，怎么训模型？", "不需要您先有数据：用几何 + 高保真仿真生成样本，再用您的实测校准一次。"],
        ["数据不能出厂怎么办？", "离线算力盒，2–20 ms 本地推理，数据 100% 留在厂内。"],
    ],
    widths=[5.4, 12.0],
)

rule("E7ECF0", 3)
para("数据口径：本页数字来自我方已交付项目，可在签署保密协议后提供对应工况与对标记录；未标注第三方的数据均为我方自测，不作为行业基准。",
     7.5, False, MUTED, space_after=2)
para("清航飞迈（北京）科技有限公司　｜　010-82366255　｜　info@femai.com　｜　www.femai.com",
     8.5, True, PRIMARY, space_before=1, space_after=1)
para("v1.0 · 2026-11-23 · 对外版本（不含客户名称与机型）", 7, False, MUTED)

doc.save(OUT)
print("saved:", OUT)
