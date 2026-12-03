---
title: "Migração que compara texto da ficha com texto do template precisa comparar só as palavras, porque a ficha grava quebra de linha do Windows"
author: Otavio
date: 2026-12-03
branch: feat/f2-textos-cliques
id: l-d4ffb0c4
scope: repo
status: active
src: agent
---

## Decided
Quando uma migração de dados decide algo pelo texto, como "o campo já começa com a seção do template?", ela compara os dois lados com os espaços normalizados (só as palavras). Os campos de texto gravados pela ficha da revista guardam `\r\n`, que é o que o navegador manda no textarea. O texto do template sai normalizado para `\n`.

## Tried and ruled out
Comparar com `startswith` puro. Na 8002, um infográfico salvo pela ficha falhou na comparação e recebeu o texto do template na frente, e o modal ficou com o parágrafo repetido. Os testes passavam porque o diálogo de exemplo tinha um parágrafo só: o `\r\n` só pesa quando o texto comparado tem quebra de linha.

## Watch out
- Uma migração de dados não tem volta (reverse noop). Antes de aplicar, simule a regra no banco real e conte quantos registros ela muda.
- Imprima os pks que mudaram, para alguém conferir à mão.
- Para reparar: o valor de antes está no último registro do simple-history, porque essas migrações não gravam histórico.

In the code: migração `0038_infografico_textos_tarefas` (`_norm`); teste `Migracao0038Test.test_campo_com_crlf_que_ja_comeca_com_o_dialogo_fica`. D-323.
