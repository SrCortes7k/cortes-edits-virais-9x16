# Decisões, tentativas que falharam e problemas conhecidos

Este registro vem de uma edição real de ~880 vídeos repostados de uma página de humor de academia. Leia antes de mudar o comportamento dos scripts.

## Sumário
1. Decisões do usuário (regras de conteúdo)
2. Decisões técnicas e o porquê
3. O que foi tentado e descartado
4. Problemas conhecidos (Windows e ffmpeg)
5. Limitações honestas para avisar ao usuário

---

## 1. Decisões do usuário

- **Remover metadados antes de editar.** O usuário pediu explicitamente. O render limpa a cópia de trabalho antes de qualquer filtro e limpa de novo o arquivo final. Sobram só etiquetas técnicas que todo mp4 tem (`language=und`, `handler_name`, `major_brand`…). Não é possível remover essas, e elas não identificam a origem.
- **Legenda nunca é cortada.** Esta foi a correção mais importante. A primeira versão recortava o vídeo em quadrado no centro e cortava a legenda de cima. O usuário respondeu "isso não pode". Desde então, o vídeo inteiro é **encaixado** na janela.
- **"Abas cortadas" = barras pretas.** O pedido para "tirar as abas" foi entendido como as barras pretas em volta do conteúdo. Só elas são removidas.
- **Cabeçalho de outra página no topo é cortado.** Isso vale para blocos estilo tweet (foto + nome + @) e para o texto-padrão que faz parte do bloco. O usuário aprovou o resultado ("o corte da parte superior ficou bom").
- **Marcas d'água no meio do vídeo não são borradas.** Foi testado: caixas borradas sobre o @ de outras páginas. O usuário rejeitou porque "vai atrapalhar a visão do vídeo". Elas ficam como estão.
- **Vídeos 16:9 com @ de outra página** podem ir para uma pasta separada. Era uma regra inicial, mas no caso real não apareceu nenhum. Pergunte ao usuário.
- **Vídeos quase parados** (poucos quadros) foram excluídos a pedido do usuário. Isso valeu na origem e nos editados, mandando para a Lixeira. Quando ele pedir, exclua só os já identificados e não refaça a análise inteira. O usuário reclamou quando o trabalho foi refeito sem necessidade.
- **Cada lote vai numa pasta nova** ao lado da origem, com o mesmo nome de arquivo do original. O usuário sobe cada lote no Drive para postar, então lotes entregues não são alterados.
- **Ritmo:** teste com 3 vídeos, depois 50, depois 100. Por fim, "edite todos" de uma vez, em paralelo.

## 2. Decisões técnicas

| Item | Valor | Por quê |
|---|---|---|
| Tela | 1080x1920 | Padrão do Reels |
| Janela | detectada pela transparência do template (padrão 0,420,1080,1080) | Funciona com qualquer template |
| Encaixe | `scale=...:force_original_aspect_ratio=decrease` | Mostra o vídeo inteiro, sem corte |
| Fundo das sobras | o próprio vídeo ampliado, `boxblur=20:2`, `eq=brightness=-0.08` | Fica mais bonito que barras pretas; escurecer destaca o vídeo |
| Barras pretas | pixel > 40 de brilho em **qualquer** quadro (3 quadros/s), linha ou coluna com ≥ 3 pixels, margem de 10 px | Pega legendas finas brancas, que a média do cropdetect perdia |
| Corte de cabeçalho | linha medida à mão por vídeo (`--tops id=linha`) | Detecção automática confundia legenda com cabeçalho |
| Vídeo | libx264, CRF 20, preset medium, 30 fps, yuv420p, `no-info=1` | Boa qualidade e tamanho; `no-info` tira a assinatura do x264 |
| Áudio | AAC 160k (se existir) | Compatível com Instagram |
| Final | segunda passada `-c copy` com `+faststart` e flags `bitexact` | Começa a tocar mais rápido e garante zero metadados |
| Paralelismo | metade dos núcleos da CPU | 3 processos em 6 núcleos saturaram a CPU; mais que isso só disputa |

## 3. Tentado e descartado

- **Recortar em quadrado no centro:** cortava legendas em cima e embaixo.
- **`cropdetect` do ffmpeg:** mede a média de brilho por linha e coluna. Uma legenda fina branca em fundo preto quase não muda a média, e as laterais da legenda eram cortadas (caso real: "(Ela faz elevação pélvica com 200kg)"). Foi trocado pelo detector pixel a pixel.
- **Borrar marcas d'água (`boxblur` em caixas):** rejeitado pelo usuário. Além disso, `boxblur=25:3` em caixas pequenas falha com "Invalid chroma_param radius". O raio precisa ser menor que metade do lado da caixa no plano de cor.
- **Rótulos com `drawtext` nas folhas de contato:** travaram com "Fontconfig error" e falha de segmentação no Windows. Use `indice.txt`.

## 4. Problemas conhecidos

- `ffmpeg -pattern_type glob` **não existe no Windows.** Use arquivos numerados (`%03d.png`) sem buracos. A sequência para no primeiro número faltando, por isso a folha de contato preenche falhas com um quadro cinza.
- **Caminhos com espaço:** sempre entre aspas. Um `Start-Process` sem aspas fez um lote inteiro não renderizar. O render.py faz o paralelismo internamente para evitar isso.
- **Vídeos com poucos quadros:** pegar um quadro em 30% da duração pode não retornar imagem. A folha de contato tenta de novo no início do vídeo.
- **Arquivos travados** no Windows (abertos em outro programa) dão "acesso negado" ao apagar. Feche o programa ou deixe para depois.
- **Python com acento no console do Windows:** os scripts usam `errors=replace` para não quebrar.
- **Python falso da Microsoft Store:** o instalador testa se o `python` realmente executa código.

## 5. Limitações para avisar ao usuário

- A busca por cabeçalhos olha quadros soltos (padrão: 30% da duração). Um cabeçalho que aparece só em outro momento pode passar. Use `--momentos 0.1,0.5,0.9` quando o lote for importante.
- Ninguém assiste cada vídeo inteiro. A verificação é por amostra.
- Etiquetas técnicas do mp4 (`handler_name` etc.) não podem ser removidas.
