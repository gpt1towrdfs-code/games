#!/usr/bin/env bash
# Coleta do aparelho os artefatos que faltam para fechar o save do Magic Rampage.
#
#   ./collect_device.sh [pasta-de-saida]
#
# O que e pulled:
#   1. /sdcard/Android/data/com.asanteegames.magicrampage/files/
#        -> save do jogador (.character), logs internos do jogo
#   2. /sdcard/gs2dlog/   (log do motor GS2D, fora do contexto do app)
#   3. logcat (o logcat do sistema, com as mensagens de hash/verificacao)
#
# Sem adb? See o final deste arquivo: o caminho manual via gerenciador de arquivos.
set -uo pipefail

PKG=com.asanteegames.magicrampage
OUT="${1:-/home/user/rea-work/device}"
mkdir -p "$OUT"

if ! command -v adb >/dev/null 2>&1; then
  echo "!! adb nao encontrado no PATH."
  echo "   Instale o platform-tools do Android e conecte o aparelho com depuracao USB."
  echo "   Manual: veja o final deste arquivo."
  exit 2
fi

echo "== dispositivos =="
adb devices
echo
echo "== coletando =="

pull_dir() {
  local remote="$1" local="$2"
  echo "-- $remote"
  adb shell "ls -la '$remote'" 2>&1 | tee "$OUT/ls-$(basename "$remote").txt"
  adb pull "$remote" "$local" 2>&1 | tail -1
}

# 1. save + logs internos do app
pull_dir "/sdcard/Android/data/$PKG/files" "$OUT/files"

# 2. log do motor GS2D fora do contexto
pull_dir "/sdcard/gs2dlog" "$OUT/gs2dlog"

# 3. logcat do sistema
echo "-- logcat"
adb logcat -d -v time > "$OUT/logcat.txt" 2>&1
echo "   $(wc -l < "$OUT/logcat.txt") linhas -> $OUT/logcat.txt"

# 4. filtros uteis do logcat (hash, split, item, save)
grep -i -E "hash|character|descriptor|split|slot|suspicious|restricted|item|gold|coin" \
    "$OUT/logcat.txt" > "$OUT/logcat-filtrado.txt" 2>/dev/null || true
echo "   filtrado -> $OUT/logcat-filtrado.txt ($(wc -l < "$OUT/logcat-filtrado.txt") linhas)"

echo
echo "== conteudo coletado em $OUT =="
find "$OUT" -type f | head -60
echo
echo "Arquivos .character (save) encontrados:"
find "$OUT" -name "*.character" -o -name "*.sav" -o -name "*.dat" 2>/dev/null | head -20
echo
echo "== proximo passo =="
echo "Envie a pasta '$OUT' (ou ao menos os .character e os logs) para eu fechar o hash."
echo
echo "--- SEM ADB? ---"
cat <<'EOF'
No celular, abra um gerenciador de arquivos e copie para o PC:

  1. Android/data/com.asanteegames.magicrampage/files/   (todo)
  2. gs2dlog/  (na raiz do armazenamento, se existir)

Se o gerenciador nao mostrar a pasta Android/data, use um app como
"Material Files" com acesso root, ou conecte via USB com o cabo em modo PTP.
EOF
