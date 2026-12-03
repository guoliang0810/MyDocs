import json, collections, io, sys
d = json.load(open("_meta/baseline-R2.json", encoding="utf-8"))
out = io.StringIO()
out.write("== BROKEN BY TARGET ==\n")
c = collections.Counter(b["target"] for b in d["broken"])
for t, n in c.most_common():
    out.write(f"{n:3d}  {t}\n")
out.write("\n== BROKEN BY SOURCE ==\n")
by = collections.defaultdict(list)
for b in d["broken"]:
    by[b["src"]].append(b["target"])
for s in sorted(by):
    out.write(f"\n{s}  ({len(by[s])})\n")
    for t in dict.fromkeys(by[s]):
        out.write(f"    -> {t}\n")
out.write("\n== FM MISSING ==\n")
for p in d["fm_missing"]:
    out.write(p + "\n")
open("_meta/broken-R2.txt","w",encoding="utf-8").write(out.getvalue())
print("written", len(out.getvalue()))
