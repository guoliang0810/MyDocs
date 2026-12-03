import sys, json
from pptx import Presentation
from pptx.util import Emu

path = sys.argv[1]
prs = Presentation(path)
print("SLIDE_SIZE", prs.slide_width, prs.slide_height, "SLIDES", len(prs.slides))

def shape_text(sh):
    out = []
    if sh.has_text_frame:
        for p in sh.text_frame.paragraphs:
            t = "".join(r.text for r in p.runs)
            if t.strip():
                out.append(("L%d" % (p.level)) + " " + t)
    return out

for i, slide in enumerate(prs.slides, 1):
    print("\n" + "=" * 90)
    print("### SLIDE %d  layout=%s" % (i, slide.slide_layout.name))
    for sh in slide.shapes:
        kind = sh.shape_type
        name = sh.name
        print("-- shape[%s] type=%s name=%s" % (sh.shape_id, kind, name))
        if sh.has_text_frame:
            for line in shape_text(sh):
                print("   TXT| " + line)
        if sh.has_table:
            tbl = sh.table
            print("   TABLE %dx%d" % (len(tbl.rows), len(tbl.columns)))
            for r in tbl.rows:
                cells = [c.text.replace("\n", " / ") for c in r.cells]
                print("   ROW| " + " || ".join(cells))
        if sh.has_chart:
            ch = sh.chart
            print("   CHART type=%s" % ch.chart_type)
            try:
                cats = list(ch.plots[0].categories)
                print("   CATS| " + " | ".join(str(c) for c in cats))
                for s in ch.plots[0].series:
                    print("   SER| %s -> %s" % (s.name, list(s.values)))
            except Exception as e:
                print("   CHART-ERR", e)
    if slide.has_notes_slide:
        nt = slide.notes_slide.notes_text_frame.text
        if nt.strip():
            print("   NOTES| " + nt.replace("\n", " ⏎ "))
