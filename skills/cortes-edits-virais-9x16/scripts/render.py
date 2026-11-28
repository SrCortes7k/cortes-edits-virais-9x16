#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cortês edits virais 9x16 -- renderiza vídeos dentro do template.

Para cada vídeo:
  1. copia sem metadados (stream copy) para uma pasta temporária;
  2. acha a caixa de conteúdo (tira só as barras pretas vazias);
  3. opcional: desce o topo do corte (--tops) para tirar cabeçalho de outra página;
  4. encaixa o vídeo INTEIRO na janela do template (sem cortar nada) e preenche
     as sobras com uma cópia borrada e levemente escurecida do próprio vídeo;
  5. aplica o template (por cima, se o meio for transparente; por baixo, se não);
  6. codifica H.264/AAC 30 fps e remove metadados de novo no arquivo final.

A pasta de origem nunca é alterada. A saída usa o mesmo nome do arquivo original.

Exemplo:
  python render.py --template template.png --entrada "videos" --saida "editados_lote1" \
      --limite 50 --tops "02866c=125,09eea2=155"
"""
import argparse
import os
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (caixa_conteudo, ff, janela_transparente, ler_rgba, listar_videos,  # noqa: E402
                    parse_tops, run, top_para)

BITEXACT = ["-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact",
            "-flags:v", "+bitexact", "-flags:a", "+bitexact"]


def filtro(caixa, janela, tam_tpl, por_cima, escurecer):
    x, y, w, h = caixa
    jx, jy, jw, jh = janela
    tw, th = tam_tpl
    raio = max(2, min(20, min(jw, jh) // 54))
    quadrado = (
        f"[0:v]crop={w}:{h}:{x}:{y},split=2[a][b];"
        f"[a]scale={jw}:{jh}:force_original_aspect_ratio=increase,crop={jw}:{jh},"
        f"boxblur={raio}:2,eq=brightness=-{escurecer}[bg];"
        f"[b]scale={jw}:{jh}:force_original_aspect_ratio=decrease:force_divisible_by=2[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[sq];"
    )
    if por_cima:
        return quadrado + (
            f"color=c=black:s={tw}x{th}:r=30[base];"
            f"[base][sq]overlay={jx}:{jy}:shortest=1[v1];"
            f"[1:v]format=rgba[tp];"
            f"[v1][tp]overlay=0:0:shortest=1,format=yuv420p[out]"
        )
    return quadrado + f"[1:v][sq]overlay={jx}:{jy}:shortest=1,format=yuv420p[out]"


def render_um(v, a, ctx, tmp):
    dest = Path(a.saida) / (v.stem + ".mp4")
    if dest.exists() and not a.sobrescrever:
        return "PULADO", f"PULADO {v.name} (já existe na saída)"
    limpo = tmp / ("limpo_" + v.name)
    enc = tmp / ("enc_" + v.stem + ".mp4")
    try:
        r = run([ff(), "-v", "error", "-y", "-i", v, "-map", "0", "-c", "copy",
                 "-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact", limpo])
        if r.returncode:
            return "FALHA", f"FALHA {v.name} (remover metadados): {r.stderr.decode(errors='replace')[-300:]}"
        x, y, w, h = caixa_conteudo(limpo)
        top = top_para(v, ctx["tops"])
        if top and top > y:
            h -= top - y
            y = top
            h -= h % 2
        if w < 16 or h < 16:
            return "FALHA", f"FALHA {v.name} (área útil pequena demais: {w}x{h}; confira o --tops)"
        fc = filtro((x, y, w, h), ctx["janela"], ctx["tam"], ctx["por_cima"], a.escurecer)
        r = run([ff(), "-v", "error", "-y", "-i", limpo, "-framerate", "30", "-loop", "1",
                 "-i", a.template, "-filter_complex", fc, "-map", "[out]", "-map", "0:a?",
                 "-c:v", "libx264", "-crf", str(a.crf), "-preset", "medium",
                 "-x264-params", "no-info=1", "-r", "30", "-c:a", "aac", "-b:a", "160k",
                 *BITEXACT, enc])
        if r.returncode or not enc.exists():
            return "FALHA", f"FALHA {v.name} (codificar): {r.stderr.decode(errors='replace')[-300:]}"
        r = run([ff(), "-v", "error", "-y", "-i", enc, "-map", "0", "-c", "copy",
                 *BITEXACT, "-movflags", "+faststart", dest])
        if r.returncode:
            return "FALHA", f"FALHA {v.name} (finalizar): {r.stderr.decode(errors='replace')[-300:]}"
        extra = f" topo={top}" if top else ""
        return "OK", f"OK {v.name} conteudo={w}:{h}:{x}:{y}{extra}"
    finally:
        for p in (limpo, enc):
            try:
                p.unlink()
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser(description="Cortês edits virais 9x16 -- renderizador")
    ap.add_argument("--template", required=True, help="PNG/WEBP 1080x1920, de preferência com o meio transparente")
    ap.add_argument("--entrada", required=True, help="pasta com os vídeos originais (não é alterada)")
    ap.add_argument("--saida", required=True, help="pasta nova para os vídeos editados")
    ap.add_argument("--tops", default="", help="'id=linha,id=linha' ou arquivo: corta o topo do vídeo até essa linha")
    ap.add_argument("--janela", default="", help="x,y,largura,altura da janela (só se o template não tiver transparência)")
    ap.add_argument("--pular", type=int, default=0, help="pula os N primeiros vídeos (ordem de nome)")
    ap.add_argument("--limite", type=int, default=0, help="processa no máximo N vídeos")
    ap.add_argument("--so", default="", help="só os vídeos cujo nome contém estes ids (vírgula)")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2),
                    help="vídeos em paralelo (padrão: metade dos núcleos)")
    ap.add_argument("--crf", type=int, default=20, help="qualidade x264 (menor = melhor/maior)")
    ap.add_argument("--escurecer", type=float, default=0.08, help="quanto escurecer o fundo borrado")
    ap.add_argument("--sobrescrever", action="store_true", help="refaz vídeos que já existem na saída")
    a = ap.parse_args()

    ent, sai = Path(a.entrada).resolve(), Path(a.saida).resolve()
    if ent == sai:
        sys.exit("ERRO: a pasta de saída não pode ser a mesma da origem.")
    if not ent.is_dir():
        sys.exit(f"ERRO: pasta de entrada não existe: {ent}")
    sai.mkdir(parents=True, exist_ok=True)

    rgba = ler_rgba(a.template)
    th, tw = rgba.shape[:2]
    if tw % 2 or th % 2:
        sys.exit(f"ERRO: o template tem tamanho ímpar ({tw}x{th}); use 1080x1920.")
    if (tw, th) != (1080, 1920):
        print(f"AVISO: template {tw}x{th}; o recomendado para Reels é 1080x1920.")
    detectada = janela_transparente(rgba)
    if a.janela:
        janela = tuple(int(n) for n in a.janela.split(","))
    elif detectada:
        janela = detectada
    elif (tw, th) == (1080, 1920):
        janela = (0, 420, 1080, 1080)
        print("AVISO: template sem transparência; usando a janela padrão 0,420,1080,1080.")
    else:
        sys.exit("ERRO: template sem área transparente. Informe --janela x,y,l,a.")
    por_cima = detectada is not None

    videos = listar_videos(ent, a.pular, a.limite or None, a.so or None)
    if not videos:
        sys.exit("Nenhum vídeo encontrado com esses filtros.")
    ctx = {"tops": parse_tops(a.tops), "janela": janela, "tam": (tw, th), "por_cima": por_cima}
    print(f"{len(videos)} vídeos | template {tw}x{th} ({'por cima, meio transparente' if por_cima else 'por baixo'}) "
          f"| janela {janela} | {a.workers} em paralelo | saída: {sai}", flush=True)

    tmp = Path(tempfile.mkdtemp(prefix="cortes_edits_"))
    cont = {"OK": 0, "FALHA": 0, "PULADO": 0}
    falhas = []
    try:
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            futs = {ex.submit(render_um, v, a, ctx, tmp): v for v in videos}
            for i, f in enumerate(as_completed(futs), 1):
                try:
                    st, msg = f.result()
                except Exception as e:  # noqa: BLE001
                    st, msg = "FALHA", f"FALHA {futs[f].name} ({e})"
                cont[st] += 1
                if st == "FALHA":
                    falhas.append(futs[f].stem)
                print(f"[{i}/{len(videos)}] {msg}", flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"FIM: {cont['OK']} OK, {cont['FALHA']} FALHA, {cont['PULADO']} já existiam.")
    if falhas:
        print("Refazer só as falhas com: --so " + ",".join(falhas))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
