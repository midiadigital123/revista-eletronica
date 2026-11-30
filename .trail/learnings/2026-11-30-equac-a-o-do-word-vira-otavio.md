---
title: "Equação do Word vira LaTeX entre cifrões no seed: objeto de equação e negrito são lidos, o resto para com erro"
author: Otavio
date: 2026-11-30
branch: integ/f2-mt-outras
id: l-d0004c9f
scope: repo
status: active
src: agent
touches:
  - scripts/docx_infografico.py
  - app/nucleo/tests/test_seed_infograficos.py
---

## Decided
O Word de MT traz equações de duas formas: objeto de equação (OMML), que o conversor ignorava e deixava um buraco no texto ("ele deve identificar que . Calculando"), e texto em negrito (`6 ∙ x = 180 ∙ 15`). Em 30/11 o usuário pediu todas no mesmo padrão, LaTeX entre cifrões. O conversor lê o OMML (fração vira `\dfrac`, `∙` vira `\cdot`) e converte negrito só de dígitos, x e operadores com "=" no meio. Estrutura que não conhece (raiz, potência, índice) para com erro em vez de sumir.

## Tried and ruled out
- Converter toda conta em texto comum: "12 x 1 008" do item 1 é prosa, não equação, e o espaço de milhar quebraria a fórmula.
- Corrigir só o JSON à mão: uma nova carga a partir do Word perderia a equação de novo.

## Watch out
- O conversor não avisa sozinho de equação que nem é lida: confira o `diff` do seed contra o Word quando chegar um novo.
- Fração do tamanho do Word pede `\dfrac`; `\frac` sai pequena.

In the code: latex(), EQUACAO e SIMBOLOS em scripts/docx_infografico.py; test_seed_mt_outras em app/nucleo/tests/test_seed_infograficos.py.
