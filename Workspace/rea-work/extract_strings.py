#!/usr/bin/env python3
"""Extrai strings paginaveis de um binario via REA e filtra por padrao."""
import json, re, subprocess, sys

path = sys.argv[1]
minlen = int(sys.argv[2]) if len(sys.argv) > 2 else 10
pattern = re.compile(sys.argv[3]) if len(sys.argv) > 3 else re.compile(r'.')

total, uniq, pages = 0, [], 0
offset, size = 0, 800_000
while True:
    cmd = ["/home/user/rea-work/rea.sh", "inspect-file-strings", path,
           "--min-length", str(minlen), "--offset", str(offset),
           "--length", str(size), "--json"]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    line = next((l for l in out.splitlines() if l.strip().startswith("{")), None)
    if not line:
        break
    d = json.loads(line)
    pages += 1
    nr = (d.get("summary") or {}).get("normalized_result") or {}
    sm = nr.get("summary")
    if not sm:
        code = d.get("code") or (d.get("summary") or {}).get("code") or "?"
        print(f"# pagina offset={offset}: sem summary ({code})")
    else:
        strs = sm.get("strings") or []
        total += len(strs)
        for s in strs:
            v = s if isinstance(s, str) else json.dumps(s)
            if v not in uniq:
                uniq.append(v)
        print(f"# pagina offset={offset}: {len(strs)} strings (total {total})")
    offset += size
    if offset > 200_000_000:
        break

print(f"\n== {total} strings em {pages} paginas, {len(uniq)} unicas ==")
hits = [s for s in uniq if pattern.search(s)]
print(f"== {len(hits)} casam o padrao ==")
for s in hits:
    print("  ", s[:200])
