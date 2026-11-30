---
title: Fórmula no texto da revista é LaTeX entre cifrões convertido em MathML no servidor; fração grande pede \dfrac
author: Otavio
date: 2026-11-30
branch: feat/formula-mt
id: l-e5bccccf
scope: repo
status: active
src: agent
touches:
  - app/nucleo/templates/ui/templates/editar.html
  - app/nucleo/tests/test_texto.py
  - app/nucleo/texto.py
  - app/requirements.txt
  - kanban.md
  - state.md
---

## Decided
Em 30/11 o usuário pediu fórmula (ex.: 6/180 = 15/x em fração) no texto de um clique do F2 de MT. O texto entre `$...$` vira MathML no servidor e o navegador desenha sem JS nem fonte, inclusive no zip offline. O impresso recebe o LaTeX de volta, para montar a equação no InDesign.

## Tried and ruled out
KaTeX/MathJax no cliente: JS e fontes copiados em cada zip. Imagem da fórmula: não edita e o impresso não lê.

## Watch out
- `\frac` sai pequena, porque é o estilo inline do LaTeX. Para a fração do tamanho do Word, a Pedagógica usa `\dfrac`, e a ajuda do editor já mostra esse exemplo.
- O conversor transforma `\href{javascript:…}` e `\style{…}` em atributos do MathML, e por isso o render apaga href, style, class e id.
- Dinheiro: "R$5 e R$ 10" virava fórmula sem a regra do Pandoc. O `$` de abertura não pode vir colado a letra ou dígito, e o de fechamento não pode ser seguido de dígito.
- As chaves de `\frac{}{}` eram recusadas como "variável solta": a validação tira as fórmulas antes de procurar `{}`.
- Título e passos do tour são texto puro e não mostram a fórmula.

In the code: `app/nucleo/texto.py` (FORMULA, _formula, _mathml, html_para_texto), dependência `latex2mathml`, D-314.
