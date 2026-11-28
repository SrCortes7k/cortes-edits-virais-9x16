#!/usr/bin/env bash
# Cortês edits virais 9x16 - instalador de ferramentas para macOS e Linux.
# Instala só o que estiver faltando: Python 3, FFmpeg e numpy. Pode rodar várias vezes.
#
#   bash instalar_mac_linux.sh
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
tem() { command -v "$1" >/dev/null 2>&1; }
SUDO=""; [ "$(id -u)" -ne 0 ] && tem sudo && SUDO="sudo"

if [ "$(uname)" = "Darwin" ]; then
  if ! tem brew; then
    echo "Homebrew não encontrado. Instale em https://brew.sh e rode de novo."; exit 1
  fi
  tem python3 || brew install python
  { tem ffmpeg && tem ffprobe; } || brew install ffmpeg
  python3 -c "import numpy" 2>/dev/null || python3 -m pip install --user --upgrade numpy \
    || python3 -m pip install --user --break-system-packages numpy
else
  if tem apt-get; then
    PKGS=""
    tem python3 || PKGS="$PKGS python3"
    { tem ffmpeg && tem ffprobe; } || PKGS="$PKGS ffmpeg"
    python3 -c "import numpy" 2>/dev/null || PKGS="$PKGS python3-numpy"
    [ -n "$PKGS" ] && $SUDO apt-get update && $SUDO apt-get install -y $PKGS
  elif tem dnf; then
    $SUDO dnf install -y python3 python3-numpy ffmpeg || echo "No Fedora o ffmpeg completo vem do RPM Fusion (rpmfusion.org)."
  elif tem pacman; then
    $SUDO pacman -S --needed --noconfirm python python-numpy ffmpeg
  else
    echo "Gerenciador de pacotes não reconhecido. Instale python3, ffmpeg e numpy manualmente."; exit 1
  fi
fi

python3 "$DIR/checar_ferramentas.py"
