---
title: "Cartões de infográfico da ficha vêm fechados ao abrir a página, abrem juntos, e o teste de navegador precisa abri-los antes de mexer nos campos"
author: Otavio
date: 2026-12-04
branch: feat/inf-recolhivel
id: l-19997c26
scope: repo
status: active
src: agent
touches:
  - app/nucleo/templates/ui/parciais/revista_infograficos.html
  - app/nucleo/static/ui/componentes/autosave.js
  - app/e2e/tests/helpers.ts
  - state.md
---

## Decided
Em 04/12 o usuário pediu, pela rolagem enorme do passo Infográficos, os cartões recolhíveis: fechados ao carregar, os dois podendo ficar abertos ao mesmo tempo, sem lembrar o estado ao recarregar. Usamos o <details> nativo (sem atributo name, que faria acordeão exclusivo). O botão da prévia fica fora do summary, porque link dentro de botão é inválido, e continua visível com o cartão fechado.
O envio da imagem de uma tarefa redesenha o passo inteiro; para não fechar o cartão, a troca de partes do autosave copia o "aberto" de todo <details> com id para o HTML novo. A regra é genérica: qualquer recolhível redesenhado pelo autosave precisa de id para manter o aberto.

## Tried and ruled out
Acordeão exclusivo: o usuário quer os dois abertos. Abrir e fechar por Alpine: JS para o que o HTML já faz. Guardar o aberto no navegador: o usuário pediu fechado ao carregar.

## Watch out
Campo dentro do cartão fechado está oculto: spec de navegador que mexe no infográfico tem de abrir o cartão antes, e de novo depois de recarregar a página. Tirar a cópia do "aberto" na troca faz o E2E do infográfico falhar por tempo esgotado logo depois do envio da imagem, não com mensagem clara.
A busca do navegador (Ctrl+F) abre o cartão sozinha no Chrome, mas o Playwright não aciona essa busca: só dá para conferir à mão.

In the code:
- app/nucleo/templates/ui/parciais/revista_infograficos.html: details.inf-recolher id="inf-<pk>-recolher", summary.inf-cab, div.inf-corpo, a.inf-previa
- app/nucleo/static/ui/componentes/autosave.js: trocar() copia details[open][id]
- app/e2e/tests/helpers.ts: abrirCartao(cartao); infograficoMinimo já o chama
- D-324 no state.md
