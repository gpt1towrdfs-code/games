#!/usr/bin/env python3
"""
Brute-force final do hash: prefixos/sufixos de 1-2 bytes (little/big endian),
salt binario curto, e comprimentos (inteiro de 4 bytes) prefixados/sufixados.
Usa os 24 pares conhecidos (arquivo -> sidecar .hash).
"""
import hashlib, struct, sys, zipfile

APK = "/home/user/rea-work/magic-rampage-8.2.7.apk"


def load_pairs():
    z = zipfile.ZipFile(APK)
    names = [n for n in z.namelist() if n.endswith('.enml') and n + '.hash' in z.namelist()]
    names.sort(key=lambda n: len(z.read(n)))
    pairs = [(n, z.read(n), z.read(n + '.hash').decode().strip().lower()) for n in names]
    pairs.append(("dummy", z.read("assets/npcs/dummy.character"),
                  z.read("assets/npcs/dummy.character.hash").decode().strip().lower()))
    return pairs


def main():
    pairs = load_pairs()
    n0, raw0, want0 = pairs[0]
    print("alvo:", n0, want0, flush=True)
    algs = {"md5": hashlib.md5, "sha1": hashlib.sha1, "sha256": hashlib.sha256}

    hits = []
    # 1 e 2 bytes de prefixo/sufixo
    for klen in (1, 2):
        for v in range(256 ** klen):
            salt = v.to_bytes(klen, 'little')
            salt2 = v.to_bytes(klen, 'big')
            for s in (salt, salt2):
                for pos in ('pre', 'suf'):
                    data = (s + raw0) if pos == 'pre' else (raw0 + s)
                    for an, f in algs.items():
                        if f(data).hexdigest() == want0:
                            hits.append((an, pos, s))
                            print("HIT", an, pos, s, flush=True)
    print("fase 1 (salt binario 1-2 bytes) concluida, hits:", len(hits), flush=True)

    # tamanho do arquivo (4 bytes LE/BE) como prefixo/sufixo
    for enc in ('little', 'big'):
        s = struct.pack('<I' if enc == 'little' else '>I', len(raw0))
        for pos in ('pre', 'suf'):
            data = (s + raw0) if pos == 'pre' else (raw0 + s)
            for an, f in algs.items():
                if f(data).hexdigest() == want0:
                    hits.append((an, pos + "-len", s))
                    print("HIT", an, pos, "len", s, flush=True)
    print("fase 2 (len) concluida, hits:", len(hits), flush=True)

    # valida os hits em todos os pares
    for an, pos, s in hits:
        f = algs[an]
        ok = []
        for n, raw, want in pairs:
            data = (s + raw) if pos.startswith('pre') else (raw + s)
            if f(data).hexdigest() == want:
                ok.append(n)
        print("VALIDACAO", an, pos, s, "->", len(ok), "/", len(pairs), flush=True)

    if not hits:
        print("NENHUM HIT: o hash nao e digest simples do conteudo com sal binario curto.",
              flush=True)


if __name__ == "__main__":
    main()
