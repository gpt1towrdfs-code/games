#!/usr/bin/env python3
"""Monta um REPORT.md legivel a partir da saida de analyze-apk.sh."""
import json, os, sys, glob

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/rea-work/out-sample"
APK_NAME = os.path.basename(OUT).replace("out-", "") + ".apk"
L: list[str] = []
add = L.append


def load(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return json.load(fh)
    except Exception:
        return None


add(f"# Analise REA — `{APK_NAME}`")
add("")
add("Gerado pela REA (Reverse Engineer Anything) 7.2.0 — analise estatica, o APK nunca e executado.")
add("")

# ---- manifesto ----
pkg = None
for cand in ("package.json", "package-evidence.json"):
    d = load(os.path.join(OUT, cand))
    if not d:
        continue
    if "summary" in d:
        pkg = d["summary"]["normalized_result"]["summary"]
    elif "records" in d:
        pkg = d
    if pkg:
        break

if pkg:
    add("## Manifesto")
    add("")
    for k in ("package_name", "version_name", "version_code", "min_sdk", "target_sdk"):
        if pkg.get(k):
            add(f"- **{k}**: `{pkg[k]}`")
    perms = pkg.get("permissions") or []
    if perms:
        add(f"- **permissoes** ({len(perms)}):")
        for p in perms:
            add(f"  - `{p}`")
    add("")

# ---- assinatura ----
sig = load(os.path.join(OUT, "signature.json"))
if sig:
    nr = sig.get("normalized_result") or sig.get("summary", {}).get("normalized_result") or {}
    art = nr.get("artifact") or {}
    schemes = nr.get("schemes") or {}
    add("## Assinatura")
    add("")
    if art.get("sha256"):
        add(f"- sha256 do APK: `{art['sha256']}`")
    if art.get("bytes"):
        add(f"- tamanho: {art['bytes']} bytes")
    for name, s in schemes.items():
        if isinstance(s, dict) and s.get("present"):
            add(f"- **{name}**: presente")
    seen = set()
    for s in schemes.values():
        if not isinstance(s, dict):
            continue
        for signer in s.get("signers") or []:
            cert = signer.get("certificate") or {}
            if cert.get("sha256_fingerprint") in seen:
                continue
            if cert:
                seen.add(cert.get("sha256_fingerprint"))
                add(f"- signatario: `{cert.get('subject','').replace(chr(10),', ')}`")
                add(f"  - fingerprint sha256: `{cert.get('sha256_fingerprint','')}`")
                add(f"  - serial: `{cert.get('serial_number','')}` | valido ate `{cert.get('not_after','')}`")
                add(f"  - algoritmo da chave: `{cert.get('public_key_algorithm','')}`")
    add("")

# ---- libs nativas ----
rows = []
for path in sorted(glob.glob(os.path.join(OUT, "native", "*.json"))):
    d = load(path)
    name = os.path.basename(path)[:-5]
    if not d or "error" in d:
        err = (d or {}).get("message", "erro")
        rows.append((name, "—", "—", err[:80]))
        continue
    nr = d.get("normalized_result") or {}
    rows.append((name, nr.get("procedure_count", "—"), nr.get("string_count", "—"),
                 nr.get("image_base", "—")))

if rows:
    add("## Libs nativas (Ghidra 12.2)")
    add("")
    add("| lib | procedures | strings | image base |")
    add("|---|---|---|---|")
    for n, p, s, b in rows:
        add(f"| `{n}` | {p} | {s} | `{b}` |")
    add("")

# ---- limitations ----
lims = []
for cand in ("package.json", "package-evidence.json"):
    d = load(os.path.join(OUT, cand))
    if not d:
        continue
    nr = (d.get("summary", {}).get("normalized_result") if "summary" in d else None) or {}
    lims += nr.get("limitations") or []
if lims:
    add("## Limites declarados pela propria REA")
    add("")
    for l in dict.fromkeys(lims):
        add(f"- {l}")
    add("")

path = os.path.join(OUT, "REPORT.md")
with open(path, "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")
print(path)
