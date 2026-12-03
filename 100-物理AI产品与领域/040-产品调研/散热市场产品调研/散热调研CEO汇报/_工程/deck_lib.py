"""Deck helpers: 16:9, data-only slides, CJK/latin font split, thin rules."""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree

# ---------- palette ----------
PRIMARY = "193B5B"
SECOND = "7896B2"
GOLD = "B07D1F"
TEXT = "242D36"
MUTED = "5B6B7B"
LINE = "E7ECF0"
RED = "8A1E1E"
GREEN = "2F6B4F"
TINT = "F4F6F8"

W, H = 13.333, 7.5
M = 0.55
CW = W - 2 * M
RULE_Y = 1.34


def new_deck():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    return prs


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def _set_run(run, size, bold=False, color=TEXT, name="Microsoft YaHei", latin="Arial", italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = latin
    run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
    ea.set("typeface", name)


def txt(slide, x, y, w, h, text, size=14, bold=False, color=TEXT, align=PP_ALIGN.LEFT,
        line=1.2, space_after=2, anchor=MSO_ANCHOR.TOP, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    lines = text.split("\n") if isinstance(text, str) else list(text)
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        p.space_after = Pt(space_after)
        # allow **bold** segments
        parts = ln.split("**")
        for j, seg in enumerate(parts):
            if not seg:
                continue
            r = p.add_run()
            r.text = seg
            _set_run(r, size, bold or (j % 2 == 1), color, italic=italic)
    return box


def _strip_style(shp):
    st = shp._element.find(qn("p:style"))
    if st is not None:
        shp._element.remove(st)


def rect(slide, x, y, w, h, fill=None, line=None, lw=0.75, dash=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    _strip_style(shp)
    shp.shadow.inherit = False
    if fill:
        shp.fill.solid()
        shp.fill.fore_color.rgb = RGBColor.from_string(fill)
    else:
        shp.fill.background()
    if line:
        shp.line.color.rgb = RGBColor.from_string(line)
        shp.line.width = Pt(lw)
        if dash:
            shp.line.dash_style = dash
    else:
        shp.line.fill.background()
    shp.text_frame.word_wrap = True
    return shp


def hline(slide, x, y, w, color=LINE, lw=0.75):
    h = max(0.008, lw * 0.0139)
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.shadow.inherit = False
    shp.fill.solid()
    shp.fill.fore_color.rgb = RGBColor.from_string(color)
    shp.line.fill.background()


def header(slide, chapter, title, kicker=None):
    """chapter tag + data title + hairline rule."""
    tag = rect(slide, M, 0.44, 0.30, 0.30, fill=PRIMARY)
    tf = tag.text_frame
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = chapter
    _set_run(r, 11, True, "FFFFFF")
    if kicker:
        txt(slide, M + 0.42, 0.47, 3.2, 0.24, kicker, size=10.5, color=MUTED)
        txt(slide, M + 0.42, 0.47, 12.0, 0.24, "", size=1)
    txt(slide, M, 0.80, CW, 0.46, title, size=23, bold=True, color=TEXT, line=1.0)
    hline(slide, M, RULE_Y, CW, LINE, 0.9)


def footer(slide, source, page, minutes=None):
    y = 7.06
    hline(slide, M, y - 0.06, CW, LINE, 0.6)
    txt(slide, M, y, 9.6, 0.22, source, size=8.5, color=MUTED)
    right = f"P{page:02d}"
    if minutes:
        right = f"{minutes}  |  " + right
    txt(slide, W - M - 1.6, y, 1.6, 0.22, right, size=8.5, color=MUTED, align=PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def _cell(run_par, text, size, bold, color, align, latin="Arial"):
    run_par.alignment = align
    parts = str(text).split("**")
    for j, seg in enumerate(parts):
        if not seg:
            continue
        r = run_par.add_run()
        r.text = seg
        _set_run(r, size, bold or (j % 2 == 1), color, latin=latin)


def _border(cell, edges=("B",), color=LINE, w=6350):
    tcPr = cell._tc.get_or_add_tcPr()
    for e in edges:
        tag = qn(f"a:ln{e}")
        old = tcPr.find(tag)
        if old is not None:
            tcPr.remove(old)
        ln = etree.Element(tag)
        ln.set("w", str(w))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        clr = etree.SubElement(sf, qn("a:srgbClr"))
        clr.set("val", color)
        dash = etree.SubElement(ln, qn("a:prstDash"))
        dash.set("val", "solid")
        fill = tcPr.find(qn("a:solidFill"))
        if fill is not None:
            fill.addprevious(ln)
        else:
            tcPr.insert(0, ln)


def table(slide, x, y, w, rows, col_w, size=10.5, header_size=10.5, row_h=0.30,
          aligns=None, bold_rows=(), tint_rows=(), cell_color=None, header=True,
          first_col_bold=False, header_fill=PRIMARY, header_color="FFFFFF",
          border_color=LINE, valign=MSO_ANCHOR.MIDDLE, max_h=None, header_h=None):
    nrow, ncol = len(rows), len(rows[0])
    shp = slide.shapes.add_table(nrow, ncol, Inches(x), Inches(y), Inches(w), Inches(row_h * nrow))
    tbl = shp.table
    # kill default banding style
    tbl.first_row = bool(header)
    tbl.horz_banding = False
    total = sum(col_w)
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Emu(int(Inches(w) * cw / total))
    for r in range(nrow):
        tbl.rows[r].height = Inches(row_h)
    if header:
        tbl.rows[0].height = Inches(header_h if header_h is not None else min(row_h, 0.42))
    cell_color = cell_color or {}
    for r in range(nrow):
        for c in range(ncol):
            cell = tbl.cell(r, c)
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = valign
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            is_head = header and r == 0
            al = PP_ALIGN.LEFT
            if aligns:
                al = aligns[c]
            if is_head:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor.from_string(header_fill)
                _cell(p, rows[r][c], header_size, True, header_color, al)
            else:
                cell.fill.background()
                color = cell_color.get((r, c), TEXT)
                bold = (r in bold_rows) or (first_col_bold and c == 0)
                _cell(p, rows[r][c], size, bold, color, al)
                if r in tint_rows:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = RGBColor.from_string(TINT)
                _border(cell, ("B",), border_color)
    # outer top/bottom rules
    for c in range(ncol):
        _border(tbl.cell(0, c), ("T",), border_color, 9525)
        if not header:
            _border(tbl.cell(0, c), ("B",), border_color)
    return shp


def kpi(slide, items, y=1.62, h=1.30, x=M, w=None, gap=0.22):
    n = len(items)
    w = w or CW
    cw = (w - gap * (n - 1)) / n
    for i, (big, label, sub) in enumerate(items):
        cx = x + i * (cw + gap)
        rect(slide, cx, y, cw, h, fill=None, line="D5D9DF")
        txt(slide, cx + 0.18, y + 0.16, cw - 0.36, 0.52, big, size=30, bold=True, color=PRIMARY, line=1.0)
        txt(slide, cx + 0.18, y + 0.72, cw - 0.36, 0.24, label, size=11, color=TEXT, line=1.0)
        if sub:
            txt(slide, cx + 0.18, y + 0.98, cw - 0.36, 0.24, sub, size=9, color=MUTED, line=1.0)


def chart_column(slide, x, y, w, h, cats, series, colors=None, number_format='0.0',
                 legend=False, gap=60, label_size=9, horizontal=False, max_val=None,
                 min_val=0, stacked=False, show_axis=False):
    cd = CategoryChartData()
    cd.categories = cats
    for name, vals in series:
        cd.add_series(name, vals)
    if horizontal:
        ct = XL_CHART_TYPE.BAR_CLUSTERED
    elif stacked:
        ct = XL_CHART_TYPE.COLUMN_STACKED
    else:
        ct = XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = slide.shapes.add_chart(ct, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.font.size = Pt(label_size)
    ch.font.name = "Arial"
    ch.has_title = False
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(9)
    plot = ch.plots[0]
    plot.gap_width = gap
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.font.size = Pt(label_size)
    dl.font.name = "Arial"
    dl.number_format = number_format
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    va = ch.value_axis
    va.has_major_gridlines = False
    va.visible = bool(show_axis)
    if show_axis:
        va.tick_labels.font.size = Pt(label_size - 0.5)
        va.format.line.color.rgb = RGBColor.from_string(LINE)
    va.minimum_scale = min_val
    if max_val:
        va.maximum_scale = max_val
    ca = ch.category_axis
    ca.format.line.color.rgb = RGBColor.from_string(LINE)
    ca.tick_labels.font.size = Pt(label_size + 0.5)
    ca.tick_labels.font.name = "Microsoft YaHei"
    if colors:
        for i, s in enumerate(plot.series):
            s.format.fill.solid()
            s.format.fill.fore_color.rgb = RGBColor.from_string(colors[i % len(colors)])
            s.format.line.fill.background()
    return gf


def chart_pie(slide, x, y, w, h, cats, vals, colors, label_size=9):
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series("s", vals)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.has_title = False
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.RIGHT
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(label_size)
    ch.font.name = "Microsoft YaHei"
    plot = ch.plots[0]
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.font.size = Pt(label_size)
    dl.number_format = '0"%"'
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.BEST_FIT
    for i, s in enumerate(plot.series):
        for j, pt in enumerate(s.points):
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = RGBColor.from_string(colors[j % len(colors)])
    return gf


def quote(slide, text, attr, y=1.75, size=25, w=None):
    w = w or (CW - 1.2)
    x = M + 0.6
    bar = rect(slide, M, y, 0.06, 2.5, fill=GOLD)
    txt(slide, x, y + 0.05, w, 2.2, text, size=size, bold=True, color=TEXT, line=1.45)
    txt(slide, x, y + 2.42, w, 0.3, attr, size=11, color=MUTED)
