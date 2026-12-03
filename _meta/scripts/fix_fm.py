import re, io
files = [
 (r"600-工作日志与记录\020-日志\2026-11\2026-11-22-示例A-合格-仿真不收敛.md", 'date: "2026-11-22"'),
 (r"600-工作日志与记录\020-日志\2026-11\2026-11-22-示例B-不合格-反面教材.md", 'date: "2026-11-22"'),
 (r"600-工作日志与记录\090-归档\2026-11-12-空模板样本.md", 'date: "2026-11-12"'),
 (r"600-工作日志与记录\090-归档\提示词模板-原始底稿.md", 'archived: 2026-11-22'),
]
for p, anchor in files:
    s = open(p, encoding="utf-8").read()
    if "updated:" in s.split("---")[1]:
        print("skip", p); continue
    s = s.replace(anchor, anchor + "\nupdated: 2026-11-22", 1)
    open(p, "w", encoding="utf-8").write(s)
    print("ok", p)
