---
name: cortes-edits-virais-9x16
description: "Cortês edits virais 9x16 — transforma vídeos baixados (Instagram, TikTok, Reels, Shorts, cortes, memes, repostagens) em Reels verticais 1080x1920 com a moldura/template da página do usuário: tira metadados, remove só as barras pretas vazias, encaixa o vídeo inteiro sem cortar legenda, preenche as laterais com o próprio vídeo borrado, corta cabeçalhos estilo tweet/@ de outras páginas no topo e processa centenas de vídeos em lote, em paralelo. Use sempre que o usuário quiser colocar vídeos dentro de uma moldura/template 9:16, padronizar repostagens para o Reels, editar uma pasta de vídeos baixados com a marca da página dele, criar o template com o meio transparente, ou mencionar 'Cortês edits', 'edits virais', 'moldura', 'template 9x16', mesmo sem pedir a skill pelo nome."
---

# Cortês edits virais 9x16

Esta skill edita vídeos em lote no formato abaixo. As regras saíram de uma edição real de quase 900 vídeos, e cada uma tem um motivo, explicado ao longo deste arquivo.

```
┌──────────────────────┐ 0
│  cabeçalho da página │   @ do usuário, foto, enfeites (do template)
├──────────────────────┤ 420
│ ░░┌──────────────┐░░ │
│ ░░│ vídeo INTEIRO│░░ │   janela 1080x1080: vídeo encaixado sem corte,
│ ░░│  + legenda   │░░ │   laterais = o próprio vídeo borrado e escurecido
│ ░░└──────────────┘░░ │
├──────────────────────┤ 1500
│   rodapé decorativo  │   (do template)
└──────────────────────┘ 1920
```

Fale com o usuário na língua dele (a skill nasceu em português do Brasil) e em termos simples. Muitos usuários não são técnicos: diga "pasta", "vídeo", "moldura", não "stream" ou "bitrate".

Os scripts ficam em `scripts/`, ao lado deste arquivo. Chame-os pelo caminho completo. Neste documento `PY` quer dizer `python` no Windows e `python3` no macOS/Linux.

---

## Passo 0 — Ferramentas (sempre, no início)

A skill usa **Python 3**, **FFmpeg/FFprobe** (com libx264) e **numpy**. Rode:

```
PY scripts/checar_ferramentas.py
```

Se faltar algo, ou se nem o Python existir, instale automaticamente. O usuário pediu para usar a skill, e ela depende dessas ferramentas:

- **Windows:** `powershell -ExecutionPolicy Bypass -File scripts/instalar_windows.ps1`. Usa o winget para instalar Python, FFmpeg (Gyan, com libx264) e numpy.
- **macOS/Linux:** `bash scripts/instalar_mac_linux.sh`. Usa brew, apt, dnf ou pacman.

Avise em uma linha o que está sendo instalado. Se o instalador disser para reabrir o terminal (o PATH só atualiza assim), peça ao usuário para reiniciar o Claude e chamar a skill de novo. Só siga quando `checar_ferramentas.py` disser "Tudo pronto."

---

## Passo 1 — Template (tutorial ao iniciar)

Pergunte se o usuário já tem o template da página. Se **não** tiver, ou não souber o que é, mostre o tutorial básico abaixo, com as palavras dele e sem jargão. A versão completa, com prompts prontos e correções, está em `references/criar_template.md`. Leia esse arquivo se o usuário travar.

> **Como criar seu template (moldura) em 5 passos**
> 1. **Tamanho:** imagem vertical de **1080 x 1920** pixels (formato 9:16 do Reels).
> 2. **Desenho:** em cima (até uns 420 px) vai o @ da sua página e sua foto. No meio fica um **quadrado vazio de 1080x1080**, começando a 420 px do topo, onde o vídeo vai entrar. Embaixo (de 1500 a 1920 px) ficam enfeites, chamada ou logo.
> 3. **Gere na IA (ChatGPT, Gemini, Canva…)** com um pedido como: *"Crie um template vertical 1080x1920 para Reels da página @SEU_ARROBA: faixa superior escura com minha foto redonda e o @ em destaque; um quadrado de 1080x1080 no centro, começando a 420 px do topo, preenchido de VERDE PURO (#00FF00) sem nenhum detalhe dentro; rodapé com elementos decorativos nas cores X e Y."* O verde serve para marcar o meio. Quase toda IA desenha um "xadrez" falso quando você pede transparência, por isso é melhor pedir verde.
> 4. **Deixe o meio transparente:** eu removo o verde para você (comando abaixo). Outra opção é apagar o meio no Photopea ou no Canva e exportar **PNG**. O formato precisa ser PNG ou WEBP, porque JPG não guarda transparência.
> 5. **Me mande o arquivo** e eu confiro se a janela ficou no lugar certo.
>
> Quer só testar antes? Existe um template simples de exemplo em `assets/template_exemplo.png`.

Depois **sempre** valide o template e mostre a prévia ao usuário (leia a imagem gerada):

```
PY scripts/preparar_template.py --template "<arquivo>" --previa "<pasta_de_trabalho>/previa.png"
```

Se o meio for verde e não transparente:

```
PY scripts/preparar_template.py --template "<arquivo>" --cor-chave 00ff00 --redimensionar --saida "<pasta>/template_pronto.png" --previa "<pasta>/previa.png"
```

**Por que o meio transparente é melhor.** Com o meio transparente, o template vai **por cima** do vídeo. Bordas arredondadas, sombras e enfeites que invadem a janela ficam na frente do vídeo, como num app de edição. Um template sem transparência também funciona: o vídeo vai por cima da janela padrão `0,420,1080,1080`, ou da que você passar em `--janela x,y,l,a`. Nesse caso, os enfeites que invadem a janela ficam escondidos.

---

## Passo 2 — Combinar o trabalho

Pergunte, ou descubra pelo contexto:
- **Pasta de origem** dos vídeos. Ela **nunca é alterada**: nada de apagar, mover ou renomear sem pedido explícito.
- **Pasta de saída**, que deve ser uma pasta **nova ao lado** da origem, uma por lote (ex.: `reels_lote_01`). O usuário costuma subir cada lote no Drive assim que fica pronto, então nunca misture lotes nem mexa em lote já entregue.
- **Tamanho do lote.** Faça um teste com 3 vídeos, depois lotes de 50 a 100, ou tudo de uma vez se o usuário pedir. A ordem é sempre por nome de arquivo (`--pular`/`--limite`). Assim os lotes não se repetem nem pulam vídeos.

## Passo 3 — Analisar a origem

```
PY scripts/analisar.py --entrada "<origem>" --csv "<trabalho>/analise.csv"
```

Mostre os alertas ao usuário **antes** de editar, e pergunte o que fazer:
- **QUASE_PARADO:** o vídeo tem pouquíssimos quadros (ex.: 8 quadros em 14 s) e parece uma imagem travada. No caso real, o usuário mandou excluir esses vídeos. Se ele pedir para excluir, exclua **só os listados**, mandando para a **Lixeira** (recuperável) na origem e nas saídas, sem reanalisar tudo de novo.
- **HORIZONTAL:** vídeos 16:9 seguem o fluxo normal (ficam pequenos na janela, com laterais borradas). Pergunte se o usuário prefere separá-los numa pasta à parte, principalmente se tiverem @ de outra página.

## Passo 4 — Cabeçalhos de outras páginas (decisão visual)

Muitos vídeos repostados têm no **topo** um bloco "estilo tweet" de outra página: foto + nome + @, às vezes com um texto padrão da página (ex.: "Imagine se houvesse uma única página…"). Esse bloco deve ser cortado. Gere folhas de contato e **olhe cada uma** (leia as imagens):

```
PY scripts/folha_contato.py --entrada "<origem>" --saida "<trabalho>/folhas" --pular N --limite M --momentos 0.3
```

Use `--momentos 0.1,0.5,0.9` para ver início, meio e fim. Um cabeçalho pode aparecer só numa parte do vídeo. `indice.txt` diz qual vídeo está em cada coluna.

**Regras do que cortar** (o usuário definiu isto depois de ver o resultado):

| Situação | O que fazer | Por quê |
|---|---|---|
| Bloco de outra página (foto/nome/@) **no topo, acima da legenda** | Cortar o topo até logo abaixo do bloco | É marca de terceiro e ocupa espaço da janela |
| Texto-padrão que faz parte desse bloco | Cortar junto | É do cabeçalho, não do vídeo |
| **Legenda** do vídeo (o texto que explica a piada/cena) | **Nunca cortar** | O vídeo perde o sentido sem ela; o usuário vetou isso explicitamente |
| Marca d'água / @ **no meio** ou nos cantos do vídeo | **Deixar como está. Não borrar** | Borrões atrapalham a visão do vídeo; o usuário rejeitou a versão borrada |
| Bloco de outra página no **meio ou embaixo** | Deixar | Cortar ali cortaria o conteúdo |
| Só um ícone/logo pequeno acima da legenda, sem @ | Deixar (na dúvida, não corte) | Faz parte da arte do vídeo |

Na dúvida, **não corte** e liste o vídeo no relatório. Um corte errado estraga o vídeo, e um cabeçalho que sobrou é só um detalhe.

Para cada vídeo marcado, meça a linha do corte:

```
PY scripts/grade_topo.py --video "<origem>/<arquivo>" --saida "<trabalho>/grade_<id>.png"
```

Leia a imagem. As linhas vermelhas marcam 50 px e as amarelas, 100 px, em pixels do vídeo original. O script também lista as "faixas vazias". Escolha uma linha numa faixa vazia **abaixo do cabeçalho e acima da legenda**. Anote como `id=linha`, onde `id` é um trecho único do nome do arquivo (ex.: os 6 primeiros caracteres depois de `video_`).

## Passo 5 — Renderizar

```
PY scripts/render.py --template "<template>" --entrada "<origem>" --saida "<pasta_nova>" --pular N --limite M --tops "abc123=250,def456=180"
```

O script já faz tudo:
- tira os metadados antes de editar e de novo no arquivo final;
- remove só as barras pretas vazias;
- aplica o `--tops`;
- encaixa o vídeo e borra as laterais;
- aplica o template;
- roda em paralelo, com metade dos núcleos da CPU por padrão (`--workers`).

Ele pula vídeos que já existem na saída, então dá para retomar se parar no meio. No fim, imprime um `--so` pronto para refazer só as falhas. Vale tudo o que vem a seguir:
- **Não rode vários `render.py` ao mesmo tempo para "acelerar".** O script já usa vários núcleos, e o ffmpeg de cada vídeo também. Mais processos só disputam a CPU.
- Lotes grandes levam horas: em uma CPU de 6 núcleos, foram ~3h15 para 727 vídeos. Rode em segundo plano e avise o usuário da estimativa.
- Quando o usuário pedir "edite todos", faça tudo de uma vez numa pasta nova. Não pare para pedir aprovação a cada lote.

## Passo 6 — Verificar (antes de dizer que terminou)

```
PY scripts/verificar.py --origem "<origem>" --saida "<pasta_nova>" --esperado M --folha "<trabalho>/conferir.png"
```

Leia as folhas geradas e confira:
- a legenda está inteira;
- o vídeo está centralizado com laterais borradas;
- nenhum cabeçalho que devia sair continua lá;
- nada foi cortado nas laterais.

Confira também se a origem continua com a mesma quantidade de vídeos.

## Passo 7 — Relatório ao usuário

Em linguagem simples:
- quantos vídeos ficaram prontos e em qual pasta;
- quais tiveram o topo cortado;
- quais ficaram em dúvida e sem corte;
- quais são quase parados;
- falhas e como foram resolvidas;
- o que **não** foi conferido (ex.: "olhei um quadro de cada vídeo, não assisti inteiros").

Termine perguntando se segue com o próximo lote.

---

## Detalhes e decisões

`references/decisoes.md` registra cada decisão técnica, o que foi tentado e falhou, e os problemas conhecidos do Windows. Leia esse arquivo antes de mudar qualquer parâmetro do render ou se algo der errado. Resumo:
- Encaixar o vídeo inteiro, nunca recortar ao centro (recortar cortava legendas).
- Barras pretas detectadas pixel a pixel, não com `cropdetect` (que cortava as laterais de legendas finas).
- Saída H.264 CRF 20, 30 fps, AAC 160k, `+faststart`, sem metadados.
- Mesmo nome do arquivo original na saída.
