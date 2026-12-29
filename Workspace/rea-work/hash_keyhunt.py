#!/usr/bin/env python3
"""
Testa se o hash do jogo = digest(conteudo + chave) ou digest(chave + conteudo),
usando TODAS as strings do bytecode do jogo como candidatas a chave.
"""
import hashlib, re, sys, zipfile

BIN = "/home/user/rea-work/g32/assets/game_32.bin"
APK = "/home/user/rea-work/magic-rampage-8.2.7.apk"
ALGS = ("md5", "sha1", "sha256")


def bin_strings(d, minlen=1):
    out = []
    cur = bytearray()
    start = 0
    for i, b in enumerate(d):
        if 32 <= b < 127:
            if not cur:
                start = i
            cur.append(b)
        else:
            if len(cur) >= minlen:
                out.append(bytes(cur))
            cur = bytearray()
    if len(cur) >= minlen:
        out.append(bytes(cur))
    return out


def main():
    data = open(BIN, 'rb').read()
    keys = bin_strings(data, 3)
    # chaves unicas, sem bytes de controle
    keys = sorted({k for k in keys if b'\n' not in k and b'\r' not in k})
    print("candidatas a chave: %d" % len(keys))

    z = zipfile.ZipFile(APK)
    names = [n for n in z.namelist() if n.endswith('.enml') and n + '.hash' in z.namelist()]
    names.sort(key=lambda n: len(z.read(n)))
    pairs = [(n, z.read(n), z.read(n + '.hash').decode().strip().lower()) for n in names]
    pairs.append(("assets/npcs/dummy.character",
                  z.read("assets/npcs/dummy.character"),
                  z.read("assets/npcs/dummy.character.hash").decode().strip().lower()))
    print("pares: %d" % len(pairs))

    # alvo: um par pequeno para iterar rapido
    n0, raw0, want0 = pairs[0]
    print("alvo:", n0, want0)

    found = []
    for k in keys:
        for alg in ALGS:
            h = hashlib.new(alg)
            h.update(k + raw0)
            if h.hexdigest() == want0:
                found.append(("key+content", alg, k))
            h = hashlib.new(alg)
            h.update(raw0 + k)
            if h.hexdigest() == want0:
                found.append(("content+key", alg, k))
    print("hits no par 0:", found[:20])

    if found:
        # validar em todos os pares
        for mode, alg, k in found:
            ok = []
            for n, raw, want in pairs:
                data2 = (k + raw) if mode == "key+content" else (raw + k)
                if hashlib.new(alg, data2).hexdigest() == want:
                    ok.append(n)
            print("%s %s %r -> %d/%d" % (mode, alg, k, len(ok), len(pairs)))
    else:
        print("nenhuma chave funciona com os digests padrao")


if __name__ == "__main__":
    main()
