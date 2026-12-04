# Cartões de infográfico recolhíveis — Plano de implementação

> **Para agentes:** SUB-SKILL: superpowers:executing-plans (nativo). Passos com checkbox (`- [ ]`).

**Goal:** Os cartões "Avaliação e Currículo – Alfa" e "– Outras Etapas" do passo Infográficos da ficha da revista viram recolhíveis: fechados ao carregar a página, abertos de forma independente (os dois podem ficar abertos).

**Architecture:** `<details>` nativo dentro do `<c-card>` de cada infográfico (sem JS de abrir/fechar, sem `name` = sem acordeão exclusivo). O "Abrir prévia" fica fora do `<summary>` (link dentro de botão é inválido) e é posicionado por CSS no canto do cartão, visível com o cartão fechado. O `trocar()` do autosave passa a copiar o `open` dos `<details id>` para o HTML novo, para o envio de imagem (que redesenha `#infograficos`) não fechar o cartão em que a pessoa está.

**Tech Stack:** Django templates + django-cotton, CSS (`static/ui/telas/revista.css`), JS do autosave, Playwright.

**Spec:** pedido do usuário em 04/12 (print do cartão Alfa): "rolagem muito grande"; ambos fechados ao carregar; pode abrir os dois ao mesmo tempo.

## Context

O passo Infográficos tem até 2 cartões longos (4 blocos, grade de 12 etapas, 4 tarefas com imagem). A página fica com rolagem enorme. Recolher os cartões aplica divulgação progressiva (Nielsen #8): o título e a prévia ficam à vista; o resto abre por clique.

## Global Constraints

- Fluxo git (D-226/D-263): trabalhar na worktree `../revista-express-trabalho`, `git switch -c feat/inf-recolhivel integ/inf-recolhivel` (a `integ/inf-recolhivel` sai da `main`). Merge na `integ` com testes verdes; na `main` só com o "ok" do usuário.
- Reaproveitar o padrão "Recolhível" do design system (`<details>` + `<summary>`, marcador nativo ▸/▾); nenhum ícone novo (não existe chevron em `cotton/icone.html`).
- Textos em PT-BR. E2E só mexe em revista que o próprio teste criou (já é o caso dos specs tocados).
- `state.md` (D-324) e `kanban.md` (K-069) atualizados no mesmo turno de cada evento; último commit da leva só com eles.

## Ciclo de vida (operação × controle × teste)

| Operação | Controle | Teste |
|---|---|---|
| Abrir cartão | clique/Enter/Espaço no `<summary>` (título) | E2E: abre os dois, os dois ficam abertos |
| Fechar cartão | mesmo `<summary>` | E2E: fecha um, o outro segue aberto |
| Inversa obrigatória? | abrir ↔ fechar é o mesmo controle nativo; nada é criado no banco (o estado não persiste: recarregar = fechado, por pedido do usuário) | — |

## Estado × ações

| Estado | Ações visíveis |
|---|---|
| Fechado (ao carregar) | abrir (título ▸), Abrir prévia |
| Aberto | fechar (título ▾), Abrir prévia, editar campos |
| Sem permissão / arquivada | abrir/fechar e prévia iguais; campos `disabled` (como hoje) |
| Envio de imagem (redesenha `#infograficos`) | cartão continua aberto (Task 2) |
| Sem infográfico | estado vazio atual (`vazio.html`), sem mudança |

## Review Focus

1. Envio da imagem de uma tarefa com o cartão aberto → cartão continua aberto (Task 2, E2E).
2. Os dois abertos ao mesmo tempo → nenhum fecha o outro (sem atributo `name` no `<details>`; Task 1 teste Django + E2E).
3. Passo desligado continua escondendo o bloco (`.inf-card:has(...)` segue valendo: é seletor de descendente) — E2E existente "desligar Progressão" cobre.
4. Ctrl+F no navegador acha texto dentro do cartão fechado (Chrome abre o `<details>` sozinho) — conferência manual na Task 3.
5. Tab: "Abrir prévia" vem antes do título no DOM; ordem aceitável (prévia → título → campos) — conferência manual na Task 3.

---

### Task 1: Cartão em `<details>` fechado (template + CSS + teste Django)

**Files:**
- Modify: `app/nucleo/templates/ui/parciais/revista_infograficos.html:16-147`
- Modify: `app/nucleo/static/ui/telas/revista.css:61-67`
- Test: `app/nucleo/tests/test_ui_revista.py` (perto de `test_infograficos_um_cartao_por_ativo_com_12_etapas_e_4_itens`, linha ~370)

**Interfaces:**
- Produces: em cada cartão, `<details class="inf-recolher" id="{{ n }}-recolher">` (sem `open`, sem `name`) com `<summary class="inf-cab"><h3 id="{{ n }}-titulo">…</h3></summary>` e o conteúdo em `<div class="inf-corpo">`. `.inf-card` mantém a classe e o `aria-labelledby`. O botão de prévia ganha `class="inf-previa"` e fica antes do `<details>`.

- [ ] **Step 1: Teste que falha** — `test_infograficos_recolhidos_ao_abrir` (com os dois infográficos ativos, alfa e outras):
  ```python
  html = self.abrir().content.decode()
  self.assertEqual(html.count('<details class="inf-recolher"'), 2)
  self.assertNotRegex(html, r'<details class="inf-recolher"[^>]*\b(open|name)\b')
  self.assertRegex(html, rf'<summary class="inf-cab">\s*<h3 id="inf-{inf.pk}-titulo">')
  ```
- [ ] **Step 2:** `docker compose run --rm app python manage.py test nucleo.tests.test_ui_revista -k recolhidos` → FAIL.
- [ ] **Step 3: Template.** Dentro do `<c-card tag="article" class="inf-card" …>`: o `<c-botao … class="inf-previa">Abrir prévia</c-botao>` primeiro; depois `<details class="inf-recolher" id="{{ n }}-recolher"><summary class="inf-cab"><h3 …>{{ inf.get_tipo_display }}</h3></summary><div class="inf-corpo">` + o `fieldset.inf-passos` e as 4 `section.inf-bloco` atuais, sem mudança + `</div></details>`. Some o `<header class="inf-cab">`. Atualizar o comentário do topo (cartão fechado ao abrir a página; o `trocar` preserva o aberto).
- [ ] **Step 4: CSS** (`revista.css`, bloco "Infográficos"):
  - `.inf-card { position: relative; }`
  - `.inf-previa { position: absolute; top: 1.25rem; right: 1.5rem; }` (ajustar no navegador para alinhar com o título)
  - `.inf-cab` vira o summary: `cursor: pointer; padding-right: 9rem;` (não usar `display:flex`, que some com o marcador ▸); `.inf-cab h3 { display: inline; font-size: 1rem; font-weight: 600; }`; `.inf-cab:hover h3` sublinhado como `.recolhivel > summary:hover`.
  - `.inf-corpo { display: flex; flex-direction: column; gap: 1.5rem; margin-top: 1.5rem; }` (o gap do `.card` não alcança o conteúdo do details)
  - `.inf-card > .inf-bloco` → `.inf-corpo > .inf-bloco`.
- [ ] **Step 5:** rodar o teste do Step 2 e `nucleo.tests.test_ui_revista` inteiro → PASS (os testes de ordem e de `class="card inf-card"` seguem valendo).
- [ ] **Step 6: Commit** `feat(revista): cartões de infográfico recolhíveis, fechados ao abrir`.

### Task 2: Envio de imagem não fecha o cartão aberto

**Files:**
- Modify: `app/nucleo/static/ui/componentes/autosave.js:51-61` (`trocar`)
- Test: `app/e2e/tests/infografico.spec.ts`, `app/e2e/tests/helpers.ts`

**Interfaces:**
- Consumes: `details[id]` da Task 1.
- Produces: regra genérica do `trocar`: `<details id>` aberto antes da troca continua aberto depois. Helper `abrirCartao(cartao: Locator): Promise<void>`.

- [ ] **Step 1: Implementar** antes do `velho.replaceWith(novo)`:
  ```js
  // O redesenho (ex.: imagem do infográfico) não fecha o <details> que a pessoa abriu.
  for (const d of velho.querySelectorAll("details[open][id]")) novo.querySelector(`#${CSS.escape(d.id)}`)?.setAttribute("open", "");
  ```
- [ ] **Step 2: E2E** — no teste do infográfico, depois do envio da imagem da tarefa 1 do `outras`: `await expect(outras.locator("details.inf-recolher")).toHaveAttribute("open", "")`.
- [ ] **Step 3: Helper** em `helpers.ts`: `abrirCartao(cartao)` clica no `summary` só se o `details` não tiver `open` e espera `toHaveAttribute("open", "")`. Chamar no início de `infograficoMinimo` e antes de mexer em `outras`/`cartao` nos dois testes de `infografico.spec.ts`.
- [ ] **Step 4: E2E dos requisitos** em `infografico.spec.ts`, logo depois de achar `cartoes`: os dois `details.inf-recolher` sem `open`; `getByLabel("Habilidade destacada")` oculto; "Abrir prévia" visível nos dois; `abrirCartao` nos dois → os dois com `open`.
- [ ] **Step 5:** com o app de pé na 8002: `cd app/e2e && npx playwright test infografico revista-textos` → PASS (precisa de `E2E_ADMIN_USUARIO/E2E_ADMIN_SENHA`; sem eles, registrar "não rodado" no `state.md`).
- [ ] **Step 6: Commit** `fix(autosave): troca de parte preserva <details> aberto; E2E dos cartões recolhíveis`.

### Task 3: Docs, conferência no navegador e registro

**Files:**
- Modify: `docs/telas/design-system.md:107` (linha "Recolhível": acrescentar "cartão longo (infográfico): fechado ao abrir, vários abertos; o `trocar` do autosave preserva o aberto")
- Modify: `state.md` (D-324, Estado atual, Próxima ação, sessão), `kanban.md` (K-069) + `kanban.py`
- Copiar este plano para `docs/superpowers/plans/2026-12-04-infografico-recolhivel.md`

- [ ] **Step 1:** `docker compose run --rm app python manage.py test` → OK (8 pulados sem PDFs).
- [ ] **Step 2: Navegador (8002)** numa revista LP com os dois cartões: carregar → os dois fechados; abrir os dois → abertos juntos; fechar um → o outro segue; enviar imagem de tarefa → segue aberto; Ctrl+F num texto do cartão fechado → abre; Tab passa por prévia e título; Enter/Espaço abre e fecha.
- [ ] **Step 3:** `trail check` → sem conflito.
- [ ] **Step 4: Commits** — docs; por último `docs: atualiza state.md e kanban.md`. Merge `feat/inf-recolhivel` → `integ/inf-recolhivel`; na `main` só com o "ok".

## Verificação

- Django: `nucleo.tests.test_ui_revista` (novo `test_infograficos_recolhidos_ao_abrir`) e suíte inteira.
- E2E: `infografico.spec.ts` (fechados ao carregar, abrir os dois, imagem mantém aberto) e `revista-textos.spec.ts` (usa `infograficoMinimo`).
- Manual na 8002: roteiro da Task 3 Step 2.

Tempo estimado: ~45 min (template/CSS 15, autosave + E2E 20, docs/registro 10).
