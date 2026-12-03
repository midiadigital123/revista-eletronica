---
title: Modal de impacto do autosave dentro de um popover fechado fica invisível e prende o status em Salvando
author: Otavio
date: 2026-12-03
branch: feat/impacto-popover
id: l-ac403d4b
scope: repo
status: active
src: agent
touches:
  - app/e2e/tests/mec.spec.ts
  - app/nucleo/static/ui/componentes/autosave.js
  - kanban.md
  - state.md
---

## Decided
Em 03/12 o intervalo mínimo da matriz (popover "Configurações") ficava em "Salvando…" para sempre. O servidor tinha respondido certo (200 com o impacto, nada gravado); o modal de confirmação é que não aparecia. O autosave punha o <dialog> dentro do form, e o form mora num popover nativo. Quem sai do campo clicando fora (ou com Esc) fecha o popover antes da resposta, e showModal() dentro de um ancestral display:none abre o modal invisível. O campo fica à espera da confirmação. Correção: em popover fechado, o modal vai para o body; em popover aberto, continua no form.

## Tried and ruled out
- Modal sempre no body: showModal() fora do popover fecha o popover aberto e o foco não volta ao campo ao cancelar (o E2E exige os dois).
- Reabrir o popover antes do modal: surpreende quem clicou para sair.

## Watch out
O E2E antigo saía do campo com Tab, que mantém o popover aberto, e por isso nunca pegou o defeito. Para reproduzir com rota simulada, a resposta precisa esperar o popover fechar, senão o teste depende de quem chega primeiro. No log do runserver, uma resposta de ~1,2 KB do POST de autosave é o JSON de impacto, não um "OK".

In the code: app/nucleo/static/ui/componentes/autosave.js (campoAuto.pedirConfirmacao), app/e2e/tests/mec.spec.ts (bloco "Saída por clique fora"), D-321.
