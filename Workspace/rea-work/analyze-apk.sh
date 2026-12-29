#!/usr/bin/env bash
# Bateria padrão de análise REA sobre um APK Android.
#
#   ./analyze-apk.sh <caminho.apk> [pasta-de-saida]
#
# Produz, sem nunca executar o APK:
#   package-evidence.json  Evidence completo do manifesto (jadx)
#   package.json           resumo do manifesto (package, versoes, permissoes, componentes)
#   signature.json         esquemas de assinatura e cadeia de certificados
#   libs/                  libs nativas extraidas do APK
#   native/                analise Ghidra de cada .so (overview)
#   REPORT.md              resumo legivel
set -uo pipefail

APK="${1:?uso: analyze-apk.sh <caminho.apk> [pasta-de-saida]}"
APK="$(readlink -f "$APK")"
OUT="${2:-/home/user/rea-work/out-$(basename "$APK" .apk)}"
REA=/home/user/rea-work/rea.sh
mkdir -p "$OUT/libs" "$OUT/native"
rm -f "$OUT/package-evidence.json"
cd "$OUT"

echo "[1/4] manifesto + componentes (jadx)"
"$REA" inspect-android-package "$APK" --detail summary --json --evidence_output "$OUT/package-evidence.json" \
  > "$OUT/package.json" 2> "$OUT/package.err"

echo "[2/4] assinatura"
"$REA" inspect-apk-signature "$APK" --json > "$OUT/signature.json" 2>/dev/null || echo "  (falhou)"

echo "[3/4] libs nativas"
python3 - "$APK" "$OUT" <<'PY'
import zipfile, sys, os
apk, out = sys.argv[1], sys.argv[2]
z = zipfile.ZipFile(apk)
found = []
for n in z.namelist():
    if n.endswith('.so'):
        dest = os.path.join(out, 'libs', n.replace('/', '__'))
        with open(dest, 'wb') as fh:
            fh.write(z.read(n))
        found.append((n, dest))
for n, _ in found:
    print(' ', n)
if not found:
    print('  (nenhuma)')
PY

echo "[4/4] Ghidra sobre cada .so"
for so in "$OUT"/libs/*.so; do
  [ -e "$so" ] || continue
  base="$(basename "$so")"
  echo "  -> $base"
  "$REA" analyze "$so" --json > "$OUT/native/$base.json" 2> "$OUT/native/$base.err" \
    || echo "     (falhou: ver $OUT/native/$base.err)"
done

python3 /home/user/rea-work/make_report.py "$OUT" >/dev/null && echo "relatorio: $OUT/REPORT.md"
echo "saida em: $OUT"
