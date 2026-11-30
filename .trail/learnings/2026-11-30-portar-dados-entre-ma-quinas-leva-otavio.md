---
title: "Portar dados entre máquinas leva o nucleo e a mídia por um zip, com usuário pelo username, e nunca toca em auth"
author: Otavio
date: 2026-11-30
branch: feat/portar-banco
id: l-2230cfaa
scope: repo
status: active
src: agent
touches:
  - docs/docker.md
  - kanban.md
  - state.md
---

## Decided
Em 30/11 o usuário pediu comandos para limpar e preencher o banco sem tocar nos usuários, para portar dados entre máquinas. Escolheu os dois jeitos: arquivo exportado e seeds do repositório. Virou três comandos (exportar, limpar, preencher). O zip leva os dados do nucleo e a pasta media, porque o banco só guarda o caminho das imagens. As FKs de usuário viajam como username, então o id do usuário pode ser outro na máquina de destino. Sem botão na tela B: é operação de infraestrutura, como criar_usuarios; a pergunta ficou aberta no state.md.

## Tried and ruled out
pg_dump cru: leva os usuários, quebra os ids de usuário entre máquinas e não leva a mídia. Limpar só com DEBUG ligado: o uso é entre máquinas, inclusive produção; a trava é o --confirmar.

## Watch out
- TRUNCATE não dispara o trigger de template_versao (só INSERT), mas dentro de uma transação com FKs adiadas pendentes (todo TestCase) ele falha com "pending trigger events". Por isso o limpar faz SET CONSTRAINTS ALL IMMEDIATE antes e DEFERRED depois.
- Usuário ausente no destino: o DeserializationError traz o DoesNotExist em __context__, não em __cause__.
- app/media é a mesma pasta em todas as stacks do compose da worktree (bind mount de ./app). Rodar limpar_banco numa stack de teste apaga a mídia real da outra.
- O Bloqueio fica fora da exportação (expira em 30 s).

In the code:
app/nucleo/servicos/portabilidade.py (exportar, preencher, preencher_seeds, limpar), app/nucleo/management/commands/{exportar_banco,limpar_banco,preencher_banco}.py, app/nucleo/tests/test_portabilidade.py, docs/docker.md. Decisão D-320 no state.md.
