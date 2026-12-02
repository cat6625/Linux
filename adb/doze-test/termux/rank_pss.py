# 版本：v1.0.0
# 日期：2026-11-29

import re
import sys

__version__ = "v1.0.0"
__date__ = "2026-11-29"

text = sys.stdin.read()
m = re.search(r"Total PSS by process:\s*\n(.*?)(?:\n\s*\n|\nTotal PSS by )", text, re.S)
block = m.group(1) if m else ""

rows = []
for line in block.splitlines():
    mm = re.match(r"^\s*([0-9,]+)K:\s+(.+?)\s*$", line)
    if mm:
        pss = int(mm.group(1).replace(",", ""))
        proc = mm.group(2).strip()
        rows.append((pss, proc))

rows.sort(key=lambda x: x[0], reverse=True)
for rank, (pss, proc) in enumerate(rows, 1):
    mark = "  <-- TARGET (pearlauncher)" if "pearlauncher" in proc else ""
    print(f"#{rank:<3} {pss:>10,}K : {proc}{mark}")
