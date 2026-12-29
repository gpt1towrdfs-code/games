#!/usr/bin/env bash
# Publica a pasta Workspace no repositorio e cria o release com os APKs.
#
# Uso:
#   GH_TOKEN=ghp_xxx ./publish_github.sh [repo] [tag]
#
# Padroes:
#   repo = gpt1towrdfs-code/arena-ia
#   tag  = v8.2.7-mod-fix
#
# Requisitos: git, curl, python3 e um token com escopo 'repo'.
set -euo pipefail

REPO="${1:-gpt1towrdfs-code/arena-ia}"
TAG="${2:-v8.2.7-mod-fix}"
WORK="${WORK:-/home/user/Workspace/rea-work}"
SRC="${SRC:-/home/user/Workspace}"
DEST="${DEST:-/home/user/gitws}"
TOKEN="${GH_TOKEN:-${GITHUB_TOKEN:-}}"

if [[ -z "$TOKEN" ]]; then
  echo "ERRO: defina GH_TOKEN (ou GITHUB_TOKEN) com um PAT que tenha escopo 'repo'." >&2
  exit 1
fi

API="https://api.github.com/repos/${REPO}"
AUTH=(-H "Authorization: Bearer ${TOKEN}" -H "Accept: application/vnd.github+json")
jq_py() { python3 -c "import json,sys;d=json.load(sys.stdin);print($1)"; }

# ---------- 1. clone ----------
rm -rf "$DEST"
mkdir -p "$DEST"
echo ">> clonando $REPO"
git clone --quiet "https://x-access-token:${TOKEN}@github.com/${REPO}.git" "$DEST"
git -C "$DEST" config user.name  "arena-ia bot"
git -C "$DEST" config user.email "bot@users.noreply.github.com"

# ---------- 2. pasta Workspace (sem blobs > 100 MB: o GitHub recusa no git) ----------
echo ">> montando a pasta Workspace/"
mkdir -p "$DEST/Workspace"
cd "$SRC"
tar cf - \
  --exclude='rea.zip' \
  --exclude='rea-work/stage' \
  --exclude='rea-work/build' \
  --exclude='rea-work/split' \
  --exclude='rea-work/*.apk' \
  --exclude='rea-work/*.idsig' \
  --exclude='rea-work/*.zip' \
  --exclude='rea-work/probe/assets__game_*.bin' \
  --exclude='rea-work/__pycache__' \
  --exclude='*.pyc' \
  rea-config tools uploads cdn_test.bin rea-work | tar xf - -C "$DEST/Workspace"

echo ">> $(find "$DEST/Workspace" -type f | wc -l) arquivos, $(du -sh "$DEST/Workspace" | cut -f1)"

git -C "$DEST" add -A Workspace
if git -C "$DEST" diff --cached --quiet; then
  echo ">> nada a commitar"
else
  git -C "$DEST" commit -q -m "Magic Rampage 8.2.7: corrige 'Invalid dummy file' + saves/APKs de teste"
  git -C "$DEST" push --quiet origin HEAD
  echo ">> push para origin/main OK"
fi

# ---------- 3. tag ----------
BRANCH=$(curl -sf "${AUTH[@]}" "${API}" | jq_py "d['default_branch']")
SHA=$(curl -sf "${AUTH[@]}" "${API}/git/ref/heads/${BRANCH}" | jq_py "d['object']['sha']")
if ! curl -sf "${AUTH[@]}" "${API}/git/ref/tags/${TAG}" >/dev/null; then
  echo ">> criando a tag ${TAG} (em ${BRANCH})"
  curl -sf "${AUTH[@]}" "${AUTH[@]}" -X POST "${API}/git/refs" \
    -d "{\"ref\":\"refs/tags/${TAG}\",\"sha\":\"${SHA}\"}" >/dev/null
else
  echo ">> a tag ${TAG} ja existe"
fi

# ---------- 4. release ----------
BODY=$(cat <<'EOS'
Magic Rampage 8.2.7 — correção de **"Invalid dummy file. Please contact support."**

**Causa raiz:** o build anterior (`44af4399…`) substituiu `assets/npcs/dummy.character`
— o template de personagem novo que o jogo valida — por um save de jogador diferente,
sem o bloco `id`, com `name = Slot 1` e com newline após `EOF____`. O motor
rejeita o template e bloqueia todo slot novo.

**Builds anexados**

| Arquivo | Conteúdo | SHA-256 |
|---|---|---|
| `magic-rampage-8.2.7-mod.apk` | **Build A** — igual byte a byte ao `mod-v4` do upstream: dummy pristine + sidecar intacto, catálogo zerado. **Corrige o erro.** | `01f11f0462a096b82e8c3e3a0b12bf9eae7e561c35b6b40fb6f01ad782261d36` |
| `magic-rampage-8.2.7-mod-v5-maxed.apk` | **Build C** — personagem maxed (9999 gold/coins, 3 equipados, 30 na bag) com bloco `id` restaurado + `SKIP_ALL_TESTS`. | `eadef9626a0391fe98682b86c24e6703498948d34864e7d7dc6913de55363ef8` |
| `magic-rampage-8.2.7-mod-v6-upstream-save.apk` | **Build D** — o save exatamente como o upstream publishou, só com `SKIP_ALL_TESTS` a mais (isola a causa). | `c71322ac4cdcee50d434cbecb5b7ecf739d26b1af2fd89d3ab0b9d52faf22e7a` |
| `magic-rampage-8.2.7-mod-v2.apk` | **Build B** — personagem maxed com `id`, sem `SKIP_ALL_TESTS` (isola o papel da flag). | `9339ce4add8f11b1c099756680557cb7e43f0be5c1ffd4a7e2ec79f10f97a3d5` |

Todos: assinatura v1+v2+v3, `zipalign -p 4`, **20/20 checks** (`verify_install.py`).

**Como testar:** instale o Build A primeiro (limpe os dados do app antes) e confirme
que o erro sumiu; depois instale o Build C e crie um personagem novo.

Análise completa, evidências do bytecode e matriz de verificação: **`Workspace/rea-work/RELATORIO-FIX.md`**.
EOS
)

REL_JSON=$(curl -sf "${AUTH[@]}" "${API}/releases/tags/${TAG}" || true)
if [[ -z "$REL_JSON" ]]; then
  echo ">> criando o release ${TAG}"
  python3 - "$BODY" <<'PY' > /tmp/rel_body.json
import json,sys
print(json.dumps({"tag_name":sys.argv[2],"name":"Magic Rampage 8.2.7 — mod corrigido (Invalid dummy file)","body":sys.argv[1],"prerelease":False}))
PY
  REL_JSON=$(curl -sf "${AUTH[@]}" -X POST "${API}/releases" \
    -H "Content-Type: application/json" "${AUTH[@]}" --data-binary @/tmp/rel_body.json)
else
  echo ">> o release ${TAG} ja existe"
fi
REL_ID=$(printf '%s' "$REL_JSON" | jq_py "d['id']")
REL_URL=$(printf '%s' "$REL_JSON" | jq_py "d['html_url']")
echo ">> release id=${REL_ID}"

# ---------- 5. assets ----------
upload() {
  local f="$1" base existing id url
  base="$(basename "$f")"
  existing=$(curl -sf "${AUTH[@]}" "${API}/releases/${REL_ID}/assets" \
    | python3 -c "import json,sys;print(next((a['id'] for a in json.load(sys.stdin) if a['name']=='$base'),''))")
  if [[ -n "$existing" ]]; then
    echo "   ~ ${base} (ja existe, id ${existing}) — apagando para reenviar"
    curl -sf -X DELETE "${AUTH[@]}" "${API}/releases/assets/${existing}" >/dev/null || true
  fi
  echo "   + ${base} ($(du -h "$f" | cut -f1))"
  curl -sf -X POST "${AUTH[@]}" -H "Content-Type: application/octet-stream" \
    --data-binary "@${f}" \
    "${API}/releases/${REL_ID}/assets?name=${base}" \
    | jq_py "'   ok id=%s size=%s' % (d['id'], d['size'])" || echo "   ! falhou $base"
}

echo ">> enviando os assets do release ${TAG}"
for f in \
  "$WORK/magic-rampage-8.2.7-mod.apk" \
  "$WORK/magic-rampage-8.2.7-mod-v5-maxed.apk" \
  "$WORK/magic-rampage-8.2.7-mod-v6-upstream-save.apk" \
  "$WORK/magic-rampage-8.2.7-mod-v2.apk" \
  "$WORK/magic-rampage-save-maxed-v2.character" \
  "$WORK/magic-rampage-save-maxed-upstream-v3.character" \
  "$WORK/RELATORIO-FIX.md" ; do
  [[ -f "$f" ]] && upload "$f"
done

echo
echo ">> SHA-256 dos artefatos:"
( cd "$WORK" && sha256sum \
    magic-rampage-8.2.7-mod.apk \
    magic-rampage-8.2.7-mod-v2.apk \
    magic-rampage-8.2.7-mod-v5-maxed.apk \
    magic-rampage-8.2.7-mod-v6-upstream-save.apk 2>/dev/null ) || true

echo
echo ">> pronto: ${REL_URL}"
