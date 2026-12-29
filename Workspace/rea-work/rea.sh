#!/usr/bin/env bash
# Wrapper para a REA (Reverse Engineer Anything) neste sandbox.
#
# Ambientes fixados aqui:
#   Node 24.24.0  -> REA exige >=22.23.4 (o Node do sandbox e' v20)
#   JDK 25 + Ghidra 12.2 -> provider de decompilacao nativa (headless)
#   XDG_CONFIG_HOME -> o ~/.config do sandbox e' um arquivo, nao um diretorio
#
# Uso: ./rea.sh <comando rea> [args...]
#      ./rea.sh doctor
#      ./rea.sh decompile /caminho/app.apk --procedure <nome> --json
set -euo pipefail

TOOLS=/home/user/.local/rea-tools
export PATH="/home/user/.local/rea-tools/node24/bin:$TOOLS/jdk-25/bin:$PATH"
export JAVA_HOME="$TOOLS/jdk-25"
export GHIDRA_INSTALL_DIR="$TOOLS/ghidra_12.2_PUBLIC"
export REA_JADX_MCP_JAR="$TOOLS/jadx-headless-mcp-0.8.0-all.jar"
export XDG_CONFIG_HOME="/home/user/rea-config"

exec /home/user/tools/rea/node_modules/.bin/rea "$@"
