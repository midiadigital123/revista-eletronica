---
title: "MT não tem Fechamento das tarefas: as duas seções ficam no template só com o título, e só elas aceitam corpo vazio"
author: Otavio
date: 2026-11-30
branch: integ/f2-mt-outras
id: l-defefac8
scope: repo
status: active
src: agent
touches:
  - app/nucleo/texto.py
  - app/nucleo/templates_texto.py
  - app/nucleo/migrations/0035_textos_f2_mt.py
  - app/templates_seed/2026/f2-mt.hbs
---

## Decided
Em 30/11 a Pedagógica disse que MT não tem "Fechamento das tarefas" (Alfa nem Outras Etapas). O usuário propôs deixar as duas seções no template de MT, vazias, para preencher rápido se mudarem de ideia. Elas ficam só com o título, e a validação libera corpo vazio apenas nessas duas, em todo F2 (a validação é por fascículo, não por componente; LP continua com os textos). A página F2 não mostra o bloco quando o corpo é vazio.

## Tried and ruled out
- Remover as duas seções só de MT: a lista de seções do F2 vale para todo template, e o usuário queria o campo lá.
- Espaço ou texto-curinga no corpo: esconde a regra em vez de declará-la.

## Watch out
- Seção vazia no editor por seção saía com 2 linhas em branco a mais e quebrava o teste de ida e volta dos seeds; o editor agora escreve só o título.
- A cópia da revista guarda só o corpo, sem o título: migração que compara cópia com texto do seed tem de comparar o corpo. Cópia igual ao texto antigo é apagada (a revista passa a seguir o template); cópia editada fica.

In the code: SECOES_OPCIONAIS em app/nucleo/texto.py; form_para_corpo em app/nucleo/templates_texto.py; app/nucleo/migrations/0035_textos_f2_mt.py; app/templates_seed/2026/f2-mt.hbs.
