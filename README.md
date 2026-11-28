# Cortês edits virais 9x16

Uma skill do **Claude Code** que transforma vídeos baixados (cortes, memes, repostagens do Instagram/TikTok) em **Reels verticais 1080x1920** com a moldura da sua página. Ela também edita centenas de vídeos de uma vez.

```
┌──────────────────────┐
│  @suapagina  (foto)  │  ← seu template
├──────────────────────┤
│ ░░┌──────────────┐░░ │
│ ░░│ vídeo inteiro│░░ │  ← vídeo encaixado sem cortar nada,
│ ░░│  + legenda   │░░ │    laterais com o próprio vídeo borrado
│ ░░└──────────────┘░░ │
├──────────────────────┤
│   rodapé decorativo  │  ← seu template
└──────────────────────┘
```

## O que ela faz

- **Remove os metadados** dos vídeos antes e depois da edição.
- **Tira só as barras pretas vazias** e **nunca corta a legenda** do vídeo.
- **Encaixa o vídeo inteiro** na janela e preenche as sobras com o próprio vídeo **borrado e escurecido**.
- **Corta cabeçalhos estilo tweet** de outras páginas (foto + nome + @) quando estão no topo, acima da legenda.
- **Não borra marcas d'água** no meio do vídeo, porque borrão atrapalha a visão.
- **Avisa sobre vídeos quase parados** (poucos quadros) e vídeos horizontais antes de editar.
- **Processa em lote e em paralelo.** Cada lote vai para uma pasta nova, e a pasta original nunca é alterada.
- **Ensina a criar o template** com o meio transparente (ChatGPT, Canva, Photopea) e conserta o template para você.
- **Confere tudo no final:** quantidade, tamanho 1080x1920, metadados e amostra visual.

## Instalação

### Opção 1: como plugin (recomendado)

No Claude Code, digite:

```
/plugin marketplace add SrCortes7k/cortes-edits-virais-9x16
/plugin install cortes-edits-virais-9x16@cortes-edits
```

### Opção 2: copiando a pasta

Copie `skills/cortes-edits-virais-9x16` para a pasta de skills do Claude:

- **Windows:** `C:\Users\<você>\.claude\skills\`
- **macOS/Linux:** `~/.claude/skills/`

## Ferramentas (instaladas automaticamente)

A skill usa **Python 3**, **FFmpeg** (com libx264) e **numpy**. Você não precisa instalar nada à mão:

- Ao abrir o Claude, o plugin verifica se as ferramentas existem.
- Na primeira vez que a skill é usada, o Claude roda o instalador e baixa o que estiver faltando:
  - **Windows:** `scripts/instalar_windows.ps1`, via winget (Python + Gyan FFmpeg + numpy).
  - **macOS:** `scripts/instalar_mac_linux.sh`, via Homebrew.
  - **Linux:** o mesmo script, via apt, dnf ou pacman.

Se o instalador pedir, feche e abra o Claude de novo para o sistema reconhecer os programas novos.

> Os skills do Claude não rodam nada no momento da instalação. Por isso a instalação das ferramentas acontece na primeira sessão em que a skill é usada.

## Como usar

Converse normalmente, por exemplo:

> "Quero colocar os vídeos da pasta `Downloads/videos_baixados` na moldura da minha página @minhapagina"

> "Me ensina a criar o template 9x16 com o meio transparente"

> "Edita mais 100 vídeos numa pasta nova"

O Claude vai:
1. Conferir as ferramentas.
2. Ajudar com o template e mostrar uma prévia.
3. Analisar os vídeos.
4. Fazer um teste com 3 vídeos.
5. Procurar cabeçalhos de outras páginas.
6. Editar os lotes.
7. Conferir tudo antes de avisar que terminou.

## Estrutura

```
.claude-plugin/        plugin.json e marketplace.json (instalação via /plugin)
hooks/hooks.json       checagem das ferramentas ao iniciar a sessão
skills/cortes-edits-virais-9x16/
  SKILL.md             fluxo completo e regras de decisão
  references/
    criar_template.md  tutorial do template com o meio transparente
    decisoes.md        por que cada decisão foi tomada e o que deu errado antes
  scripts/
    checar_ferramentas.py   confere Python, FFmpeg, libx264 e numpy
    instalar_windows.ps1    instala o que faltar (Windows)
    instalar_mac_linux.sh   instala o que faltar (macOS/Linux)
    preparar_template.py    valida/corrige o template e gera prévia
    analisar.py             acha vídeos quase parados e horizontais
    folha_contato.py        miniaturas para revisar muitos vídeos
    grade_topo.py           mede a linha de corte do cabeçalho
    render.py               edição em lote, em paralelo
    verificar.py            confere o lote pronto
  assets/template_exemplo.png
```

## Uso direto pelo terminal (sem o Claude)

```
python skills/cortes-edits-virais-9x16/scripts/render.py --template meu_template.png --entrada videos --saida reels_lote_01 --limite 50
```

Use `--help` em qualquer script para ver todas as opções.

## Aviso

Use apenas vídeos que você tem direito de repostar. A skill tira metadados e cabeçalhos por estética, não para esconder autoria.
