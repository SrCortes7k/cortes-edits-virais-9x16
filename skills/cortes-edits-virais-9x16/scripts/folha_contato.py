#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera folhas de contato (miniaturas lado a lado) para revisar muitos vídeos rápido.

Cada folha tem --por-folha vídeos (colunas) e uma linha por momento de --momentos
(fração da duração). Ex.: --momentos 0.1,0.5,0.9 mostra início, meio e fim --
útil porque um cabeçalho pode aparecer só em parte do vídeo.
Escreve indice.txt: "folha_001.png  coluna 3  video_xxx.mp4".

Não usa drawtext (no Windows ele pode travar com erro de Fontconfig) e numera as
miniaturas sem buracos (o ffmpeg para a sequência no primeiro número faltando).

Exemplo: python folha_contato.py --entrada "videos" --saida folhas --pular 150 --limite 100
"""
import argparse
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ff, listar_videos, probe, run  # noqa: E402


def miniatura(v, frac, destino, lw, lh):
    _, _, d = probe(v) if v else (0, 0, 0)
    vf = (f"scale={lw}:{lh}:force_original_aspect_ratio=decrease,"
          f"pad={lw}:{lh}:(ow-iw)/2:(oh-ih)/2:black")
    if v:
        for t in (d * frac, 0):
            run([ff(), "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1", "-vf", vf, destino])
            if Path(destino).exists():
                return
    run([ff(), "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s={lw}x{lh}",
         "-frames:v", "1", destino])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--pular", type=int, default=0)
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--so", default="")
    ap.add_argument("--por-folha", type=int, default=10)
    ap.add_argument("--momentos", default="0.3")
    ap.add_argument("--largura", type=int, default=216)
    ap.add_argument("--altura", type=int, default=384)
    a = ap.parse_args()

    vids = listar_videos(a.entrada, a.pular, a.limite or None, a.so or None)
    momentos = [float(m) for m in a.momentos.split(",")]
    a.por_folha = max(1, min(a.por_folha, len(vids)))
    out = Path(a.saida)
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="folhas_"))
    indice = []
    try:
        for s in range(0, len(vids), a.por_folha):
            grupo = vids[s:s + a.por_folha]
            grupo += [None] * (a.por_folha - len(grupo))
            nome = f"folha_{s // a.por_folha + 1:03d}.png"
            for f in tmp.glob("*.png"):
                f.unlink()
            tarefas = []
            k = 0
            for m in momentos:
                for v in grupo:
                    k += 1
                    tarefas.append((v, m, tmp / f"{k:03d}.png"))
            with ThreadPoolExecutor(4) as ex:
                list(ex.map(lambda t: miniatura(t[0], t[1], t[2], a.largura, a.altura), tarefas))
            run([ff(), "-v", "error", "-y", "-start_number", "1", "-i", tmp / "%03d.png",
                 "-vf", f"tile={a.por_folha}x{len(momentos)}", "-frames:v", "1", out / nome])
            for c, v in enumerate(grupo, 1):
                if v:
                    indice.append(f"{nome}  coluna {c:2d}  {v.name}")
            print(f"{nome} ({sum(1 for v in grupo if v)} vídeos)", flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    (out / "indice.txt").write_text("\n".join(indice) + "\n", encoding="utf-8")
    print(f"Pronto: {out} (linhas = momentos {momentos}; veja indice.txt)")


if __name__ == "__main__":
    main()
