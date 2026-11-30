---
title: "O card do referencial no F2 entra abaixo da legenda, que continua onde está, e as medidas vêm do PDF editorado"
author: Otavio
date: 2026-11-30
branch: feat/f2-cartao-referencial
id: l-89175008
scope: repo
status: active
src: agent
touches:
  - app/e2e/fixtures/pagina/f2-alfa.html
  - app/e2e/fixtures/pagina/f2-outras-etapas.html
  - app/e2e/fixtures/revista.zip
  - app/nucleo/servicos/f2.py
  - app/nucleo/templates/revista/f2.svg
  - app/nucleo/tests/test_f2.py
  - kanban.md
  - state.md
---

## Decided
Em 30/11 o usuário pediu o card "Consulte também o Referencial Curricular da Rede." no F2 de LP e MT, abaixo da tabela de habilidades, sem clique. O PDF editorado da Pedagógica mostra a legenda uma vez só (embaixo da Progressão), mas o usuário escolheu manter a legenda onde está e pôr o card abaixo dela; a Progressão e o viewBox descem 48 px. É texto fixo do template, sem campo editável.

## Tried and ruled out
- Trocar a legenda pelo card, como no PDF: o usuário recusou, a legenda fica.
- Medir o card a olho no PDF: as peças estão em coordenadas do PDF rotacionado, e o x do SVG vira o y da página.

## Watch out
- Medidas do PDF: `pdftocairo -svg` do PDF; escala 0,666751 (pt → unidades do viewBox); o card tem 150,6 × 35,5, texto a 9 px com entrelinha 12, e a lâmpada é o glifo FontAwesome embutido no PDF.
- A altura do bloco `habilidades` tem de ser inteira (528): float escreve "637.0" no translate e muda o SVG de toda revista.
- Duas sessões na mesma worktree se atropelam: uma troca de branch carrega as edições não commitadas da outra. Use uma worktree por sessão.

In the code: app/nucleo/servicos/f2.py (CAIXA["habilidades"], CARTAO_DESCE, cartao_y), app/nucleo/templates/revista/f2.svg (grupo do card logo após a legenda), D-315.
