#!/usr/bin/env python3
"""
Caça ao algoritmo de hash do Magic Rampage.

Pares conhecidos: <arquivo de assets> + <sidecar .hash> (40 hex).
Candidatos: MD5 / SHA1 / SHA256 / SHA512 / CRC32 sobre varias transformacoes
do conteudo, com e sem composicoes (hash de hash, hash com prefixo/sufixo).
"""
import hashlib, os, re, sys, zipfile, itertools, zlib

APK = "/home/user/rea-work/magic-rampage-8.2.7.apk"


def digests(b):
    d = {}
    for alg in ("md5", "sha1", "sha256", "sha512"):
        d[alg] = hashlib.new(alg, b).hexdigest()
    d["crc32"] = "%08x" % zlib.crc32(b)
    return d


def load_pairs():
    z = zipfile.ZipFile(APK)
    names = [n for n in z.namelist() if n.endswith(".enml")]
    pairs = []
    for n in names:
        side = n + ".hash"
        if side in z.namelist():
            h = z.read(side).decode().strip().lower()
            pairs.append((n, z.read(n), h))
    # o dummy
    pairs.append(("assets/npcs/dummy.character",
                  z.read("assets/npcs/dummy.character"),
                  z.read("assets/npcs/dummy.character.hash").decode().strip().lower()))
    return pairs


def transforms(raw):
    """dicionario nome -> bytes"""
    t = {}
    txt = raw.decode("utf-8", "replace")
    t["raw"] = raw
    t["crlf"] = raw.replace(b"\n", b"\r\n")
    t["strip"] = raw.strip()
    t["rstrip"] = raw.rstrip()
    t["lf2crlf_strip"] = txt.replace("\n", "\r\n").strip().encode()
    t["no_final_nl"] = raw[:-1] if raw.endswith(b"\n") else raw
    t["lower"] = raw.lower()
    t["upper"] = raw.upper()
    t["nonl"] = txt.replace("\n", "").encode()
    t["tabs2sp"] = raw.replace(b"\t", b" ")
    t["spaces"] = re.sub(rb"[ \t]+", b" ", raw)
    t["spaces_strip"] = re.sub(rb"[ \t]+", b" ", raw).strip()
    t["crlf_strip"] = txt.replace("\n", "\r\n").strip().encode()
    t["lf_strip"] = txt.strip().encode()
    # sem o bloco id
    m = re.search(r"\nid\s*\n\{.*?\n\}\n", txt, re.S)
    if m:
        t["sem_id"] = (txt[:m.start()] + txt[m.end():]).encode()
        t["sem_id_strip"] = (txt[:m.start()] + txt[m.end():]).strip().encode()
        t["sem_id_hashline"] = re.sub(r"\nid\s*\n\{.*?\n\}\n", "\n", txt, flags=re.S).encode()
    # sem EOF
    if "EOF____" in txt:
        t["sem_eof"] = txt.replace("EOF____", "").encode()
        t["sem_eof_strip"] = txt.replace("EOF____", "").strip().encode()
    return t


def main():
    pairs = load_pairs()
    print("pares carregados: %d" % len(pairs))
    # catalogo de digests por (arquivo, transformacao)
    hits = {}
    for name, raw, want in pairs:
        tn = transforms(raw)
        for tname, content in tn.items():
            d = digests(content)
            for alg, val in d.items():
                if val == want:
                    hits.setdefault((alg, tname), []).append(name)
    if hits:
        for k, v in hits.items():
            print("MATCH", k, "->", len(v), v[:4])
    else:
        print("nenhum match direto (alg x transformacao)")

    # composicoes: hash de hash, hash com prefixo/sufixo
    print("\n=== composicoes ===")
    comp_hits = {}
    for name, raw, want in pairs:
        tn = transforms(raw)
        for tname, content in tn.items():
            d = digests(content)
            base = dict(d)
            # 1) hash de hash
            for a1, v1 in base.items():
                for a2 in ("md5", "sha1", "sha256", "sha512"):
                    h2 = hashlib.new(a2, v1.encode()).hexdigest()
                    if h2 == want:
                        comp_hits.setdefault((a2 + "(" + a1 + ")", tname), []).append(name)
                    # hex->bin
                    try:
                        rawb = bytes.fromhex(v1)
                    except ValueError:
                        rawb = b""
                    if rawb:
                        h3 = hashlib.new(a2, rawb).hexdigest()
                        if h3 == want:
                            comp_hits.setdefault((a2 + "(bin " + a1 + ")", tname), []).append(name)
            # 2) hash com prefixos/sufijos hex do proprio digest
            for a1, v1 in base.items():
                for pre in ("", v1):
                    for suf in ("", v1):
                        cand = pre.encode() + content + suf.encode()
                        for a2 in ("md5", "sha1"):
                            h = hashlib.new(a2, cand).hexdigest()
                            if h == want:
                                comp_hits.setdefault((a2 + "+pre/suf " + a1, tname), []).append(name)
    if comp_hits:
        for k, v in comp_hits.items():
            print("MATCH", k, "->", len(v), v[:4])
    else:
        print("nenhum match em composicoes")


if __name__ == "__main__":
    main()
