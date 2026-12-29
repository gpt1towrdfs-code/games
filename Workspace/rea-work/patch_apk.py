#!/usr/bin/env python3
"""
Patch do catalogo de itens do Magic Rampage (GameSalad 2D) e montagem do APK universal.

Alteracoes (todas no catalogo textual assets/items/*.enml):
  fixedPrice      -> 0    : todos os itens ficam gratis em gold
  coinPrice       -> 0    : todos os itens ficam gratis em tokens do modo competitivo
  maxLevelAllowed -> 22   : teto de upgrade/uso liberado para o nivel maximo do jogo
  dollarPrice     -> INTOCADO (preco real, em dinheiro)
  premium         -> INTOCADO

Tambem mescla as libs nativas do split armeabi-v7a no APK base, gerando
um APK unico e instalavel.
"""
import os, re, shutil, sys, zipfile

WORK = "/home/user/rea-work"
SRC = os.path.join(WORK, "magic-rampage-8.2.7.apk")
SPLIT = os.path.join(WORK, "mr-split/config.armeabi_v7a.apk")
OUT = os.path.join(WORK, "build/magic-rampage-8.2.7-mod-unsigned.apk")

MAX_LEVEL = 22
LOG = []


def patch_enml(text, source):
    stats = {"fixedPrice": 0, "coinPrice": 0, "maxLevelAllowed": 0}

    def sub_price(m):
        stats["fixedPrice"] += 1
        return f"{m.group(1)} = 0;"

    def sub_coin(m):
        stats["coinPrice"] += 1
        return f"{m.group(1)} = 0;"

    def sub_level(m):
        stats["maxLevelAllowed"] += 1
        return f"{m.group(1)} = {MAX_LEVEL};"

    out = re.sub(r"(fixedPrice)\s*=\s*[^;]*;", sub_price, text)
    out = re.sub(r"(coinPrice)\s*=\s*[^;]*;", sub_coin, out)
    out = re.sub(r"(maxLevelAllowed)\s*=\s*[^;]*;", sub_level, out)
    LOG.append((source, stats))
    return out


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if os.path.exists(OUT):
        os.remove(OUT)

    src = zipfile.ZipFile(SRC)
    split = zipfile.ZipFile(SPLIT) if os.path.exists(SPLIT) else None

    total_fixed = total_coin = total_level = 0
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zo:
        for info in src.infolist():
            if info.is_dir():
                continue
            data = src.read(info.filename)
            if info.filename.startswith("assets/items/") and info.filename.endswith(".enml"):
                text = data.decode("utf-8")
                new = patch_enml(text, info.filename)
                data = new.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

        # merge das libs nativas do split -> APK universal
        merged = 0
        if split:
            for info in split.infolist():
                if info.is_dir() or not info.filename.endswith(".so"):
                    continue
                if info.filename in src.namelist():
                    continue
                zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = info.external_attr
                zo.writestr(zi, split.read(info.filename))
                merged += 1

    for source, st in LOG:
        total_fixed += st["fixedPrice"]
        total_coin += st["coinPrice"]
        total_level += st["maxLevelAllowed"]

    print(f"arquivos .enml patcheados : {len(LOG)}")
    print(f"  fixedPrice      -> 0     : {total_fixed} itens")
    print(f"  coinPrice       -> 0     : {total_coin} itens")
    print(f"  maxLevelAllowed -> {MAX_LEVEL}   : {total_level} itens")
    print(f"libs nativas mescladas do split armeabi-v7a: {merged}")
    print(f"APK gerado: {OUT} ({os.path.getsize(OUT)} bytes)")


if __name__ == "__main__":
    main()
