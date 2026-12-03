---
title: "As listas de Painel, Projetos e Impresso abrem na hora e trazem a situação das revistas depois, sem cache entre requisições nem paginação"
author: Otavio
date: 2026-12-03
branch: feat/telas-rapidas
id: l-2868496e
scope: repo
status: active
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
Em 03/12 o usuário reclamou que Painel, Projetos e Impresso levavam ~2,6 s por clique. A causa é montar a revista inteira de cada uma das 66 revistas ativas só para calcular o status da linha. O tempo é de Python, não de SQL: descritores relidos 66 vezes para 18 etapas distintas e 1.632 renderizações de markdown repetidas. Correção (D-322): memos válidos só dentro da requisição, e a página responde com uma casca (~5 ms) que busca a lista por HTMX (~1,5 s), mostrando o cartão "Calculando a situação das revistas…" no estilo do estado vazio.

## Tried and ruled out
- Cache entre requisições, chaveado pelo histórico: há gravações que não passam pelo simple-history (update direto na capa e na ordem, SQL cru na exclusão, abrir ano, foto, portabilidade, bloqueio), e o "Validado ✓" ficaria velho.
- Paginar a tabela (pergunta do usuário): os contadores ("faltam N", "N de M completas"), os filtros por situação e a seleção em massa precisam de todas as revistas; paginar só encurtaria a tabela.
- Barras do esqueleto em var(--muted): quase brancas, sumiam no fundo; ficaram em var(--border).

## Watch out
- O resolver.lote() é só para leitura: o modal de impacto simula descritores mudados e não pode usar o memo.
- Os testes usam um ClienteNavegador que emenda o fragmento na página; ele acha o cartão até o primeiro </div>, então o cartão não pode ter div aninhado. Para testar a casca, use o Client puro.

In the code:
- app/nucleo/servicos/resolver.py: lote() e _descritores
- app/nucleo/texto.py: _renderizar com lru_cache
- app/nucleo/templates/ui/_componentes/carregando.html, static/ui/ui.js (naoCarregou), static/ui/ui.css (.carregando)
- app/nucleo/tests/__init__.py (ClienteNavegador), tests/test_lote.py (CascaTest)
