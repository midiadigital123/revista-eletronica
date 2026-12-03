---
title: "Cada clique do infográfico do F2 tem um texto só, no infográfico da revista; o template guarda só o balão do tour e os títulos dos passos são fixos"
author: Otavio
date: 2026-12-03
branch: feat/f2-textos-cliques
id: l-974a4570
scope: repo
status: active
src: agent
touches:
  - CLAUDE.md
  - app/e2e/fixtures/pagina/f2-alfa.html
  - app/e2e/fixtures/pagina/f2-outras-etapas.html
  - app/e2e/fixtures/revista.zip
  - app/e2e/tests/infografico.spec.ts
  - app/e2e/tests/templates-admin.spec.ts
  - app/e2e/tests/templates-editor.spec.ts
  - app/e2e/tests/templates.ts
  - app/nucleo/dados/infografico-docx.json
  - app/nucleo/infografico.py
---

## Decided
Em 03/12 o usuário decidiu: o modal de cada clique (1 Descritor, 2 Descrição das habilidades na BNCC, 3 Progressão da habilidade na BNCC, 4 Tarefas por nível de complexidade) mostra só o campo do infográfico da revista. O "Fechamento das tarefas" também virou campo do infográfico, porque comenta os itens daquela revista. Os títulos dos 4 passos são fixos no código e alimentam o balão, o modal, a ficha e o impresso. O template F2 ficou com 7 seções: abertura, os 4 passos (só o texto do balão) e os dois "Agora é com você". A ficha mostra 4 blocos na ordem do tour.

## Tried and ruled out
- Manter a soma do template com o campo no modal 1 e cortar os parágrafos repetidos do campo: a pessoa precisaria de duas telas para entender um modal.
- Deixar o fechamento das tarefas no template: o texto cita os itens da revista.
- Deixar os títulos editáveis no template: eles já tinham divergido do SVG ("na BNCC" contra "no referencial curricular").

## Watch out
- A mudança alterou o resolvido de toda revista com F2: o "Validado" e o "Revista Impressa Atualizada" caem uma vez.
- Uma foto antiga (arquivo ou marco do impresso) guarda o formato anterior. A leitura aceita os dois formatos.
- A migração não tem volta. O texto antigo fica na versão anterior do template, que só aceita INSERT.
- O título 3 segue o SVG ("da habilidade"), não o "das habilidades" que o usuário escreveu.

In the code: `models/revista.py::TITULOS_PASSO`; migração `0038_infografico_textos_tarefas` (`sem_dialogos`); campos `texto_tarefas` e `texto_fechamento_tarefas`; `servicos/f2.py::textos` (compatível com as fotos antigas); `templates_texto.titulo_fixo` (título só leitura no editor). D-323.
