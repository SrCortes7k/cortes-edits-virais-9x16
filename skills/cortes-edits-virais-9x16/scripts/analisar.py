#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Analisa a pasta de origem ANTES de editar.

Lista cada vídeo com tamanho, duração, quadros e fps, e marca:
  QUASE_PARADO -> poucos quadros (ex.: 8 quadros em 14 s). Fica feio postado;
                  pergunte ao usuário se quer pular/excluir.
  HORIZONTAL   -> vídeo 16:9 ou mais largo. Pergunte se segue o fluxo normal
                  ou vai para uma pasta separada.
Salva um CSV em --csv (opcional).

Exemplo: python analisar.py --entrada "videos" --csv analise.csv
"""
import argparse
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import contar_quadros, listar_videos, probe  # noqa: E402


def info(v):
    w, h, d = probe(v)
    n = contar_quadros(v)
    fps = n / d if d > 0 and n > 0 else 0.0
    flags = []
    if 0 <= n <= 15 or (d > 2 and fps < 3):
        flags.append("QUASE_PARADO")
    if h and w > h * 1.2:
        flags.append("HORIZONTAL")
    if n < 0 or w == 0:
        flags.append("ILEGIVEL")
    return {"arquivo": v.name, "largura": w, "altura": h, "duracao": round(d, 1),
            "quadros": n, "fps": round(fps, 2), "alertas": " ".join(flags)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True)
    ap.add_argument("--pular", type=int, default=0)
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--csv", default="")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    vids = listar_videos(a.entrada, a.pular, a.limite or None)
    with ThreadPoolExecutor(a.workers) as ex:
        linhas = list(ex.map(info, vids))
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=list(linhas[0].keys()) if linhas else ["arquivo"])
            wr.writeheader()
            wr.writerows(linhas)
    alert = [l for l in linhas if l["alertas"]]
    print(f"{len(linhas)} vídeos analisados, {len(alert)} com alerta.")
    for l in alert:
        print(f"  {l['alertas']:<24} {l['arquivo']}  {l['largura']}x{l['altura']}  "
              f"{l['quadros']} quadros em {l['duracao']} s")


if __name__ == "__main__":
    main()
