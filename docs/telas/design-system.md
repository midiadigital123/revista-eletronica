# Design system das telas B (referência obrigatória do time)

Telas do dia a dia como páginas próprias no Django, com o visual do editor React (D-183), HTMX servido localmente (D-186). Código de referência: a `main` (telas integradas, reforma de UX U0–U10, exclusão E0–E5 e S6–S9; lista e status em `docs/telas/telas-b.md`). Protótipo de referência: grade de cortes (`app/nucleo/cortes.py`, `urls/cortes.py`, `templates/ui/cortes.html`, `tests/test_ui_cortes.py`).

Caminhos abaixo relativos a `app/nucleo/`, salvo `editor/` (só leitura).

## 1. Arquivos por tela

| O quê | Onde |
|---|---|
| Rotas | `urls/ui_<tela>.py`, incluído em `urls/__init__.py` sob `/ui/<tela>/` (uma linha `include` por tela, como `ui_usuarios`). |
| Regra reaproveitada | módulo comum fora do admin (ex.: `cortes.py`) ou `servicos/`; o admin passa a importar dele. Nunca copie a regra. |
| Templates | `templates/ui/<tela>/*.html` (página) e `templates/ui/parciais/<tela>_*.html` (fragmentos HTMX) |
| Testes | `tests/test_ui_<tela>.py` |
| Ficha da tela | `docs/telas/fichas/<tela>.md` |
| CSS só da tela | `static/ui/telas/<tela>.css`, carregado no `{% block cabeca %}`; só o que é da tela. Componente que serve a 2+ telas vai para `static/ui/ui.css` (e o include para `templates/ui/_componentes/`). |

Telas e rotas (nomes `ui_<tela>`; ações `ui_<tela>_<acao>`):

| Tela | Módulo | URL | Rota principal |
|---|---|---|---|
| Painel (T23) | `ui_painel` | `/painel/<ano>/` | `painel` |
| Validar (T24, Validado de T21) | `ui_validar` | `/ui/validar/<ano>/` | `ui_validar` |
| Variáveis (T17), aba de Projetos | `ui_variaveis` (só redireciona) e `ui_projeto` (a aba) | `/ui/projeto/ano/<ano>/variaveis/` | `ui_variaveis` |
| Projeto (T15/T16) | `ui_projeto` | `/ui/projeto/ano/<ano>/` (lista), `/ui/projeto/<pk>/` | `ui_projeto_lista`, `ui_projeto` |
| Templates (T12–T14) | `ui_templates` | `/ui/templates/<ano>/` | `ui_templates` |
| Matrizes (T09–T11) | `ui_matriz` | `/ui/matriz/<ano>/` | `ui_matriz` |
| Revista (T21) | `ui_revista` | `/ui/revista/<ano>/<pk>/` (a lista `/ui/revista/<ano>/` só redireciona à aba Lista de Projetos) | `ui_revista_editar` |
| Impresso (T26/T27) | `ui_impresso` | `/ui/impresso/<ano>/` | `ui_impresso` |
| Lotes (T18/T19), hoje "Atribuir matriz…" e "Atribuir template…" da aba Lista | `ui_lotes` e `ui_projeto` (`ui_projeto_massa`) | `/ui/lotes/<ano>/matriz/`, `.../template/` (só redirecionam; o POST antigo ainda grava) | `ui_lotes_matriz`, `ui_lotes_template` |
| Anos e Abrir ano (T03), Configurar o ano (T05–T07) | `ui_anos` | `/ui/anos/`, `/ui/anos/<ano>/` | `ui_anos`, `ui_ano` |
| Excluir e desativar (D-205) | `ui_excluir` | `/ui/excluir/<modelo>/<pk>/` | `ui_excluir`, `ui_parceiro_ativo` |
| Usuários (S9, D-216 a D-218) | `ui_usuarios` | `/ui/usuarios/` | `ui_usuarios` |
| Entrar, sair, criar senha (D-212, D-216) | `conta` | `/conta/entrar/`, `/conta/sair/`, `/conta/senha/<uid>/<token>/` | `entrar`, `sair`, `password_reset_confirm` |

- Cortes é a aba Cortes do hub Projetos: `/ui/projeto/ano/<ano>/cortes/` (rota `cortes`, montada em `urls/ui_projeto.py`). `/cortes/<ano>/` (`cortes_antiga`) só redireciona; as rotas de gravação da grade ficam em `urls/cortes.py` (`cortes_celula`, `cortes_novo_parceiro`, `cortes_renomear_parceiro`).
- O Painel B ocupa `/painel/<ano>/` (rota `painel`; `urls/ui_painel.py` é incluído em `painel/` antes de `urls/painel.py`). O painel no estilo do admin saiu; `/painel/<ano>/validar/` (`painel_validar`) continua para quem chega pelo admin. O lote do painel B vai a `ui_validar`.
- A rota principal recebe o ano (`<int:ano>/`) quando a tela é por ano. A navegação usa `{% if ano %}{% url "ui_<tela>" ano.ano %}{% else %}{% url "ui_<tela>_inicio" %}{% endif %}`; a rota `_inicio` redireciona ao ano mais recente. Nenhum link de navegação cai no admin.

## 2. Casca e contexto

- `{% extends "ui/base.html" %}`, blocos `titulo`, `cabeca`, `conteudo`.
- Menu de até 5 itens (U6): Painel, Projetos, Matrizes, Templates e Impresso. O item Impresso só aparece para quem tem `marcar_impressa` (perfis Impresso e Admin, D-220); os outros perfis chegam à tela pelo Painel ou pelo link "Tela do impresso" da revista (`templates/ui/base.html:39`). O botão "Admin" do cabeçalho só aparece para superusuário (`base.html:44`); o link "Usuários", ao lado de "Sair", só com `auth.change_user` (`base.html:45`, D-210); os wireframes das fichas mostram o cabeçalho de um perfil comum. `secao` marca o item: Validar marca Painel; `cortes`, `variaveis`, `revistas` e `lotes` marcam Projetos; `anos` não marca nenhum e destaca o seletor; `usuarios` marca o link "Usuários" do cabeçalho.
- Ano: o context processor `nucleo/contexto.py:ano_atual` dá `ano_ctx` (kwarg `ano`, objeto da página, sessão ou o mais recente) e `trocas_ano` (mesma rota e query no outro ano; em detalhe, o equivalente do mesmo parceiro ou a lista do ano). Grava `request.session["ano"]`; as rotas `_inicio` usam `ano_da_sessao`.
- Cabeçalho de página: `<header class="pagina-cab"><div><h1>…</h1><p class="mudo">…</p></div><div class="acoes">…</div></header>` (`editor/src/projetos/ListaProjetos.tsx:31-34`).
- Página de detalhe (um item de uma lista): o caminho de volta é `<a class="mudo voltar" href="…">‹ Lista</a>` logo acima do cabeçalho, não um botão nas ações (matriz, MEC, revista, projeto, editor de template).
- Ações do cabeçalho: ir a outra tela = `.btn-ghost` ("Ver painel de 2026"); ação desta tela = `.btn-outline`; a principal = `.btn`.
- Já carregados pela base, nesta ordem e todos com `defer`: `ui/ui.css`, `ui/htmx.min.js` (2.0.4, local), `ui/ui.js`, SortableJS 1.15.6 (jsDelivr), `ui/componentes.js`, `ui/componentes/seletor-ano.js` (U9), `ui/componentes/autosave.js` (U3), `ui/componentes/tabela-rolavel.js` (U10a) e Alpine.js `@alpinejs/csp` 3.14.9 (jsDelivr). Fonte Inter local. Favicon: `ui/favicon.png` (a árvore amarela, fundo transparente, D-215), ligado nas cascas com `<head>` próprio: `base.html`, `entrar.html`, `senha_definir.html` e `senha_pronto.html`.
- **CDN (D-199):** liberada para libs novas, sempre com versão exata, `integrity` (SRI sha384) e `crossorigin="anonymous"`. Hash: `curl -sL URL | openssl dgst -sha384 -binary | openssl base64 -A`.
  - `sortablejs@1.15.6/Sortable.min.js`: `sha384-HZZ/fukV+9G8gwTNjN7zQDG0Sp7MsZy5DDN6VfY3Be7V9dvQpEpR2jF2HlyFUUjU`
  - `@alpinejs/csp@3.14.9/dist/cdn.min.js`: `sha384-zaqGaLZBjCeXCLnYyKyAJrDaZcsW8AqZN7iDmFDw3TzHJvhjMckT1H52jWWza0w8`
- **Alpine (D-195):** só o build CSP. Todo `x-data` aponta para um componente registrado com `Alpine.data` em `static/ui/componentes.js`, no evento `alpine:init`; no HTML, só propriedade ou chamada de método (sem expressão inline). O HTMX continua nas telas que já o usam; o Alpine cuida só de estado local (modal, linha nova, edição inline, status do salvamento).

## 3. Tokens (copiados do editor)

Todos em `static/ui/ui.css` `:root`. Origem:

| Token | Editor |
|---|---|
| `--background`, `--foreground`, `--card`, `--primary(-foreground)`, `--secondary(-foreground)`, `--muted(-foreground)`, `--destructive`, `--warning`, `--warning-bg`, `--border`, `--input`, `--ring` | `editor/src/index.css:134-156` |
| `--sucesso` (o verde do ✓: status ok, validado, copiado) | o `text-green-700` dos selos do editor |
| `--tag-azul`, `--tag-azul-bg`, `--tag-lilas`, `--tag-lilas-bg` (pílulas de categoria `.tag-*`) | próprios das telas B: matiz com croma ≤ 0.06 no texto e 0.018 no fundo, para separar colunas sem competir com os Padrões 01–04 (a cor saturada continua só nos Padrões e no âmbar). Texto a ~7:1 sobre o fundo |
| `--radius` e derivados (`-md`, `-lg`, `-xl`) | `editor/src/index.css:123-129`, `:162` |
| `--padrao-1..4` (cores dos padrões) | `editor/src/index.css:15-18` |
| `--ease-saida`, animação `entra` | `editor/src/index.css:25-37` |
| `--font-sans` (Inter Variable) | `editor/src/index.css:88-89`; arquivos em `static/ui/fontes/` (de `@fontsource-variable/inter` 5.3.0) |
| `--font-mono` | pilha do sistema (o editor usa a do Tailwind). Só o `table.diff` do difflib usa (alinha as colunas). Desde o U10d, `code`, variáveis, texto da seção e frase de confirmação ficam em Inter, com fundo `--muted` marcando o código (DESIGN.md: nenhuma fonte mono) |

Cores fora dos tokens só onde o admin/preview já fixou: faixa vermelha `#b00020`, variável vazia `#fde68a`/`#713f12`, diff verde/amarelo/vermelho.

## 4. Componentes (classes em `ui.css`; includes em `templates/ui/_componentes/`)

| Componente | Quando usar | Como |
|---|---|---|
| Botão | ação principal (1 por área) / secundária / terciária / destrutiva | `.btn`, `.btn-outline`, `.btn-ghost`, `.btn-destrutivo`; tamanhos `.btn-sm`, `.btn-lg` (`components/ui/button.tsx`) |
| Campo | rótulo + controle + ajuda/erro | `.campo > label + .input/.textarea/.select + .ajuda/.erro`; erro também em `aria-invalid="true"` |
| Seletor de ano | cabeçalho da base (só ela inclui) | `_componentes/anos.html`: popover nativo + Alpine `seletorAno` (`static/ui/componentes/seletor-ano.js`) |
| Abas | partes da mesma tela (Templates F1/F2/Matrizes/Variáveis) | `<nav class="abas"><a aria-current="page">`; a aba é a URL (`?aba=`), não estado em JS |
| Tabela | listas curtas | `.tabela-caixa > table.tabela` |
| Tabela rolável | tabela que pode ficar mais larga ou mais alta que a tela (grade de Cortes, Variáveis, Painel, lista de Projetos, Padrões do ano): cabeçalho e 1ª coluna presos, rolagem só dentro da caixa, nunca na página | `<div class="tabela-rolavel" x-data="tabelaRolavel"><table class="tabela">`; a 1ª coluna leva `.fixa` (th do thead e das linhas); o componente liga `data-rolou-esq` / `data-rolou-dir` (scroll + ResizeObserver; sem rolagem, nada) e o CSS mostra a sombra da borda daquele lado em 180 ms; variantes `.grade-caixa` (altura da grade), `.tabela-densa` (linhas baixas) e `.tabela-padroes` (dentro de card, sem borda própria) |
| Tabela densa | painel, listas longas: linhas baixas, cabeçalho e 1ª coluna `.fixa` presos | `.tabela-rolavel.tabela-densa > table.tabela` (`x-data="tabelaRolavel"`); `.num` alinha números; `.quebra` deixa quebrar |
| Grade editável | planilha de células (cortes, variáveis), cada célula salva sozinha (autosave) | `form.grade > .tabela-rolavel.grade-caixa > table.tabela` (`x-data="tabelaRolavel"`; ver `parciais/cortes_grade.html`) |
| Lista + detalhe | navegar itens e editar um (matriz → descritores, revista → seções) | `.lado-a-lado > nav.lista + section.detalhe`; o item ativo com `aria-current`; o detalhe vem por HTMX |
| Duas colunas | editor + preview ao vivo | `.duas-colunas` |
| Modal | confirmação curta, formulário pequeno sem sair da tela | `<dialog class="dialogo" id="x"><header><h2>…</h2><p class="mudo">…</p></header>…<footer><button data-fechar class="btn btn-outline">Cancelar</button>…</footer></dialog>` + `<button data-abrir="x">`; `.dialogo-largo` para diff |
| Modal de impacto (U2) | gravação que tira o “Validado” de revistas; nunca checkbox "Confirmo" | O form sem `confirmar_impacto` não grava e volta com `{% include "ui/_componentes/impacto.html" with form_id=… acao=… perdem=… %}` (componente Alpine `impacto`): abre sozinho, lista as revistas, "<Ação> e tirar Validado" (`.btn-destrutivo`) reenvia com `confirmar_impacto=on`; Cancelar/Esc volta os campos com `data-original` e o foco. Na view: `form.pedir_confirmacao(perdem)` (`ImpactoForm.modal = True`) ou `servicos/impacto.perdem_validado(gravar, revistas)` |
| Renomear inline (U5) | nome de parceiro (grade de Cortes) e de matriz; nunca `<details>` nem modal | `{% url … as url %}{% include "ui/_componentes/nome_inline.html" with nome=… %}` dentro de um form `campoAuto` (o `data-url` do componente troca a rota). Texto + lápis "Renomear <nome>"; Enter ou sair do campo salva pelo protocolo do autosave (impacto, 422), Esc volta o nome. Na view: `responder_campo(request, form=form_de_um_campo(Form, "nome", …), …)` |
| Diff antes/depois | o que mudou (impresso, seção desatualizada, validar) | `difflib.HtmlDiff(...).make_table` → `table.diff` (já estilizado); ou `.diff-lado` com `<div><h3>Antes</h3>…</div><div><h3>Depois</h3>…</div>`, trechos em `.diff-velho`/`.diff-novo` |
| Faixa vermelha | lacuna que impede a revista de sair completa (D-116). Na página da revista (U8b) não: lá a única lista é a coluna Situação, com ○ neutro | `{% include "ui/_componentes/faixa.html" with texto=… url=… rotulo=… %}` |
| Variável vazia | `{{nome}}` sem valor no texto | `<span class="variavel-vazia">{{nome}}</span>` (o `texto.renderizar` já gera); variável preenchida: `.variavel` |
| Status ✓/falta | célula de pendência | `{% include "ui/_componentes/status.html" with ok=… url=… titulo=… %}` |
| Barra de salvar | form longo: contador de alterações à esquerda, ações à direita, fixa no rodapé | `.barra-salvar > span.mudo + .btn` |
| Confirmação forte | ação irreversível ou de grande impacto (reimportar matriz, descartar cópias) | `{% include "ui/_componentes/confirmar.html" with nome=… codigo=… texto=… erro=… %}` + botão `data-confirmado`; o form no servidor confere o texto |
| Só leitura | perfil sem permissão de escrita | `{% include "ui/_componentes/so_leitura.html" with texto="Só leitura: … Para editar, peça …" %}` |
| Mensagens | resultado de ação (Django `messages`) | já na base (`#mensagens`); fragmento HTMX que grava inclui `{% include "ui/_componentes/mensagens.html" with oob=True %}` |
| Toast | erro de rede/servidor do HTMX (automático) ou aviso efêmero | `uiToast("texto", "erro")` (`static/ui/ui.js`) |
| Estado vazio | lista sem itens. Ensina: o título diz o que falta, o texto diz a causa e o que fazer, o botão faz a ação só para quem tem `perms`; o Impresso vê o texto que diz quem faz, sem botão | `{% include "ui/_componentes/vazio.html" with titulo=… texto=… url=… rotulo=… %}`; `abrir="dlg-…"` para abrir um modal, `mais=True` para o ícone +. O botão chega pronto para a ação: o "+ Novo projeto" da Lista vazia vai a Cortes com `?novo=1`, que abre a linha do parceiro novo com o foco no nome (U10d, `linhaNova` com `data-abrir-ao-carregar`) |
| Badge | contagem, rótulo curto | `.badge`, `.badge-secundario`, `.badge-contorno`, `.badge-alerta`, `.badge-erro` |
| Tag (pílula de categoria) | valor de categoria numa célula: matriz, componente, versão, "6 tópicos". Uma cor por coluna, sempre a mesma | `.tag` (neutra: fundo branco e fio), `.tag-azul` (matriz), `.tag-lilas` (componente LP/MT). Aviso continua em `.badge-alerta` ("sem matriz"). Corta com reticências acima de 18rem: ponha o nome inteiro no `title` |
| Contagem (balão) | número de pendências ao lado de um selo | `<span class="contagem" role="img" aria-label="8 pendências" title="8 pendências: …">8</span>` (âmbar, como o contador do painel); sem pendência, `.contagem.contagem-ok` com o ✓ em cinza e `aria-label="Sem pendências"`. Plural com `pluralize`, nunca "(s)" |
| Botão-ícone | ação de linha numa tabela (preview, baixar, editar, excluir) | `a.btn-icone` / `button.btn-icone` com SVG lucide inline (`aria-hidden="true"`), `aria-label` com a ação e o alvo ("Baixar zip de SAESE · LP") e `title` curto ("Baixar zip"). Quadrado de 32px, traço 1.75; a coluna fica à direita (`text-align: right`, `width: 1%`) |
| Ação em massa sem alvo | botão da barra que precisa de linha marcada | `data-precisa-marca` + `disabled title="Marque ao menos um parceiro"` no servidor quando nada vem marcado; `lotes.js` liga e desliga ao marcar. O servidor continua recusando o envio vazio |
| Carregando | pedido HTMX demorado | `hx-indicator` + `{% include "ui/_componentes/girando.html" with id=… %}` (`svg.girando.htmx-indicator`); o alvo com `.alvo-htmx` (ou `.detalhe`) e `hx-indicator` nele esmaece |
| Link da linha | nome na 1ª coluna que abre o item (painel, matrizes, templates, revistas, variáveis) | `a.link-linha` (sublinhado discreto que escurece no hover) |
| Link de texto | link no meio de uma frase ("usado por 2", "Limpar", "O que mudou") | `a.link` |
| Voltar | detalhe → lista de cima | `a.mudo.voltar` "‹ Lista" acima do `.pagina-cab` (matriz, MEC, template, Ano). Com dois níveis (projeto, revista): `nav.mudo.voltar.pj-trilha` com o mesmo "‹" (`aria-hidden`) antes do 1º link |
| Recolhível | conteúdo secundário longo (diff do validar, legenda das variáveis) | `<details class="recolhivel"><summary>…</summary>…</details>`; cartão longo (infográfico da ficha, D-324): `<details class="inf-recolher" id=…>` fechado ao abrir a página, sem `name` (vários abertos), ação do cartão fora do `summary`; o `trocar` do autosave preserva o `open` dos `<details id>` redesenhados |
| Caixa de erro | lista de pendências/erros dentro de um card (pendências da revista, prévia do template) | `.caixa-erro` com `<ul>` |
| Só leitura nativo | form inteiro sem permissão | `<fieldset disabled>`: os campos ganham o fundo de só leitura |
| Modal com form | o HTMX troca o form inteiro do modal | `<dialog class="dialogo"><form>…</form></dialog>` (o `form` vira a coluna do modal) |

### Componentes de template (django-cotton, D-270 e D-271)

Os componentes mais usados são arquivos em `app/nucleo/templates/cotton/` e entram na tela como tag
`<c-nome>`. Cada um gera exatamente as classes do `ui.css`; o CSS não mudou. Tela nova usa a tag, não a
classe: `nucleo/tests/test_componentes_cotton.py` falha se a marcação crua voltar (as exceções ficam
nomeadas no teste, com o motivo) e trava o HTML de cada componente.

| Tag | Gera | Props | Slots |
|---|---|---|---|
| `<c-pagina-cab>` | `header.pagina-cab` | `titulo`, `acoes_class` | padrão (abaixo do h1), `titulo` (com marcação), `acoes` |
| `<c-card>` | `section.card` | `titulo`, `titulo_id`, `tag`, `class`, `oculto` | padrão, `descricao`, `lateral` |
| `<c-campo>` | `div.campo` + `label` | `rotulo`, `para`, `:erros`, `dica`, `class` | padrão (o controle), `rotulo`, `ajuda` |
| `<c-badge>` | `span.badge` | `variante` (secundario, contorno, alerta, erro), `class` | padrão |
| `<c-aviso>` | `div.aviso` ou `p.aviso` | `variante` (erro, alerta), `tag`, `class` | padrão |
| `<c-botao>` | `button.btn` ou `a.btn` (com `href`) | `variante` (outline, ghost, destrutivo), `tamanho` (sm, lg), `href`, `type`, `class` | padrão |
| `<c-abas>` + `<c-aba>` | `nav.abas` + links | `rotulo`; `href`, `atual` | padrão |
| `<c-icone>` | `svg` de traço 24 × 24 | `nome`, `espessura` (padrão 2) | — |
| `<c-modal>` | `dialog.dialogo` | `id`, `titulo`, `titulo_id`, `class` | padrão, `titulo`, `descricao`, `rodape` |
| `<c-botao-icone>` | `a.btn-icone` ou `button.btn-icone` com o ícone dentro | `icone`, `rotulo` (obrigatório: vira `aria-label`), `dica`, `href`, `type`, `class` | — |
| `<c-voltar>` | `a.mudo.voltar` com o sinal ‹ | `href` | padrão (o texto) |
| `<c-input>` | `input.input` | `:erros`, `erro_id`, `:editavel`, `trava`, `class` | — |
| `<c-select>` | `select.select` | as mesmas do `<c-input>` | padrão (as `<option>`) |
| `<c-textarea>` | `textarea.textarea` | as mesmas do `<c-input>` | padrão (o texto) |

```html
<c-pagina-cab titulo="Usuários">
  <p class="mudo">Quem entra no sistema e em qual grupo.</p>
  <c-slot name="acoes"><c-botao href="{% url 'ui_usuarios_novo' %}">Novo usuário</c-botao></c-slot>
</c-pagina-cab>
<c-campo rotulo="Nome" para="id_nome" :erros="form.nome.errors">{{ form.nome }}</c-campo>
```

Ícones (`<c-icone nome="…" />`, D-272). O tamanho vem do CSS de quem contém (`.btn svg`, `.aviso svg`…);
ícone novo é mais um ramo em `cotton/icone.html` e uma linha aqui. Um teste falha se a tela usar nome que não existe.

| Nome | Uso | Nome | Uso |
|---|---|---|---|
| `abrir-fora` | abre em nova aba | `imagem` | arquivo de imagem |
| `ajustes` | configurações | `info` | recado neutro |
| `alerta` | aviso (triângulo) | `lapis` | renomear |
| | | `desligar-link` | elo solto entre duas etapas (referencial do F2) |
| `alerta-circulo` | erro ou atenção | `link` | link de acesso |
| `baixar` | download | `lista` | lista (editor) |
| `busca` | procurar | `lixeira` | excluir |
| `cadeado` | só leitura, bloqueio | `mais` | adicionar |
| `chave` | senha | `ok-circulo` | sucesso, validada |
| `check` | feito, em dia | `pasta` | estado vazio |
| `circulo` | passo ainda aberto | `relogio` | aguardando |
| `clipe` | arquivo anexado | `usuario-ok` | reativar usuário |
| `copiar` | copiar, duplicar | `usuario-x` | desativar usuário |
| `enviar` | upload, reimportar | `fechar` | remover, fechar |

Controles (`<c-input>`, `<c-select>`, `<c-textarea>`, D-274): o estado vai em props, não em `{% if %}` na tag.
`:erros="form.nome.errors"` não vazio põe `aria-invalid="true"` e, com `erro_id="nome-erro"`, o `aria-describedby`;
condição composta vai como texto (`erros="{% if a or b %}1{% endif %}"`). `:editavel="pode_gravar"` falso trava com
`disabled`, ou com `readonly` se `trava="readonly"`. A prop é positiva porque `:editavel="not x"` não funciona no
cotton; variável ausente do contexto deixa o campo editável, então a view tem de mandar a permissão.
Widget de form do Django leva a classe por `nucleo.widgets.classe_css(widget)`, nunca escrita à mão na view.

Modal (`<c-modal>`): abre com `data-abrir="id"` num botão e fecha com `data-fechar` (`static/ui/ui.js`). Sem
`titulo` é só a casca, para o form que o HTMX troca inteiro e traz o próprio cabeçalho (`parciais/matriz_form.html`).

Regras ao escrever ou mudar um componente:

- Toda prop tem valor padrão no `<c-vars>` (`titulo=""`): prop sem padrão herda a variável de mesmo nome da página.
- Atributo condicional não entra na tag do componente (`{% if x %} disabled{% endif %}`): vira prop, ou a marcação fica crua, como exceção nomeada no teste.
- `<c-botao>` sem `type` é `type="button"`; para enviar o form, `type="submit"`.
- Atributo do Alpine com dois-pontos leva dois (`::disabled="ocupado"`); `@click` e `x-*` passam direto.
- Cada tag `{% … %}` fica inteira numa linha. Formatador automático quebra a tag e o Django deixa de lê-la (`.prettierignore` cobre `app/nucleo/templates/`).
- Custo: 40 a 50 µs a mais por uso em relação à classe crua (medido em laço de 1.000).

### Estados dos controles (U10b)

| Estado | Como |
|---|---|
| Foco | `.btn`, `.input`, `.select`, `.textarea`: borda e anel de 3px em `--ring`; os demais (`.btn-icone`, `.alca`, links): `outline` 2px em `--ring`, `outline-offset` 2px; área de soltar: `:focus-within` |
| Hover | `--btn-hover` por variante (cada uma troca só o fundo); `.btn-icone` e `.alca` ganham fundo `--muted`; 120–150 ms com `--ease-saida` |
| Desligado | `:disabled` ou `[aria-disabled="true"]`: opacidade 0,5 e cursor `not-allowed`, sem `pointer-events: none` (o `title` precisa aparecer); em `<a>`, o servidor tira o `href` |
| Carregando | `aria-busy="true"`, posto pelo `autosave.js` no campo em envio e no `ordenavel`: cursor `progress` e o `girando.html`; o status diz "Salvando…" |
| Entrada | `[data-linha-nova]`, popover, modal e mensagens: `animation: entra 120ms var(--ease-saida)`; cada estado do status do autosave entra com `transition: opacity 180ms` a partir do `@starting-style`; o `prefers-reduced-motion` global corta tudo |

### Profundidade (U10d)

Flat Rule do DESIGN.md: a única sombra é a `--shadow-xs`. Modal e popover usam a receita do card (`var(--shadow-xs), 0 0 0 1px` foreground a 10%); toast, segmento ativo e a barra do detalhe do Impresso, só `--shadow-xs`. A sombra da borda da `.tabela-rolavel` é indicador de rolagem, não profundidade.

## 5. HTMX

- Página inteira = GET normal. HTMX só para trocar um pedaço: detalhe da lista, preview, linha salva, filtro.
- Fragmentos em `templates/ui/parciais/<tela>_<pedaco>.html`; a mesma view devolve o fragmento ao HTMX e a página inteira ao resto (o link funciona sem JS e ao recarregar): `return pagina_ou_parcial(request, "ui/<tela>/x.html", "ui/parciais/<tela>_y.html", ctx)` (`nucleo.ui_bloqueio`). Ela põe `Vary: HX-Request` (sem isso o Voltar do navegador mostra só o fragmento de uma URL empurrada) e `e_htmx` trata a restauração de histórico do htmx (`HX-History-Restore-Request`) como página inteira.
- Região viva (`aria-live`) fica fora do `hx-target`: uma região recém-inserida não é anunciada. Copie o texto para ela no `htmx:afterSwap` (ver `ui/painel/painel.html`).
- Filtro que troca o corpo a cada `change`: `hx-sync="this:replace"` no form (a resposta velha não sobrescreve a nova).
- Atributos: `hx-get`/`hx-post` + `hx-target="#id"` + `hx-swap="innerHTML"` (padrão) ou `outerHTML` para trocar o próprio elemento; `hx-push-url="true"` quando o fragmento muda o "onde estou" (item da lista ativo); a lista leva `data-lista` e `ui.js` marca o link ativo (`aria-current`) e põe o foco no título do detalhe novo (sem `aria-live` no detalhe inteiro); `hx-trigger="input changed delay:400ms"` para preview ao vivo (o mesmo debounce do admin).
- CSRF: a base põe `hx-headers='{"X-CSRFToken": …}'` no `<body>`; todo `hx-post` já vai com o token. Forms comuns seguem com `{% csrf_token %}`.
- Erro 4xx/5xx: o HTMX não troca o alvo; `ui.js` mostra um toast. Erro de validação esperado: responda 200 com o fragmento e os erros nele.
- Depois de gravar: página inteira → `redirect` (PRG). Fragmento → 200 com o fragmento novo + mensagens `oob`; para ir a outra página use o header `HX-Redirect`.

### Autosave por campo (U3)

Campo sem impacto salva sozinho; com impacto, o modal do U2 abre antes de gravar. Servidor: `nucleo/ui_autosave.py`, `responder_campo(request, *, form, gravar, revistas, titulo)` (valida, simula com `perdem_validado` e grava ou devolve o impacto). `form_de_um_campo(Form, campo, valor, instance=…)` reaproveita o form inteiro trocando um campo só. Cliente: `static/ui/componentes/autosave.js` (`campoAuto` no `<form>`, `saida` em `_componentes/status_salvo.html`, no cabeçalho). Página que também grava por botão passa o texto parado: `{% include "ui/_componentes/status_salvo.html" with ocioso="…" %}` (ex.: Ano, onde os Padrões têm Salvar). A instrução "salva sozinho" fica só no status, não se repete no parágrafo da tela.

Sair com campo sujo (D-223): clicar num link, num gatilho HTMX ou num botão de outro form com campo sujo em foco ou não salvo abre o diálogo "Alterações não salvas" (componente `sairSemSalvar`, no `status_salvo.html`): Salvar e sair (passa pelo modal de impacto, se houver), Descartar e sair, Continuar editando. O campo fica "segurado" enquanto o diálogo está aberto (o blur do `showModal` não salva). Voltar/Avançar, fechar e recarregar a aba seguem com o aviso nativo do `beforeunload`, que o navegador não deixa trocar.

- POST: `campo`, `valor`, `original` (o que a tela tinha), `confirmar_impacto`, `form_id` e a sessão de bloqueio; `[data-linha]` manda também a linha inteira (passo, cor, tarefa); `Accept: application/json`.
- `200 {"ok": true, "salvo_em": "10:15"}` (+ `valor` normalizado, `id` da linha criada, `removida`).
- `200 {"ok": false, "impacto": {"titulo", "perdem": [str], "afetadas": int, "html"}}`: não gravou; `html` é o `_componentes/impacto.html`, inserido no form. Confirmar reenvia o campo com `confirmar_impacto=on`; Cancelar/Esc volta o valor gravado e o foco.
- `422 {"ok": false, "erros": [str]}`: erro embaixo do campo, status "Não salvo: corrija o campo marcado".
- `409 {"ok": false, "conflito": str}`: bloqueio perdido (o `com_bloqueio` responde JSON a quem pede JSON) → o form inteiro vira só leitura com o nome de quem edita. Dentro de `[data-trava-linha]` (planilha de Variáveis, U10d), o 409 é o projeto daquela linha aberto por outra pessoa: só a linha fica só leitura, com o texto do conflito (o nome de quem edita) embaixo da célula; o resto da planilha segue editável e "Tentar de novo", quando grava, destrava a linha.
- `409` com `atual` (conflito otimista pelo `original`: grade de Cortes e, desde o U10d, a planilha de Variáveis, que não tem bloqueio de página): a rota compara o `original` com o valor gravado e, se diferem, não grava; a tela mostra o conflito ("agora: …") e "Tentar de novo" manda o `atual` como `original`, sobrescrevendo de propósito. O `200` traz o `valor` normalizado, para o próximo `original` bater com o banco.
- `403`: sem permissão (só leitura, como no 409 de bloqueio).
- Marcação: `<form x-data="campoAuto" id="…" data-url="…">`; ancestral com `data-url`/`data-prefixo` troca a rota e tira o prefixo do formset; `[data-manual]` fica de fora (linha nova que ainda grava pelo botão). O aviso ao sair (`beforeunload`) só dispara com envio pendente ou com erro.
- U8b: `200` pode trazer `trocar: {id: html}` (o cliente troca essas partes da página: o que a gravação mudou fora do campo, como a Situação da revista). `responder_campo(…, simular=, modal=)`: `simular` roda na simulação no lugar do `gravar` (ex.: arquivo, só o sha256); `modal` é contexto extra do modal e o torna obrigatório (ex.: `copias`/`frase` de "descartar N cópia(s)"); os campos com `name` dentro do modal vão junto ao confirmar.
- Arquivo: `<div x-data="arquivoSoltar" data-soltar data-max="<bytes>" data-tipo="SVG">` com `label.soltar-area > input[type=file].sr-only` dentro do form `campoAuto`: soltar ou clicar envia o arquivo em `valor`; acima de `data-max` o erro aparece sem enviar. Ver `parciais/revista_arquivos.html`.
- Eventos no campo: `autosave:salvo` (`detail.valor`), `autosave:falhou`, `autosave:cancelado` (para `nomeInline` e `arquivoSoltar`).

### Linha nova e ordem (U4)

- Tabela editável não termina em linha vazia (formset com `extra=0`). `linhaNova` (`static/ui/componentes.js`): `<div x-data="linhaNova" data-total="id_<prefixo>-TOTAL_FORMS">` com `<template data-molde>` (o `empty_form`, com `__prefix__`), o alvo `[data-linhas]` e o botão `[data-abrir-linha]` "+ Adicionar <coisa>". A linha nasce no fim com o foco no 1º campo; o botão "Incluir <coisa>" da linha (ou Enter) grava pelo POST da página; Esc ou "Descartar" tira a linha e devolve o foco ao botão. Sem `data-total` (Cortes), o molde é um form próprio.
- Ordem não se digita. Linha nova vai para o fim: `proxima_ordem(qs)` (`ui_autosave.py`). Etapa segue a lógica escolar (`ordem_escolar` em `models/cadastro.py`, mantida por `Etapa.save` e `Etapa.delete`: todo EF antes do EM; no mesmo ensino, pela série) e não se arrasta; componente segue o código.
- Reordenar (descritores da MEC, tarefas): `ordenavel` (`static/ui/componentes/autosave.js`) em `<ul|ol x-data="ordenavel" id="…" data-ordem-url="…/reordenar/">` com filhos `[data-id]` e `_componentes/ordem.html` (alça `.alca` do SortableJS + "Mover para cima/baixo" para o teclado). Servidor: `reordenar(request, qs, revistas=…, titulo=…)` grava 1…N pelo protocolo do autosave (impacto, 409 do bloqueio); 422 se `ids` não for exatamente o conjunto atual. Erro ou Cancelar no modal voltam a ordem gravada.

### Configurações e zona de perigo (U9)

- Ajuste raro da página (ex.: intervalo mínimo da MEC) fica num popover nativo atrás de um botão outline "Configurações" no cabeçalho: `<div x-data="popoverSob">` com `popovertarget` no botão (`x-ref="botao"`) e o painel `.popover-config` (`popover`, `x-ref="painel"`, `@toggle="alternou"`). O campo dentro salva sozinho (`campoAuto`); o modal de impacto abre por cima do popover.
- Ação destrutiva sai do topo e vai para o fim, em `.zona-perigo` (título, o que se perde e o botão `btn-destrutivo` suave). A confirmação forte (digitar o código, D-181) continua na página seguinte.

## 6. Bloqueio de edição (onde o admin usa `BloqueioAdminMixin`)

`nucleo/ui_bloqueio.py`, mesma regra e mesmo serviço do admin (`servicos/bloqueio.py`, D-080, D-081, D-121):

```python
@require_http_methods(["GET", "POST"])
@login_required
@com_bloqueio(lambda request, pk: get_object_or_404(Projeto, pk=pk), lambda u: u.has_perm("nucleo.change_projeto"))
def projeto(request, pk): ...   # usa request.pode_gravar
```

- `obter_alvo` devolve o objeto travado (Projeto, Template ou MatrizEtapaCC; revista trava o projeto) ou `None` para não travar (arquivado: a view mostra só leitura).
- GET de página: quem pode gravar adquire; quem não consegue vê o aviso "Somente leitura: Ana está editando…" e `request.pode_gravar = False`.
- GET HTMX: não adquire; vale a sessão que o `bloqueio.js` manda em todo pedido HTMX.
- POST: sem permissão → 403; confere com `conferir_na_transacao` e roda a view na mesma transação; perdeu → "Não salvo: você perdeu o bloqueio…" e recarrega. Redirect (ou `HX-Redirect`) libera.
- Template: `{% include "ui/_componentes/bloqueio.html" %}` dentro do `<form>` que grava, depois do `{% csrf_token %}`, fora de qualquer `hx-target`.
- Página restaurada do bfcache (Voltar/Avançar) recarrega (`bloqueio.js`, `pageshow` com `persisted`, D-222): o `pagehide` já liberou o bloqueio daquela sessão e o `renovar` nunca readquire. O GET novo adquire outro (o mesmo usuário assume, D-191). Teste: `e2e/tests/bfcache.spec.ts`.
- Lotes (várias entidades por POST) não usam o decorador: pulam os travados com `bloqueio.quem_bloqueia` e listam os pulados (D-121), como `admin/lote.py`. O selo "Em edição por …" vem de `lotes.em_edicao(projetos, usuario)`, que ignora o bloqueio do próprio usuário (D-221).
- Teste com `TransactionTestCase` e dois `Client` (ver `tests/test_ui_base.py`).

## 7. Permissões e mensagens

- Login obrigatório: `@login_required` (`LOGIN_URL = "entrar"`, D-212) (anônimo vai ao login das telas B (`/conta/entrar/`)).
- Mesmas permissões do admin equivalente: ver sem permissão → 403; sem permissão de escrita → só leitura (campos `readonly`/`disabled`, sem botão de salvar) e POST → 403.
- Mensagens em PT-BR, causa + correção, sem "Opa": "Não salvo: <causa>. <o que fazer>." / "Nada foi gravado: corrija os erros marcados." / "Só leitura: <por quê>. Para editar, <como>."
- Ícones: SVG inline do Lucide (o mesmo do editor), `aria-hidden="true"`, sempre com texto ao lado.

## 8. Testes de navegador (Playwright)

- `app/e2e/playwright.config.ts` roda todo spec em dois projetos: `chromium` (1280×720, o padrão) e `desktop-1440` (1440×900, U10d). Um `npx playwright test` cobre as duas larguras; a regra é 0 pulados (sem as `E2E_*` os specs pulam em silêncio).
- Antes de mexer num campo, `alpinePronto(page)` (`tests/helpers.ts`): espera o `DOMContentLoaded` (o Alpine e o Sortable vêm do jsDelivr, com o cache vazio a cada contexto) e depois o `data-estado=""` do status. Gravou: espere `Salvo às \d` visível, não só presente.
- Painel B: filtro e contador trocam o corpo por HTMX; use `filtrarPainel`/`filtrarFalta`, que esperam o form velho sair antes da próxima ação.
- Fim de spec que abriu página com bloqueio: `liberarBloqueio(page)` (o mesmo POST do `sendBeacon`; fechar o contexto não dispara o `pagehide`, e a próxima execução abriria só leitura por até 30 s).
- Spec só grava no que criou (D-225): `parceiroComProjeto`, `revistaPropria` e `matrizPropria` criam o dado "E2E …"; o `limpar_e2e` o apaga no fim (D-224). Detalhes em [`docs/e2e.md`](../e2e.md).
