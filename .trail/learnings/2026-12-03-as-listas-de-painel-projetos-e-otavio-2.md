---
title: "As listas de Painel, Projetos e Impresso abrem na hora e trazem a situação das revistas depois, sem cache entre requisições nem paginação"
author: Otavio
date: 2026-12-03
branch: feat/telas-rapidas
id: l-a204db47
scope: repo
status: active
replaces: l-2868496e
src: agent
touches:
  - app/nucleo/servicos/etapa_projeto.py
  - app/nucleo/servicos/matriz.py
  - app/nucleo/servicos/resolver.py
  - app/nucleo/static/ui/ui.css
  - app/nucleo/static/ui/ui.js
  - app/nucleo/templates/ui/impresso/impresso.html
  - app/nucleo/templates/ui/painel/painel.html
  - app/nucleo/templates/ui/projeto/lista.html
  - app/nucleo/tests/__init__.py
  - app/nucleo/tests/test_componentes_cotton.py
---

## Decided
Em 03/12, Painel, Projetos e Impresso levavam ~2,6 s: cada um monta a revista inteira de todas as 66 revistas só para o status da linha (tempo de Python: descritores relidos por revista e markdown repetido). Correção (D-322): memos só dentro da requisição, e a página responde com uma casca (~5 ms) que busca a lista por HTMX (~1,5 s), com o cartão "Calculando…" no estilo do estado vazio.

## Tried and ruled out
- Cache entre requisições chaveado pelo histórico: migrações de dados (apps.get_model não dispara o simple-history), renumerar_etapas (update de ordem) e limpar/preencher_banco mudam dados sem histórico; o "Validado ✓" ficaria velho.
- Paginar: contadores, filtros por situação e seleção em massa precisam de todas as revistas.

## Watch out
- O resolver.lote() é só para leitura: o modal de impacto simula descritores mudados.
- O ClienteNavegador dos testes acha o cartão até o primeiro </div>: nada de div aninhado nele; para testar a casca, use o Client puro.

In the code: servicos/resolver.py (lote, _descritores), texto.py (_renderizar), templates/ui/_componentes/carregando.html, tests/test_lote.py
