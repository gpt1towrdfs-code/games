#!/usr/bin/env python3
"""
Rebuild completo e reproduzivel do Magic Rampage 8.2.7 modado.

Pipeline (na ordem que o Android espera):

  1. extrai o APK base original
  2. patcha o catalogo (.enml): zera precos e libera todos os niveis
  3. liga as definedWords de integridade do engine em assets/app.enml
  4. mescla as 11 libs nativas do split armeabi_v7a
  5. corrige o AndroidManifest.xml binario:
       - remove android:requiredSplitTypes  (causa do INSTALL_FAILED_MISSING_SPLIT)
       - remove android:splitTypes
       - remove os meta-data obsoletos da Play Store e do source stamp
  6. empacota preservando o metodo de compressao original
     (resources.arsc e os DEX ficam STORED, como a Play entrega)
  7. zipalign -p -f 4   (alinha resources.arsc em 4 bytes e as libs em pagina)
  8. apksigner          (v1 + v2 + v3)  -- SEMPRE depois do align

Saidas:
  build/magic-rampage-8.2.7-mod-unsigned.apk
  build/magic-rampage-8.2.7-mod-aligned.apk
  magic-rampage-8.2.7-mod.apk   (final, assinado)
"""
import os
import re
import shutil
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch_manifest  # noqa: E402

WORK = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(WORK, "magic-rampage-8.2.7.apk")
SPLIT = os.path.join(WORK, "mr-split/config.armeabi_v7a.apk")
STAGE = os.path.join(WORK, "stage")
BUILD = os.path.join(WORK, "build")
UNSIGNED = os.path.join(BUILD, "magic-rampage-8.2.7-mod-unsigned.apk")
ALIGNED = os.path.join(BUILD, "magic-rampage-8.2.7-mod-aligned.apk")
FINAL = os.path.join(WORK, os.environ.get("MR_OUT", "magic-rampage-8.2.7-mod.apk"))

BT = "/home/user/.local/rea-tools/android-14"
KEYSTORE = os.path.join(WORK, "mod.keystore")
KS_ALIAS = "magicrampage"
KS_PASS = "magicrampage"

MAX_LEVEL = 22
# MR_DEFINED_WORDS permite escolher o conjunto de flags do engine.
#   padrao (= upstream mod-v4): SKIP_ALL_HASH_UPDATES,TESTING_IGNORE_ITEMS,DO_NOT_NOTIFY_SUSPECT
#   upstream mod-v2            : + SKIP_ALL_TESTS
DEFINED_WORDS = os.environ.get(
    "MR_DEFINED_WORDS",
    "SKIP_ALL_HASH_UPDATES,TESTING_IGNORE_ITEMS,DO_NOT_NOTIFY_SUSPECT")

# o source stamp (prova no APK Signing Block) morre ao re-assinar, e nao da
# para refaze-lo sem a chave de stamp da Google -> o arquivo e removido junto
# com a declaracao no manifesto.
DROP_ENTRIES = ("stamp-cert-sha256",)

# Cada .enml do catalogo tem um sidecar "<arquivo>.hash" com a assinatura de
# integridade. Ao alterar o catalogo, o sidecar antigo deixa de bater com o
# conteudo e o jogo marca o arquivo como suspeito ("suspicious-enml-files",
# "Restricted item found:"). Como o algoritmo de hash do jogo e um custom
# (nao e MD5/SHA1 do arquivo), nao da para recalcular o sidecar -> ele e
# removido para o catalogo alterado ser aceito.
DROP_HASH_SIDECARS = True

# Substitui assets/npcs/dummy.character (o descriptor de jogador modelo) pelo
# save liberado, para que slots novos ja nasçam com tudo.
# v3 quebrou o runtime ("Invalid dummy file") porque sobrescreveu o dummy com o
# save. O dummy ORIGINAL e o template validado pelo jogo e precisa permanecer
# intocado. MR_EMBED_SAVE=0 desliga tudo (dummy e save ficam fora do build).
EMBED_SAVE = os.environ.get("MR_EMBED_SAVE", "0") == "1"
# MR_PATCH_CATALOGS=0 mantem os .enml originais (build de controle p/ isolar
# a causa de falhas em runtime).
PATCH_CATALOGS = os.environ.get("MR_PATCH_CATALOGS", "1") == "1"
SAVE_FILE = os.environ.get("MR_SAVE_FILE") or os.path.join(WORK, "magic-rampage-save-maxed.character")


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        raise SystemExit("falhou: %s" % " ".join(cmd))
    return r.stdout


def patch_enml(text):
    n = {"fixedPrice": 0, "coinPrice": 0, "maxLevelAllowed": 0}

    def f(m):
        n["fixedPrice"] += 1
        return f"{m.group(1)} = 0;"

    def c(m):
        n["coinPrice"] += 1
        return f"{m.group(1)} = 0;"

    def l(m):
        n["maxLevelAllowed"] += 1
        return f"{m.group(1)} = {MAX_LEVEL};"

    text = re.sub(r"(fixedPrice)\s*=\s*[^;]*;", f, text)
    text = re.sub(r"(coinPrice)\s*=\s*[^;]*;", c, text)
    text = re.sub(r"(maxLevelAllowed)\s*=\s*[^;]*;", l, text)
    return text, n


def patch_app_enml(text):
    """Liga as definedWords no bloco 'default' (o bloco do Android)."""
    if re.search(r"^[ \t]*definedWords\s*=", text, re.M):
        return text, False
    m = re.search(r"^default\s*\{", text, re.M)
    if not m:
        return text, False
    ins = ("\n\t// --- patch local: disables engine asset-hash check "
           "(item catalog was edited) ---\n"
           f"\tdefinedWords = {DEFINED_WORDS};\n")
    pos = m.end()
    return text[:pos] + ins + text[pos:], True


def main():
    # ---- 1. extrai ----
    if os.path.exists(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE)
    with zipfile.ZipFile(SRC) as z:
        z.extractall(STAGE)
    print("1. extraido")

    # ---- 2. patch do catalogo ----
    tot = {"fixedPrice": 0, "coinPrice": 0, "maxLevelAllowed": 0}
    files = 0
    altered = []
    items_dir = os.path.join(STAGE, "assets/items")
    if PATCH_CATALOGS:
        for fn in sorted(os.listdir(items_dir)):
            if not fn.endswith(".enml"):
                continue
            p = os.path.join(items_dir, fn)
            raw = open(p, "rb").read()
            text, n = patch_enml(raw.decode("utf-8"))
            for k in tot:
                tot[k] += n[k]
            if n["fixedPrice"] or n["coinPrice"] or n["maxLevelAllowed"]:
                open(p, "w", encoding="utf-8", newline="").write(text)
                files += 1
                altered.append(fn)
    print(f"2. catalogo: {files} .enml alterados | fixedPrice=0: {tot['fixedPrice']} | "
          f"coinPrice=0: {tot['coinPrice']} | maxLevelAllowed={MAX_LEVEL}: "
          f"{tot['maxLevelAllowed']}" + ("" if PATCH_CATALOGS else " [PRISTINO]"))

    # ---- 3. flags de integridade do engine ----
    app = os.path.join(STAGE, "assets/app.enml")
    text = open(app, encoding="utf-8").read()
    text, ok = patch_app_enml(text)
    if ok:
        open(app, "w", encoding="utf-8", newline="").write(text)
    print(f"3. app.enml: definedWords = {DEFINED_WORDS} ({'ok' if ok else 'ja existia'})")

    # ---- 3b. dummy de slot novo ----
    # v3 embutiu o save no lugar do dummy e o jogo passou a rejeitar todo slot
    # novo ("Invalid dummy file. Please contact support."): o dummy original e
    # um template com invariantes proprias (id/hash/facts) que o save nao tem.
    # Desde o v4 o dummy fica PRISTINO (e o sidecar .hash dele e mantido);
    # o save liberado segue como asset separado para importacao manual.
    if EMBED_SAVE:
        dummy = os.path.join(STAGE, "assets/npcs/dummy.character")
        save = open(SAVE_FILE, "rb").read()
        with open(dummy, "wb") as fh:
            fh.write(save)
        print(f"3b. EXPERIMENTO: save embutido no lugar do dummy ({len(save)} bytes)")
    else:
        print("3b. dummy.character permanece pristino (correcao do v3)")

    # ---- 4. merge das libs nativas ----
    merged = 0
    with zipfile.ZipFile(SPLIT) as z:
        for info in z.infolist():
            if info.is_dir() or not info.filename.endswith(".so"):
                continue
            dest = os.path.join(STAGE, info.filename)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as fh:
                fh.write(z.read(info.filename))
            merged += 1
    print(f"4. libs nativas mescladas: {merged}")

    # ---- 5. patch do manifesto binario ----
    mf = os.path.join(STAGE, "AndroidManifest.xml")
    raw = open(mf, "rb").read()
    before = patch_manifest.summarize(patch_manifest.Axml(raw))
    new, report = patch_manifest.patch(raw)
    open(mf, "wb").write(new)
    after = patch_manifest.summarize(patch_manifest.Axml(new))
    lost = set(before) - set(after)
    gained = set(after) - set(before)
    print(f"5. manifesto: {len(raw)} -> {len(new)} bytes (-{report['bytes_removed']})")
    print(f"   atributos removidos: {report['attrs_removed']}")
    print(f"   meta-data removidos: {report['elements_removed']}")
    print(f"   elementos: {len(before)} -> {len(after)} | perdidos={len(lost)} "
          f"novos={len(gained)}")
    if len(gained) != 1:
        raise SystemExit("sanidade: esperava apenas o <manifest> alterado, "
                         f"veio {len(gained)}")

    # ---- 6. empacota preservando a compressao original ----
    os.makedirs(BUILD, exist_ok=True)
    for p in (UNSIGNED, ALIGNED):
        if os.path.exists(p):
            os.remove(p)
    with zipfile.ZipFile(SRC) as src:
        src_types = {i.filename: i.compress_type for i in src.infolist()}
        order = [i.filename for i in src.infolist() if not i.is_dir()]

    stored, deflated, dropped = [], [], []
    # sidecars .hash dos arquivos de catalogo alterados: ficam obsoletos e
    # fariam o jogo marcar o catalogo como suspeito
    stale_sidecars = set()
    if DROP_HASH_SIDECARS:
        for fn in altered:
            sc = "assets/items/%s.hash" % fn
            if sc in order:
                stale_sidecars.add(sc)
    if EMBED_SAVE:
        sc = "assets/npcs/dummy.character.hash"
        if sc in order:
            stale_sidecars.add(sc)

    with zipfile.ZipFile(UNSIGNED, "w", zipfile.ZIP_DEFLATED, compresslevel=6,
                         allowZip64=True) as zo:
        def add(name, data, ctype):
            zi = zipfile.ZipInfo(name, date_time=(2021, 9, 5, 12, 0, 0))
            zi.compress_type = ctype
            zi.external_attr = 0o644 << 16
            zo.writestr(zi, data)

        for name in order:
            if name in DROP_ENTRIES or name in stale_sidecars:
                dropped.append(name)
                continue
            p = os.path.join(STAGE, name)
            if not os.path.exists(p):
                continue
            ctype = src_types.get(name, zipfile.ZIP_DEFLATED)
            add(name, open(p, "rb").read(), ctype)
            (stored if ctype == zipfile.ZIP_STORED else deflated).append(name)

        for root, _, files in os.walk(os.path.join(STAGE, "lib")):
            for fn in sorted(files):
                p = os.path.join(root, fn)
                name = os.path.relpath(p, STAGE)
                if name in order:
                    continue
                add(name, open(p, "rb").read(), zipfile.ZIP_STORED)
                stored.append(name)

        # save liberado ja foi gravado no STAGE (passo 3b)
    print(f"6. empacotado: {len(stored) + len(deflated)} entradas | "
          f"STORED={len(stored)} DEFLATED={len(deflated)} | "
          f"removidas={len(dropped)}")

    # ---- 7. zipalign ----
    sh([f"{BT}/zipalign", "-p", "-f", "4", UNSIGNED, ALIGNED])
    out = sh([f"{BT}/zipalign", "-c", "-p", "-v", "4", ALIGNED])
    print("7. zipalign: " + out.strip().splitlines()[-1])

    # ---- 8. apksigner (v1 + v2 + v3) ----
    if os.path.exists(FINAL):
        os.remove(FINAL)
    sh([f"{BT}/apksigner", "sign",
        "--ks", KEYSTORE, "--ks-key-alias", KS_ALIAS,
        "--ks-pass", "pass:" + KS_PASS, "--key-pass", "pass:" + KS_PASS,
        "--v1-signing-enabled", "true",
        "--v2-signing-enabled", "true",
        "--v3-signing-enabled", "true",
        "--out", FINAL, ALIGNED])
    print(f"8. assinado: {FINAL} ({os.path.getsize(FINAL)} bytes)")

    # ---- verificacao final ----
    v = sh([f"{BT}/apksigner", "verify", "--verbose", "--print-certs", FINAL])
    for line in v.splitlines():
        if any(k in line for k in ("Verified using", "Signer #1", "Verified")):
            print("   " + line.strip())
    print(f"   sha256 do APK: {sh(['sha256sum', FINAL]).split()[0]}")


if __name__ == "__main__":
    main()
