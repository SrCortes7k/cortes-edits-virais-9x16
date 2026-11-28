#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mede em que linha cortar o cabeçalho do topo de UM vídeo.

Gera uma imagem com a parte de cima do vídeo (--fracao da altura) em vários
momentos lado a lado, com grade: linha vermelha fina a cada 50 px e amarela
grossa a cada 100 px (pixels do vídeo original). Também lista as faixas
horizontais "vazias" (cor lisa em todos os momentos): o corte costuma ficar
numa faixa vazia logo ABAIXO do cabeçalho e ACIMA da legenda.

Exemplo: python grade_topo.py --video "videos/video_abc.mp4" --saida grade_abc.png
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ff, np, probe, run  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--momentos", default="0.1,0.3,0.6,0.9")
    ap.add_argument("--fracao", type=float, default=0.45)
    a = ap.parse_args()

    w, h, d = probe(a.video)
    momentos = [float(m) for m in a.momentos.split(",")]
    alt = int(h * a.fracao) // 2 * 2
    grade = (f"crop={w}:{alt}:0:0,drawgrid=w={w}:h=50:t=1:color=red@0.9,"
             f"drawgrid=w={w}:h=100:t=3:color=yellow@0.9")
    entradas, rotulos = [], []
    for i, m in enumerate(momentos):
        entradas += ["-ss", f"{d * m:.2f}", "-i", a.video]
        rotulos.append(f"[{i}:v]{grade},setpts=PTS-STARTPTS[g{i}]")
    pilha = "".join(f"[g{i}]" for i in range(len(momentos)))
    fc = ";".join(rotulos) + (f";{pilha}hstack=inputs={len(momentos)}[o]" if len(momentos) > 1 else "")
    saida_lbl = "[o]" if len(momentos) > 1 else "[g0]"
    r = run([ff(), "-v", "error", "-y", *entradas, "-filter_complex", fc, "-map", saida_lbl,
             "-frames:v", "1", a.saida])
    if r.returncode:
        sys.exit("ERRO: " + r.stderr.decode(errors="replace")[-400:])

    # faixas vazias: linhas com cor quase lisa em todos os momentos
    desvio = np.zeros(alt)
    for m in momentos:
        raw = run([ff(), "-v", "error", "-ss", f"{d * m:.2f}", "-i", a.video, "-frames:v", "1",
                   "-vf", f"crop={w}:{alt}:0:0,format=gray", "-f", "rawvideo", "-"]).stdout
        if len(raw) >= w * alt:
            img = np.frombuffer(raw, np.uint8)[: w * alt].reshape(alt, w).astype(float)
            desvio = np.maximum(desvio, img.std(axis=1))
    vazias, ini = [], None
    for y in range(alt + 1):
        liso = y < alt and desvio[y] < 6
        if liso and ini is None:
            ini = y
        elif not liso and ini is not None:
            if y - ini >= 6:
                vazias.append((ini, y))
            ini = None
    print(f"Imagem: {a.saida} | vídeo {w}x{h} | mostrando linhas 0-{alt} | momentos {momentos}")
    print("Grade: vermelha a cada 50 px, amarela a cada 100 px.")
    print("Faixas vazias (início-fim): " + (", ".join(f"{s}-{e}" for s, e in vazias) or "nenhuma"))
    print("Escolha a linha logo abaixo do cabeçalho e acima da legenda; use --tops id=LINHA no render.")


if __name__ == "__main__":
    main()
