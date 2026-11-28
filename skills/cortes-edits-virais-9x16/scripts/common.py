# -*- coding: utf-8 -*-
"""Funções compartilhadas da skill Cortês edits virais 9x16."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    sys.stderr.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

try:
    import numpy as np
except ImportError:  # pragma: no cover
    sys.exit("ERRO: o pacote 'numpy' não está instalado. Rode o instalador (SKILL.md, passo 0).")

EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}

_cache = {}


def ferramenta(nome):
    """Caminho do ffmpeg/ffprobe, ou encerra com instrução de instalação."""
    if nome not in _cache:
        p = shutil.which(nome)
        if not p:
            sys.exit(f"ERRO: '{nome}' não encontrado no PATH. Rode o instalador (SKILL.md, passo 0).")
        _cache[nome] = p
    return _cache[nome]


def ff():
    return ferramenta("ffmpeg")


def fp():
    return ferramenta("ffprobe")


def run(args):
    return subprocess.run([str(a) for a in args], capture_output=True)


def listar_videos(pasta, pular=0, limite=None, so=None):
    """Vídeos da pasta em ordem de nome. `so` = ids separados por vírgula (parte do nome)."""
    fs = sorted(
        (p for p in Path(pasta).iterdir() if p.is_file() and p.suffix.lower() in EXTS),
        key=lambda p: p.name,
    )
    if so:
        ids = [s.strip() for s in so.split(",") if s.strip()]
        fs = [p for p in fs if any(i in p.stem for i in ids)]
    fs = fs[pular:]
    if limite:
        fs = fs[:limite]
    return fs


def probe(path):
    """(largura, altura, duração em s) do primeiro stream de vídeo."""
    out = run([fp(), "-v", "error", "-select_streams", "v:0",
               "-show_entries", "stream=width,height:format=duration",
               "-of", "default=nw=1", path]).stdout.decode(errors="replace")
    d = {}
    for linha in out.splitlines():
        if "=" in linha:
            k, v = linha.split("=", 1)
            d.setdefault(k.strip(), v.strip())
    def num(k, tipo):
        try:
            return tipo(d.get(k, 0))
        except ValueError:
            return tipo(0)
    return num("width", int), num("height", int), num("duration", float)


def contar_quadros(path):
    out = run([fp(), "-v", "error", "-count_packets", "-select_streams", "v:0",
               "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", path]).stdout
    try:
        return int(out.decode().strip().strip(","))
    except ValueError:
        return -1


def ler_rgba(img):
    """Imagem (png/webp/jpg) -> array numpy HxWx4 (RGBA)."""
    w, h, _ = probe(img)
    raw = run([ff(), "-v", "error", "-i", img, "-frames:v", "1",
               "-f", "rawvideo", "-pix_fmt", "rgba", "-"]).stdout
    if w == 0 or len(raw) < w * h * 4:
        sys.exit(f"ERRO: não consegui ler a imagem {img}")
    return np.frombuffer(raw, np.uint8)[: w * h * 4].reshape(h, w, 4)


def salvar_rgba_png(arr, destino):
    h, w = arr.shape[:2]
    p = subprocess.run([ff(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                        "-s", f"{w}x{h}", "-i", "-", "-frames:v", "1", str(destino)],
                       input=np.ascontiguousarray(arr).tobytes(), capture_output=True)
    if p.returncode:
        sys.exit("ERRO ao salvar PNG: " + p.stderr.decode(errors="replace"))


def janela_transparente(rgba, limiar=128):
    """Retângulo (x, y, l, a) da área transparente do template, ou None se não houver."""
    a = rgba[:, :, 3] < limiar
    if a.sum() < 10000:
        return None
    rc = a.sum(axis=1)
    cc = a.sum(axis=0)
    rows = np.where(rc >= 0.5 * rc.max())[0]
    cols = np.where(cc >= 0.5 * cc.max())[0]
    x1, x2 = int(cols[0]), int(cols[-1]) + 1
    y1, y2 = int(rows[0]), int(rows[-1]) + 1
    x1 += x1 % 2
    y1 += y1 % 2
    return x1, y1, (x2 - x1) // 2 * 2, (y2 - y1) // 2 * 2


def caixa_conteudo(video, brilho=40, minimo=3, margem=10):
    """Caixa (x, y, l, a) onde existe conteúdo, removendo só as barras pretas VAZIAS.

    Amostra 3 quadros/s em cinza e marca todo pixel com brilho > `brilho` em QUALQUER
    quadro. Linhas/colunas com pelo menos `minimo` pixels marcados são conteúdo.
    Funciona pixel a pixel (não por média), por isso não corta legendas finas
    brancas em fundo preto -- o erro que o cropdetect do ffmpeg cometia.
    """
    w, h, _ = probe(video)
    raw = run([ff(), "-v", "error", "-i", video, "-vf", "fps=3,format=gray",
               "-f", "rawvideo", "-"]).stdout
    n = len(raw) // (w * h) if w and h else 0
    if n == 0:
        return 0, 0, w - w % 2, h - h % 2
    fr = np.frombuffer(raw, np.uint8)[: n * w * h].reshape(n, h, w)
    m = (fr > brilho).any(axis=0)
    rows = np.where(m.sum(axis=1) >= minimo)[0]
    cols = np.where(m.sum(axis=0) >= minimo)[0]
    if len(rows) == 0 or len(cols) == 0:
        return 0, 0, w - w % 2, h - h % 2
    y1 = max(0, int(rows[0]) - margem)
    y2 = min(h, int(rows[-1]) + 1 + margem)
    x1 = max(0, int(cols[0]) - margem)
    x2 = min(w, int(cols[-1]) + 1 + margem)
    x1 -= x1 % 2
    y1 -= y1 % 2
    return x1, y1, (x2 - x1) // 2 * 2, (y2 - y1) // 2 * 2


def parse_tops(texto):
    """'id=linha,id=linha' (ou caminho de arquivo com um por linha) -> dict."""
    if not texto:
        return {}
    if os.path.isfile(texto):
        texto = Path(texto).read_text(encoding="utf-8").replace("\n", ",")
    tops = {}
    for parte in texto.split(","):
        parte = parte.strip()
        if not parte or parte.startswith("#"):
            continue
        k, v = parte.split("=", 1)
        tops[k.strip()] = int(v)
    return tops


def top_para(video, tops):
    for k, v in tops.items():
        if k in Path(video).stem:
            return v
    return 0
