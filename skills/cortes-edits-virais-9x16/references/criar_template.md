# Tutorial completo: criando o template (moldura) 9:16 com o meio transparente

## O que é o template
É uma imagem do tamanho exato da tela do Reels, **1080 x 1920 pixels**, com a identidade da página. O meio fica **vazio e transparente**, e é ali que cada vídeo entra. Você cria uma vez e usa em todos os vídeos.

## Medidas recomendadas

| Área | Pixels (de cima para baixo) | Conteúdo |
|---|---|---|
| Cabeçalho | 0 a 420 | Foto redonda da página, @ grande, ícones (coroa, brilho…) |
| Janela do vídeo | 420 a 1500 (quadrado 1080x1080) | **Transparente** |
| Rodapé | 1500 a 1920 | Formas decorativas, chamada ("siga para mais"), logo |

Evite colocar algo importante nos ~250 px de baixo e nos ~120 px de cima. O Instagram cobre essas áreas com a legenda, os botões e o nome.

A janela pode ter outro tamanho (ex.: 1080x1350). O script descobre sozinho onde está a área transparente.

## Passo a passo com o ChatGPT (ou outra IA de imagem)

1. Peça a imagem neste formato. Troque o que está entre colchetes:

   > Crie um template vertical para Reels do Instagram, tamanho 1080x1920 pixels (proporção 9:16), para a página **[@seu_arroba]**.
   > - Topo (de 0 a 420 px): fundo **[preto/escuro]**, minha foto em um círculo à esquerda com borda **[amarela]**, o texto **"[@seu_arroba]"** grande em branco com sublinhado **[amarelo]**, e um pequeno ícone de **[coroa]**.
   > - Centro: um quadrado de **1080x1080 px** começando em 420 px do topo, preenchido com **verde puro #00FF00**, liso, sem nenhum desenho, sombra, texto ou degradê dentro.
   > - Rodapé (de 1500 a 1920 px): fundo escuro com formas curvas **[amarelas]** decorativas.
   > - Estilo moderno, limpo, alto contraste.

   Anexe sua foto de perfil se quiser que ela apareça.

2. Se a IA errar a proporção, peça: "refaça exatamente em 1080x1920, vertical". Se o tamanho vier diferente, mas a proporção estiver certa, o script corrige com `--redimensionar`.

3. **Por que verde e não "transparente"?** Quando você pede fundo transparente, a maioria das IAs desenha um **xadrez cinza e branco** que parece transparente, mas é só desenho. O verde puro é fácil de remover com precisão.

## Deixando o meio transparente

**Opção A (automática, recomendada):** mande a imagem para o Claude com esta skill, ou rode:
```
PY scripts/preparar_template.py --template minha_moldura.png --cor-chave 00ff00 --redimensionar --saida template_pronto.png --previa previa.png
```
Abra `previa.png`. A área colorida (degradê) é onde o vídeo vai aparecer.

**Opção B (manual):**
- **Photopea (grátis, no navegador):** abra a imagem, use a Varinha Mágica no verde, aperte Delete e use Arquivo > Exportar como > PNG.
- **Canva:** use "Remover fundo" ou monte o template já com o meio vazio e baixe como **PNG com fundo transparente** (recurso do Canva Pro).
- **remove.bg:** funciona, mas às vezes remove partes da foto. Confira o resultado.

## Erros comuns

| Problema | Como perceber | Solução |
|---|---|---|
| Xadrez falso no meio | `preparar_template.py` diz "Sem área transparente" | Gere com verde e use `--cor-chave`, ou apague o meio num editor |
| Salvou em JPG | Transparência some | Exporte em PNG ou WEBP |
| Borda verde em volta da janela | Contorno esverdeado no vídeo | Aumente `--tolerancia` (ex.: 90) |
| Janela torta ou com sombra dentro | Prévia mostra janela menor ou irregular | Peça para a IA "quadrado liso, sem sombra" |
| Tamanho diferente de 1080x1920 | Aviso no script | `--redimensionar` |
| Meio semitransparente | Aviso de "pixels semitransparentes" | Apague o meio de novo com 100% de opacidade |

## Sem transparência também funciona
Se o usuário já tem uma moldura opaca, com o meio de uma cor qualquer, o render coloca o vídeo **por cima**, na janela `0,420,1080,1080` ou na que for passada em `--janela x,y,largura,altura`. O resultado é igual, só que enfeites que invadem o meio ficam escondidos atrás do vídeo.
