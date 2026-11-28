#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Confere se as ferramentas da skill estão instaladas. Sai com 0 se tudo ok.

--hook : modo do hook de início de sessão do plugin. Fica calado se estiver tudo
         certo e sempre sai com 0 (nunca atrapalha a abertura do Claude).
Não importa numpy no topo de propósito: precisa rodar mesmo quando falta algo.
"""
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HOOK = "--hook" in sys.argv
out = (lambda *a, **k: None) if HOOK else print

falta = []
out(f"Python: {sys.version.split()[0]} ({sys.executable})")
if sys.version_info < (3, 8):
    falta.append("Python 3.8 ou mais novo")

for nome in ("ffmpeg", "ffprobe"):
    p = shutil.which(nome)
    out(f"{nome}: {p or 'NÃO ENCONTRADO'}")
    if not p:
        falta.append(nome)

if shutil.which("ffmpeg"):
    enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True).stdout.decode(errors="replace")
    ok = "libx264" in enc
    out(f"libx264: {'ok' if ok else 'NÃO DISPONÍVEL'}")
    if not ok:
        falta.append("ffmpeg com libx264 (use uma build completa, ex. Gyan.FFmpeg no Windows)")

try:
    import numpy
    out(f"numpy: {numpy.__version__}")
except ImportError:
    out("numpy: NÃO INSTALADO")
    falta.append("numpy")

if HOOK:
    if falta:
        print("[Cortês edits virais 9x16] Ferramentas faltando: " + ", ".join(falta) +
              ". Na primeira vez que a skill for usada, rode o instalador do passo 0 do SKILL.md.")
    sys.exit(0)

if falta:
    print("FALTANDO: " + ", ".join(falta))
    print("Rode o instalador: scripts/instalar_windows.ps1 (Windows) ou scripts/instalar_mac_linux.sh")
    sys.exit(1)
print("Tudo pronto.")
