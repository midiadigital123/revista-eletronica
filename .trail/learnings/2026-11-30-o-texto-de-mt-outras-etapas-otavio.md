---
title: "O texto de MT Outras Etapas entra do Word como veio, mesmo igual ao do Alfa e citando o 3º ano; a dúvida fica como pendência"
author: Otavio
date: 2026-11-30
branch: feat/f2-mt-outras
id: l-b021cd93
scope: repo
status: active
src: agent
touches:
  - README.md
  - app/nucleo/tests/test_carregar_infograficos.py
  - app/nucleo/tests/test_cascata_infografico.py
  - app/nucleo/tests/test_seed_infograficos.py
  - app/nucleo/tests/test_templates_texto.py
  - app/templates_seed/2026/f2-mt.hbs
  - docs/regras-de-negocio.md
  - scripts/docx_infografico.py
---

## Decided
Em 30/11 chegou o Word de MT Outras Etapas. O "Agora é com você" dele é idêntico ao do Alfa (cita "estudantes do 3º ano" e "Referencial Curricular da Rede"). O usuário escolheu copiar como está para `fechamento-outras` de MT e registrar a pendência para a Pedagógica confirmar, como já foi feito no Alfa (D-312).

## Tried and ruled out
- Copiar sem os 2 últimos parágrafos (o do 3º ano): o usuário preferiu o texto literal do Word.
- Não mexer no fechamento e carregar só o infográfico: o texto genérico antigo continuaria em MT Outras.

## Watch out
- O "-" da progressão do Word (1EF–3EF de MT Outras) não é marca válida: o conversor o transforma em vazio (etapa sem marca, cinza). Sem isso a carga para na validação do `EtapaForm`.
- A migração só troca `fechamento-outras` se o texto ainda for o antigo do seed; edição feita na tela ou na revista fica.

In the code: scripts/docx_infografico.py (converter_mt), app/nucleo/migrations/0035_fechamento_mt_outras.py, app/templates_seed/2026/f2-mt.hbs, app/templates_seed/2026/infograficos/mt-outras.json.
