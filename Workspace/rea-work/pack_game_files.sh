#!/usr/bin/env bash
# Monta o zip com todos os arquivos do jogo Magic Rampage.
#   base/   -> conteudo do APK base (assets, res, classes*.dex, META-INF, resources.arsc, AndroidManifest.xml)
#   splits/ -> conteudo de cada config.*.apk (libs nativas + overlays de idioma/densidade)
set -euo pipefail

WORK=/home/user/rea-work
STAGE=$WORK/mr-files
XAPK=$WORK/mr-latest.xapk

rm -rf "$STAGE"
mkdir -p "$STAGE/base" "$STAGE/splits"

echo "==> extraindo APK base"
python3 - "$XAPK" "$STAGE" <<'PY'
import zipfile, sys, os
xapk, stage = sys.argv[1], sys.argv[2]
z = zipfile.ZipFile(xapk)

def safe_extract(zf, member, dest):
    # protege contra path traversal
    name = os.path.normpath(member)
    if name.startswith('..') or os.path.isabs(name):
        raise RuntimeError(f'caminho inseguro: {member}')
    target = os.path.join(dest, name)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with zf.open(member) as src, open(target, 'wb') as dst:
        dst.write(src.read())

with open(os.path.join(stage, 'base', 'com.asanteegames.magicrampage.apk'), 'wb') as fh:
    fh.write(z.read('com.asanteegames.magicrampage.apk'))

apk = zipfile.ZipFile(os.path.join(stage, 'base', 'com.asanteegames.magicrampage.apk'))
for m in apk.namelist():
    if m.endswith('/'):
        continue
    safe_extract(apk, m, os.path.join(stage, 'base'))
apk.close()
print('   base:', sum(len(f) for _, _, f in os.walk(os.path.join(stage, 'base'))), 'arquivos')

for m in z.namelist():
    if not m.startswith('config.') or not m.endswith('.apk'):
        continue
    name = m[len('config.'):-len('.apk')]
    dest = os.path.join(stage, 'splits', name)
    os.makedirs(dest, exist_ok=True)
    tmp = os.path.join(stage, 'splits', name + '.apk')
    with open(tmp, 'wb') as fh:
        fh.write(z.read(m))
    inner = zipfile.ZipFile(tmp)
    for im in inner.namelist():
        if im.endswith('/'):
            continue
        safe_extract(inner, im, dest)
    inner.close()
    os.remove(tmp)
print('   splits:', sorted(os.listdir(os.path.join(stage, 'splits'))))
PY

echo "==> hashes"
APK_SHA=$(sha256sum "$STAGE/base/com.asanteegames.magicrampage.apk" | cut -d' ' -f1)
XAPK_SHA=$(sha256sum "$XAPK" | cut -d' ' -f1)

cat > "$STAGE/MANIFEST.txt" <<EOF
Magic Rampage (com.asanteegames.magicrampage) — 8.2.7 (versionCode 1296)
Pacote de arquivos do jogo, extraido e empacotado pela REA 7.2.0 (analise estatica; o jogo nunca foi executado).

ORIGEM
  APK base ....... APKPure (d.apkpure.com -> data.winudf.com), XAPK de 168.534.581 bytes
  sha256 do XAPK . $XAPK_SHA
  sha256 do APK .. $APK_SHA
  Tamanho do APK . $(stat -c%s "$STAGE/base/com.asanteegames.magicrampage.apk") bytes
  Sem expansao .obb — os dados do jogo estao em assets/ dentro do APK base.

ESTRUTURA
  base/                       conteudo integral do APK base:
                                 AndroidManifest.xml, classes.dex (+ classes2/3.dex),
                                 resources.arsc, res/, assets/, META-INF/ (assinatura v2+v3)
  base/com.asanteegames.magicrampage.apk   o APK original, intacto
  splits/armeabi-v7a/         libs nativas do motor (libmachine.so, libfmod.so,
                                 libcrypto.so, libssl.so, Crashlytics, libc++_shared.so)
  splits/<idioma>/            overlays de recursos por idioma (ar de es fr hi in it ja ko
                                 my pt ru th tr vi zh, en) e por densidade (hdpi)

REASSEMBLAR PARA INSTALACAO
  zip -r app.apk base/*  (ignorando o proprio .apk dentro de base/)
  o jogo precisa do split armeabi-v7a instalado junto; os demais splits sao opcionais.

ASSINATURA (identificada pela REA; a cadeia nao foi validada contra as raizes do sistema)
  CN=Andre Santee, O=ASANTEE GAMES, L=Campo Grande, MS, BR   RSA  serial 4F255562
  fingerprint sha256: 8b7611c931947975143bd8dda8d36b804938faad309e7e4001e5822933516264
  esquemas: v2, v3

MOTOR
  GameSalad 2D (GS2D) sob a marca Asantee — ponte JNI net.asantee.gs2d.GS2DJNI
EOF

echo "==> compactando"
cd "$STAGE/.."
rm -f "$WORK/magic-rampage-8.2.7-arquivos-do-jogo.zip"
zip -r -1 -q "$WORK/magic-rampage-8.2.7-arquivos-do-jogo.zip" mr-files
echo "==> pronto"
ls -la "$WORK/magic-rampage-8.2.7-arquivos-do-jogo.zip"
