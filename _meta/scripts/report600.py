import json, io
d = json.load(open("_meta/after-R2.json", encoding="utf-8"))
out = io.StringIO()
b600 = [b for b in d["broken"] if b["src"].startswith("600-")]
a600 = [b for b in d["ambiguous"] if b["src"].startswith("600-")]
out.write(f"600 broken: {len(b600)}  ambiguous: {len(a600)}\n")
for b in b600: out.write(f"  {b['src']} -> {b['target']}\n")
for b in a600: out.write(f"  AMB {b['src']} -> {b['target']} {b['candidates']}\n")
# 600 stats
docs = {k:v for k,v in d["docs"].items() if k.startswith("600-")}
ch = sum(v["chars"] for v in docs.values()); un = sum(v["units"] for v in docs.values())
out.write(f"\n600 docs: {len(docs)} chars: {ch:,} units: {un:,} density: {un*1000/ch:.1f}\n")
for k,v in sorted(docs.items()):
    out.write(f"  {v['chars']:>6} ch  {v['units']:>4} u  {v['density']:>5}/k  {k.split('/')[-1]}\n")
# whole-vault broken by target
import collections
c = collections.Counter(b["target"] for b in d["broken"])
out.write("\n== top broken targets ==\n")
for t,n in c.most_common(20): out.write(f"{n:3d} {t}\n")
open("_meta/broken-after-R2.txt","w",encoding="utf-8").write(out.getvalue())
print(out.getvalue()[:3000])
