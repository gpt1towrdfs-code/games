#!/usr/bin/env python3
"""Strings completas via REA: --detail complete + evidence_output por pagina."""
import json, os, re, subprocess, sys, tempfile

path = sys.argv[1]
minlen = int(sys.argv[2]) if len(sys.argv) > 2 else 8
pattern = re.compile(sys.argv[3]) if len(sys.argv) > 3 else re.compile(r".")
size = os.path.getsize(path)

out_dir = tempfile.mkdtemp(prefix="rea-str-")
uniq, total, pages = [], 0, 0
offset = 0
while offset < size:
    ev = os.path.join(out_dir, f"ev-{offset}.json")
    cmd = ["/home/user/rea-work/rea.sh", "inspect-file-strings", path,
           "--min-length", str(minlen), "--offset", str(offset),
           "--length", str(min(size - offset, 800_000)),
           "--detail", "complete", "--evidence_output", ev, "--json"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    line = next((l for l in res.stdout.splitlines() if l.strip().startswith("{")), None)
    if not line:
        print(f"# pagina {offset}: sem saida")
        offset += 800_000
        continue
    d = json.loads(line)
    bundle = (d.get("evidence_bundle") or {}).get("path") or ev
    if not os.path.exists(bundle):
        print(f"# pagina {offset}: sem evidence bundle -> {line[:200]}")
        offset += 800_000
        continue
    b = json.load(open(bundle))
    strs = []
    for rec in b.get("records", []):
        nr = rec.get("normalized_result") or {}
        strs += nr.get("strings") or []
        if not nr.get("strings"):
            nr2 = (rec.get("normalized_result") or {}).get("view") or {}
            strs += nr2.get("strings") or []
        total += len(strs)
        for s in strs:
            v = s if isinstance(s, str) else json.dumps(s)
            if v not in uniq:
                uniq.append(v)
    pages += 1
    print(f"# pagina offset={offset}: +{len(strs)} strings (acum {total})")
    offset += 800_000

print(f"\n== {total} strings / {pages} paginas / {len(uniq)} unicas ==")
hits = [s for s in uniq if pattern.search(s)]
print(f"== {len(hits)} casam o padrao ==")
for s in hits:
    print("  ", s[:200])
