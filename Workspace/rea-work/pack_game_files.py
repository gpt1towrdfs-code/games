#!/usr/bin/env python3
"""Gera o zip com todos os arquivos do jogo Magic Rampage, direto do XAPK (sem staging em disco)."""
import hashlib, io, os, sys, time, zipfile

WORK = "/home/user/rea-work"
XAPK = os.path.join(WORK, "mr-latest.xapk")
OUT = os.path.join(WORK, "magic-rampage-8.2.7-game-files.zip")
BASE = "com.asanteegames.magicrampage.apk"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe(name):
    n = os.path.normpath(name)
    if n.startswith("..") or os.path.isabs(n):
        raise RuntimeError(f"caminho inseguro: {name}")
    return n


t0 = time.time()
zx = zipfile.ZipFile(XAPK)
xapk_sha = sha256(XAPK)

# o APK base tambem existe solto no workspace -> hash direto dele
base_apk_path = os.path.join(WORK, "magic-rampage-8.2.7.apk")
base_sha = sha256(base_apk_path)

manifest = f"""Magic Rampage (com.asanteegames.magicrampage) - 8.2.7 (versionCode 1296)
Pacote com todos os arquivos do jogo, extraidos e empacotados pela REA 7.2.0
(analise estatica; o jogo nunca foi executado).

ORIGEM
  XAPK ............ APKPure (d.apkpure.com -> data.winudf.com), {os.path.getsize(XAPK)} bytes
  sha256 do XAPK .. {xapk_sha}
  sha256 do APK .... {base_sha}
  Expansao .obb ... nao ha (os dados do jogo estao em assets/ do APK base)

ESTRUTURA
  base/                    conteudo integral do APK base:
                              AndroidManifest.xml, classes.dex (+ classes2/3.dex),
                              resources.arsc, res/, assets/, META-INF/ (assinatura v2+v3)
  splits/armeabi_v7a/      libs nativas do motor:
                              libmachine.so, libfmod.so, libfmodL.so, libcrypto.so,
                              libssl.so, libc++_shared.so, libcrashlytics*.so,
                              libdatastore_shared_counter.so
  splits/<idioma>/         overlays de recursos por idioma:
                              ar de es fr hi in it ja ko my pt ru th tr vi zh, en
  splits/hdpi/             overlay de densidade
  MANIFEST.txt             este arquivo

REASSEMBLAR PARA INSTALACAO
  cd mr-files/base && zip -r ../app.apk . -x '*.apk'
  o split armeabi-v7a precisa ser instalado junto; os demais splits sao opcionais.

ASSINATURA (identificada pela REA; a cadeia nao foi validada contra as raizes do sistema)
  CN=Andre Santee, O=ASANTEE GAMES, L=Campo Grande, MS, BR   RSA   serial 4F255562
  fingerprint sha256: 8b7611c931947975143bd8dda8d36b804938faad309e7e4001e5822933516264
  esquemas: v2, v3

MOTOR
  GameSalad 2D (GS2D) sob a marca Asantee - ponte JNI net.asantee.gs2d.GS2DJNI
"""

if os.path.exists(OUT):
    os.remove(OUT)

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zo:
    zo.writestr("mr-files/MANIFEST.txt", manifest)

    n = 0
    with open(base_apk_path, "rb") as fh:
        zbase = zipfile.ZipFile(fh)
        for info in zbase.infolist():
            if info.is_dir():
                continue
            name = safe(info.filename)
            data = zbase.read(info)
            zo.writestr(f"mr-files/base/{name}", data)
            n += 1
            if n % 2000 == 0:
                print(f"  base: {n} arquivos ({time.time()-t0:.0f}s)", flush=True)
        zbase.close()
    print(f"  base: {n} arquivos", flush=True)

    for member in zx.namelist():
        if not member.startswith("config.") or not member.endswith(".apk"):
            continue
        tag = member[len("config."):-len(".apk")]
        inner = zipfile.ZipFile(io.BytesIO(zx.read(member)))
        for info in inner.infolist():
            if info.is_dir():
                continue
            name = safe(info.filename)
            zo.writestr(f"mr-files/splits/{tag}/{name}", inner.read(info))
            n += 1
        inner.close()
        print(f"  split {tag} ok", flush=True)

size = os.path.getsize(OUT)
print(f"\n==> {OUT}")
print(f"    {size} bytes ({size/1e6:.1f} MB) | {n} arquivos | {time.time()-t0:.0f}s")
