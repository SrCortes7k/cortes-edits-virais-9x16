#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Valida (e se preciso conserta) o template antes de editar.

  - Mostra tamanho, se tem transparência e onde fica a janela do vídeo.
  - --cor-chave 00ff00 : transforma essa cor (ex.: verde puro que a IA pintou no
    meio) em transparente e salva o template pronto em --saida.
  - --redimensionar   : ajusta para 1080x1920 se a imagem veio em outro tamanho.
  - Sempre gera --previa: o template com um padrão de teste colorido na janela,
    para você ver se a janela ficou no lugar certo.

Exemplo:
  python preparar_template.py --template meu_template.png --previa previa.png
  python preparar_template.py --template gpt.png --cor-chave 00ff00 --redimensionar \
      --saida template_pronto.png --previa previa.png
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ff, janela_transparente, ler_rgba, np, run, salvar_rgba_png  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--saida", default="", help="onde salvar o template corrigido (PNG)")
    ap.add_argument("--cor-chave", default="", help="cor hex que vira transparente, ex. 00ff00")
    ap.add_argument("--tolerancia", type=int, default=60)
    ap.add_argument("--redimensionar", action="store_true")
    ap.add_argument("--previa", default="previa_template.png")
    a = ap.parse_args()

    rgba = ler_rgba(a.template).copy()
    mudou = False
    if a.redimensionar and rgba.shape[:2] != (1920, 1080):
        tmp = Path(a.previa).with_name("_redim.png")
        run([ff(), "-v", "error", "-y", "-i", a.template, "-vf",
             "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=rgba", tmp])
        rgba = ler_rgba(tmp).copy()
        tmp.unlink(missing_ok=True)
        mudou = True
    if a.cor_chave:
        c = np.array([int(a.cor_chave[i:i + 2], 16) for i in (0, 2, 4)], float)
        dist = np.sqrt(((rgba[:, :, :3].astype(float) - c) ** 2).sum(axis=2))
        rgba[dist < a.tolerancia, 3] = 0
        mudou = True

    h, w = rgba.shape[:2]
    jan = janela_transparente(rgba)
    print(f"Tamanho: {w}x{h} {'(ok)' if (w, h) == (1080, 1920) else '(recomendado 1080x1920; use --redimensionar)'}")
    if jan:
        x, y, jw, jh = jan
        print(f"Janela transparente: x={x} y={y} largura={jw} altura={jh}")
        if jw < 600 or jh < 600:
            print("AVISO: janela pequena; o vídeo vai ficar pequeno no Reels.")
        semi = ((rgba[:, :, 3] > 10) & (rgba[:, :, 3] < 245)).mean()
        if semi > 0.02:
            print("AVISO: muitos pixels semitransparentes; confira se o meio está 100% transparente.")
    else:
        print("Sem área transparente. Se a IA pintou o meio de uma cor lisa, use --cor-chave.")
        print("Se o meio for um xadrez cinza/branco 'falso', a imagem NÃO é transparente de verdade:")
        print("apague o meio num editor (Photopea/Canva/remove.bg) e exporte PNG.")

    if mudou:
        if not a.saida:
            sys.exit("Informe --saida para salvar o template corrigido.")
        salvar_rgba_png(rgba, a.saida)
        print(f"Template salvo: {a.saida}")

    # prévia: padrão de teste atrás do template
    base = np.zeros((h, w, 4), np.uint8)
    base[:, :, 3] = 255
    if jan:
        x, y, jw, jh = jan
        yy, xx = np.mgrid[0:jh, 0:jw]
        base[y:y + jh, x:x + jw, 0] = (xx * 255 // max(1, jw)).astype(np.uint8)
        base[y:y + jh, x:x + jw, 1] = (yy * 255 // max(1, jh)).astype(np.uint8)
        base[y:y + jh, x:x + jw, 2] = 160
    alfa = rgba[:, :, 3:4].astype(float) / 255
    comp = (rgba[:, :, :3] * alfa + base[:, :, :3] * (1 - alfa)).astype(np.uint8)
    out = np.dstack([comp, np.full((h, w), 255, np.uint8)])
    salvar_rgba_png(out, a.previa)
    print(f"Prévia: {a.previa} (o colorido mostra onde o vídeo vai aparecer)")


if __name__ == "__main__":
    main()
