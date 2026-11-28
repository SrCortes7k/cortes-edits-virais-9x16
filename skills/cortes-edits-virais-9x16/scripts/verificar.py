#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Confere um lote editado.

Checa:
  - quantos vídeos há na origem e na saída, e se os nomes batem;
  - se TODOS os editados têm o tamanho do template (padrão 1080x1920);
  - em uma amostra, se sobraram metadados além das etiquetas técnicas do mp4
    (language, handler_name, major_brand, minor_version, compatible_brands);
  - gera uma folha de contato da amostra (--folha) para olhar o enquadramento.
Sai com código 1 se algo falhar.

Exemplo: python verificar.py --origem videos --saida editados_lote1 --folha conferir.png
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import fp, listar_videos, run  # noqa: E402

PERMITIDAS = {"language", "handler_name", "major_brand", "minor_version",
              "compatible_brands", "vendor_id"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--origem", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--largura", type=int, default=1080)
    ap.add_argument("--altura", type=int, default=1920)
    ap.add_argument("--amostra", type=int, default=20)
    ap.add_argument("--esperado", type=int, default=0, help="quantos vídeos a saída deveria ter")
    ap.add_argument("--folha", default="", help="PNG com miniaturas da amostra")
    a = ap.parse_args()

    origem = listar_videos(a.origem)
    saida = listar_videos(a.saida)
    nomes_origem = {p.stem for p in origem}
    problemas = []
    print(f"Origem: {len(origem)} vídeos | Saída: {len(saida)} vídeos")
    if a.esperado and len(saida) != a.esperado:
        problemas.append(f"saída tem {len(saida)}, esperado {a.esperado}")
    sem_origem = [p.name for p in saida if p.stem not in nomes_origem]
    if sem_origem:
        problemas.append(f"{len(sem_origem)} editados sem original correspondente: {sem_origem[:5]}")

    alvo = f"{a.largura},{a.altura}"
    ruins = []
    for p in saida:
        o = run([fp(), "-v", "error", "-select_streams", "v:0", "-show_entries",
                 "stream=width,height", "-of", "csv=p=0", p]).stdout.decode().strip().strip(",")
        if o != alvo:
            ruins.append(f"{p.name} ({o or 'ilegível'})")
    if ruins:
        problemas.append(f"{len(ruins)} com tamanho errado: {ruins[:5]}")
    else:
        print(f"Tamanho: todos {a.largura}x{a.altura}")

    amostra = random.sample(saida, min(a.amostra, len(saida)))
    extras = set()
    for p in amostra:
        o = run([fp(), "-v", "error", "-show_entries", "format_tags:stream_tags", "-of", "json", p]).stdout
        dados = json.loads(o or b"{}")
        blocos = [dados.get("format", {})] + dados.get("streams", [])
        for b in blocos:
            for k in (b.get("tags") or {}):
                if k not in PERMITIDAS:
                    extras.add(f"{p.name}:{k}")
    if extras:
        problemas.append(f"metadados sobrando: {sorted(extras)[:8]}")
    else:
        print(f"Metadados: amostra de {len(amostra)} limpa (só etiquetas técnicas do mp4)")

    if a.folha and amostra:
        import subprocess
        here = Path(__file__).resolve().parent
        tmpdir = Path(a.folha).with_suffix("")
        ids = ",".join(p.stem for p in amostra)
        subprocess.run([sys.executable, str(here / "folha_contato.py"), "--entrada", a.saida,
                        "--saida", str(tmpdir), "--so", ids, "--por-folha", "10",
                        "--largura", "270", "--altura", "480"], check=False)
        print(f"Folhas da amostra em: {tmpdir} (abra e confira legenda inteira e encaixe)")

    if problemas:
        print("PROBLEMAS:")
        for pr in problemas:
            print("  - " + pr)
        sys.exit(1)
    print("Tudo certo.")


if __name__ == "__main__":
    main()
