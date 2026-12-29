#!/usr/bin/env bash
# Instala as engines que a REA precisa para decompilacao nativa:
#   - JDK 25 (Temurin)  -> /home/user/.local/rea-tools/jdk-25
#   - Ghidra 12.2       -> /home/user/.local/rea-tools/ghidra_12.2_PUBLIC
# Tudo local, sem sudo. Re-executavel: pula o que ja esta instalado.
set -euo pipefail

ROOT=/home/user/.local/rea-tools
mkdir -p "$ROOT"
cd "$ROOT"

# ---------- JDK 25 (Temurin) ----------
if [ ! -x "$ROOT/jdk-25/bin/java" ]; then
  echo "==> baixando JDK 25 (Temurin)"
  curl -fsSL -o jdk25.tar.gz \
    "https://api.adoptium.net/v3/binary/latest/25/ga/linux/x64/jdk/hotspot/normal/eclipse"
  mkdir -p jdk-25 && tar -xzf jdk25.tar.gz -C jdk-25 --strip-components=1 && rm jdk25.tar.gz
else
  echo "==> JDK 25 ja instalado"
fi

# ---------- Ghidra 12.2 ----------
if [ ! -d "$ROOT/ghidra_12.2_PUBLIC" ]; then
  echo "==> baixando Ghidra 12.2 (569 MB)"
  curl -fL -o ghidra.zip \
    "https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.2_build/ghidra_12.2_PUBLIC_20261016.zip"
  unzip -q ghidra.zip && rm ghidra.zip
else
  echo "==> Ghidra ja instalado"
fi

export JAVA_HOME="$ROOT/jdk-25"
export PATH="$JAVA_HOME/bin:$PATH"
export GHIDRA_INSTALL_DIR="$ROOT/ghidra_12.2_PUBLIC"

echo "==> verificando"
java -version 2>&1 | head -2
ls "$GHIDRA_INSTALL_DIR" | head -5
echo "GHIDRA_INSTALL_DIR=$GHIDRA_INSTALL_DIR"
echo "JAVA_HOME=$JAVA_HOME"
