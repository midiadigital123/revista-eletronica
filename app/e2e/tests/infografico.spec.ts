// Passo Infográficos da ficha da revista (fase 3 do F2). Parceiro "E2E Infográfico …" próprio (D-225) com
// cortes de 2EF e 5EF LP: a cascata cria os 2 cartões (Alfa e Outras Etapas). O Alfa fica no mínimo (3 passos
// desligados e a habilidade); o Outras Etapas é preenchido inteiro (textos, grade, 4 itens com imagem). A
// prévia mostra o tour e a imagem da tarefa 1; desligar "Progressão" tira o bloco da prévia.
// A matriz Demonstração não tem 2EF: a Situação fica em 5 de 6, só com essa pendência (o 6 de 6 está no
// revistaPropria). Preparo de painel.spec.ts (criar_demo --ano 2026 e o superusuário e2e); o limpar.ts
// apaga tudo no fim (D-224). LP nasce preenchido pelo seed dos Word (D-298): cada valor gravado aqui difere do
// seed, porque o autosave só grava o que muda.
import { expect, test } from "@playwright/test";
import { CAPA, abrirCartao, alpinePronto, entrar, fichaComTemplates, infograficoMinimo, liberarBloqueio, preencher, salvarInfografico } from "./helpers";

const QUINTO = "5º ano do Ensino Fundamental";
// Títulos fixos dos passos (models/revista.py::TITULOS_PASSO, D-323).
const [DESCRITOR, HABILIDADES, PROGRESSAO, TAREFAS] = [
  "Descritor", "Descrição das habilidades na BNCC", "Progressão da habilidade na BNCC", "Tarefas por nível de complexidade",
];

test("infográficos: 2 cartões, Outras Etapas inteiro, prévia com tour e imagem, desligar Progressão", async ({ page }) => {
  const erros: string[] = [];
  page.on("pageerror", (e) => erros.push(e.message));
  const salvar = (acao: () => Promise<unknown>) => salvarInfografico(page, acao);

  await entrar(page);
  const { revista } = await fichaComTemplates(page, "Infográfico", ["2EF LP", "5EF LP"]);
  const cartoes = page.locator(".inf-card");
  await expect(cartoes.locator("h3")).toHaveText(["Avaliação e Currículo – Alfa", "Avaliação e Currículo – Outras Etapas"]);
  const outras = cartoes.nth(1);

  // D-324: os dois cartões vêm fechados (título e prévia à vista) e abrem juntos, sem um fechar o outro.
  const recolher = cartoes.locator("details.inf-recolher");
  await expect(recolher).toHaveCount(2);
  for (const r of await recolher.all()) await expect(r).not.toHaveAttribute("open");
  await expect(outras.getByLabel("Habilidade destacada", { exact: true })).toBeHidden();
  await expect(cartoes.getByRole("link", { name: /Abrir prévia/ })).toHaveCount(2);
  for (const link of await cartoes.getByRole("link", { name: /Abrir prévia/ }).all()) await expect(link).toBeVisible();
  await abrirCartao(cartoes.nth(0));
  await abrirCartao(outras);
  await expect(cartoes.nth(0).locator("details.inf-recolher")).toHaveAttribute("open", "");

  // 1. Alfa no mínimo.
  await infograficoMinimo(page, cartoes.nth(0));

  // 2. Outras Etapas inteiro: habilidade e os 3 textos, a grade (2 marcas, código e texto) e os 4 itens.
  // D-323: um bloco por passo, na ordem do tour; cada bloco tem o seu "Texto do botão +".
  await salvar(() => preencher(outras.getByLabel("Habilidade destacada", { exact: true }), "Habilidade E2E das outras etapas."));
  const blocos = outras.locator("h4.inf-bloco-titulo"); // o h4 da grade (Referencial por etapa) não é bloco
  await expect(blocos).toHaveText([DESCRITOR, HABILIDADES, PROGRESSAO, TAREFAS].map((t, i) => `${i + 1} ${t}`));
  for (const [bloco, valor] of [
    [DESCRITOR, "Descritor E2E."],
    [HABILIDADES, "Habilidades E2E."],
    [PROGRESSAO, "Progressão E2E."],
    [TAREFAS, "Tarefas E2E."],
  ]) {
    const campo = outras.getByRole("region", { name: bloco, exact: true }).getByLabel("Texto do botão +", { exact: true });
    await salvar(() => preencher(campo, valor));
  }
  // D-301/D-303: o seed junta a habilidade do 5º ano e a marca do 9º ano à de cima; soltar o elo mostra os campos.
  // O checkbox do elo é sr-only: clica-se no elo (o label pai), como a pessoa faz.
  for (const rotulo of ["Juntar a habilidade de 4EF e 5EF", "Juntar a marca de 8EF e 9EF"]) {
    const elo = outras.getByLabel(rotulo, { exact: true });
    await expect(elo).toBeChecked();
    await salvar(() => elo.locator("..").click());
    await expect(elo).not.toBeChecked();
  }
  await salvar(() => outras.getByLabel(`Marca: ${QUINTO}`).selectOption("I"));
  await salvar(() => outras.getByLabel("Marca: 9º ano do Ensino Fundamental").selectOption("C"));
  await salvar(() => preencher(outras.getByLabel(`Código: ${QUINTO}`), "EF05LP01"));
  await salvar(() => preencher(outras.getByLabel(`Texto: ${QUINTO}`), "Texto E2E do 5º ano."));
  for (const n of [1, 2, 3, 4]) {
    const tarefa = outras.getByRole("group", { name: `Tarefa ${n}`, exact: true });
    await salvar(() => tarefa.locator("input[type=file]").setInputFiles({ ...CAPA, name: `item-${n}.png` }));
    await expect(tarefa.locator("img.inf-miniatura")).toBeVisible(); // a imagem troca o passo inteiro
    await expect(outras.locator("details.inf-recolher")).toHaveAttribute("open", ""); // D-324: a troca não fecha o cartão
    await salvar(() => tarefa.getByLabel("Etapa", { exact: true }).selectOption("1EF")); // o seed não usa 1EF: muda e grava
    await salvar(() => preencher(tarefa.getByLabel("Descritor", { exact: true }), `D0${n}`));
  }
  const tarefa1 = outras.getByRole("group", { name: "Tarefa 1", exact: true });
  await salvar(() => preencher(tarefa1.getByLabel("Texto alternativo"), "Imagem E2E da tarefa 1"));

  // 3. Capa: só a matriz (sem 2EF) fica pendente.
  await page.setInputFiles("#arquivo-capa", CAPA);
  await expect(page.locator("#arquivos img.revista-capa")).toBeVisible();
  const situacao = page.locator("#situacao");
  await expect(situacao).toContainText("5 de 6 prontos");
  await expect(situacao.locator(".revista-checklist > li", { hasText: "Infográficos" })).toHaveAttribute("data-ok", "");
  await expect(situacao.locator(".revista-checklist li li")).toHaveText(["A matriz não tem a etapa: 2EF."]);
  const previa = `/preview/${revista}/f2/outras/`;
  await expect(outras.getByRole("link", { name: /Abrir prévia/ })).toHaveAttribute("href", previa);
  await liberarBloqueio(page);

  // 4. Prévia: o tour passa pelos 4 passos; o + da tarefa 1 abre o dialog com a imagem.
  await page.goto(previa);
  const f2 = page.locator("#revista");
  await expect(f2).toHaveClass(/svg-tour/);
  const titulo = f2.locator(".svg-tour__title");
  const principal = f2.locator(".svg-tour__actions .svg-tour__btn--primary");
  for (const passo of [DESCRITOR, HABILIDADES, PROGRESSAO, TAREFAS]) {
    await principal.click(); // Iniciar tour, depois Próximo
    await expect(titulo).toHaveText(passo);
  }
  await expect(page.locator("#f2-progressao")).toHaveCount(1);
  await page.reload(); // o dialog abre da visão geral (o tour acima terminou em Tarefas)
  await page.locator("#f2-btn-action-tarefa-1").focus(); // teclado: o clique no <g> do SVG não chega
  await page.keyboard.press("Enter");
  const dialogo = page.locator("#dlg-tarefa-1");
  await expect(dialogo).toBeVisible();
  const imagem = dialogo.getByRole("img", { name: "Imagem E2E da tarefa 1" });
  await expect.poll(() => imagem.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBeGreaterThan(0);
  await page.keyboard.press("Escape");
  await expect(dialogo).toBeHidden();
  // D-323: cada modal do + é só o campo do bloco, com o título fixo.
  await expect(page.locator("#dlg-descritor")).toContainText(DESCRITOR);
  await expect(page.locator("#dlg-descritor p")).toHaveText(["Descritor E2E."]);
  await expect(page.locator("#dlg-tarefas p")).toHaveText(["Tarefas E2E."]);

  // 5. Desligar "Progressão" na ficha: o bloco e o passo saem da prévia.
  await page.goto(`/ui/revista/2026/${revista}/`);
  await alpinePronto(page);
  await abrirCartao(outras); // recarregar fecha os cartões (D-324)
  await salvar(() => outras.getByLabel("Progressão", { exact: true }).uncheck());
  await expect(situacao).toContainText("5 de 6 prontos");
  await liberarBloqueio(page);
  await page.goto(previa);
  await expect(f2).toHaveClass(/svg-tour/);
  await expect(page.locator("#f2-habilidades")).toHaveCount(1);
  await expect(page.locator("#f2-progressao")).toHaveCount(0);
  for (const passo of [DESCRITOR, HABILIDADES, TAREFAS]) {
    await principal.click();
    await expect(titulo).toHaveText(passo);
  }
  expect(erros).toEqual([]);
});

// D-305: em MT o bloco Tarefas é por nível. Parceiro "E2E Infográfico MT …" próprio, com corte de 5EF MT (só o
// cartão Outras Etapas). A ficha troca Etapa e Descritor pela Habilidade; a prévia mostra o texto ao lado das
// barrinhas e o + abre o modal "Nível 1".
test("infográfico de MT: tarefas por nível com o texto da habilidade", async ({ page }) => {
  const erros: string[] = [];
  page.on("pageerror", (e) => erros.push(e.message));
  await entrar(page);
  const { revista } = await fichaComTemplates(page, "Infográfico MT", ["5EF MT"], "Demonstração", "MT");
  const cartao = page.locator(".inf-card").first();
  await expect(cartao.locator("h3")).toHaveText("Avaliação e Currículo – Outras Etapas");
  await abrirCartao(cartao);
  const tarefa1 = cartao.getByRole("group", { name: "Tarefa 1", exact: true });
  await expect(tarefa1.getByLabel("Etapa", { exact: true })).toHaveCount(0);
  await expect(tarefa1.getByLabel("Descritor", { exact: true })).toHaveCount(0);
  await salvarInfografico(page, () => preencher(tarefa1.getByLabel("Habilidade", { exact: true }), "Habilidade E2E de MT."));
  await liberarBloqueio(page);

  await page.goto(`/preview/${revista}/f2/outras/`);
  await expect(page.locator("#f2-tarefas")).toContainText("Habilidade E2E de MT.");
  await page.locator("#f2-btn-action-tarefa-1").focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#dlg-tarefa-1")).toContainText("Nível 1");
  expect(erros).toEqual([]);
});
