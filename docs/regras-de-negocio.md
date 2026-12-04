# Regras de negócio vigentes — revista-express

Data: 2026-11-11. Branch de referência: `main` (`1601c93`); F2 (seções 6.2, 6.4 e 6.6) na `integ/f2-gerado`, fase 4.

Este documento lista **só a regra que vale hoje** no sistema Django (`app/nucleo`) que gera as revistas de resultados (fascículos F1 e F2) por parceiro e ano. Não conta a história do projeto. Detalhes de tabelas, variáveis e telas ficam nos documentos linkados.

## Como ler

- Cada regra é uma linha curta, com a fonte entre parênteses.
- `D-xxx` = decisão vigente no `state.md`. Decisão substituída não aparece; aparece a que a substituiu.
- `arquivo:linha` = onde o código garante a regra (caminho a partir da raiz do repositório).
- `learning` = arquivo em `.trail/learnings/` (citado pelo assunto).
- Quando decisão e código divergem, **vale o código**, e a divergência está na seção 10.
- **[não implementado]** marca regra decidida que o código ainda não cumpre.

Documentos que este texto não repete:

| Assunto | Documento |
|---|---|
| Tabelas, FKs compostas, restrições do banco | [`docs/modelo-er.md`](modelo-er.md) |
| Lista e uso das variáveis dos templates | [`docs/variaveis.md`](variaveis.md) |
| Formato da revista impressa (InDesign) | [`docs/design-revista-impressa.md`](design-revista-impressa.md) |
| Telas fora do admin e o que ainda é só admin | [`docs/telas/telas-b.md`](telas/telas-b.md), fichas em [`docs/telas/fichas/`](telas/fichas/) |
| Padrões visuais e protocolo de autosave | [`docs/telas/design-system.md`](telas/design-system.md) |
| Contrato do sistema antigo (Node/Mongo, aposentado) | [`docs/contrato.md`](contrato.md) |

## Índice

1. [Glossário](#1-glossário)
2. [Ciclo do ano](#2-ciclo-do-ano)
3. [Parceiros, projetos e matriz](#3-parceiros-projetos-e-matriz)
4. [Cortes e padrões](#4-cortes-e-padrões)
5. [Templates, textos e variáveis](#5-templates-textos-e-variáveis)
6. [Revista: ciclo de vida, Validado e impresso](#6-revista-ciclo-de-vida-validado-e-impresso)
7. [Edição concorrente](#7-edição-concorrente)
8. [Perfis e permissões](#8-perfis-e-permissões)
9. [Exclusão](#9-exclusão)
10. [Divergências e pontos em aberto](#10-divergências-e-pontos-em-aberto)

---

## 1. Glossário

| Termo | Significado no sistema | Fonte |
|---|---|---|
| **Ano** | Edição anual (ex.: 2026). Quase todo cadastro pertence a um ano; nada de um ano é sobrescrito pelo seguinte. | D-046, `app/nucleo/models/cadastro.py:11` |
| **Parceiro** | Rede avaliada: estado (GO, SE) ou município (JOINVILLE, SALVADOR). Cadastro **global**, sem ano e sem hierarquia UF → cidade. Nome único. | D-047, `app/nucleo/models/cadastro.py:23` |
| **Parceiro_ano** | O parceiro dentro de um ano. Guarda a **matriz** escolhida (nula até alguém escolher). Um por parceiro × ano. | D-088, D-106, `app/nucleo/models/projeto.py:16` |
| **Projeto** | O trabalho de um parceiro_ano: nome e valores das variáveis. Nasce pela cascata dos cortes. No máximo um **ativo** por parceiro_ano. | D-052, D-061, `app/nucleo/models/projeto.py:66` |
| **Matriz** | Conjunto de descritores e tarefas de um ano. Nome único no ano. | D-057, `app/nucleo/models/matriz.py:11` |
| **Matriz comunitária × própria** | Convenção de uso, não um campo: a "Comunitária" (base SAEGO) serve à maioria dos parceiros; uma matriz própria (CE, ES, JOINVILLE…) nasce duplicando outra e não tem relação de herança com ela. | D-048, D-101, D-113 |
| **MEC** | **M**atriz × **E**tapa × **C**omponente (`MatrizEtapaCC`). Unidade de importação, de bloqueio e do intervalo mínimo. Não é o Ministério. | D-091, `app/nucleo/models/matriz.py:42` |
| **Descritor** | Habilidade avaliada (D01, D02…) dentro de uma MEC, com descrição, pré-requisitos e campos BNCC. Código único na MEC. | `app/nucleo/models/matriz.py:63` |
| **Tarefa** | Linha da escala de um descritor: intervalo `[início, fim)` com texto; pode ter arquivo do item (PDF/PNG/JPG) e texto alternativo. Código nas telas: `D01 100-150`. | D-180, D-181, `app/nucleo/models/matriz.py:88` |
| **Etapa** | Série avaliada no ano (2EF, 5EF, 9EF, 3EM), com `escala_max`. A ordem é derivada do código (EF antes de EM, depois a série). | D-086, `app/nucleo/models/cadastro.py:38-54` |
| **Componente** | Componente curricular do ano (LP, MT). Cada componente com corte gera uma revista. | D-086, D-095 |
| **Padrão / cores** | Faixa de desempenho entre dois cortes. n cortes geram n + 1 padrões (2 a 5). Cada padrão tem cor e nome por ano (`CorPadrao`), com sobrescrita por projeto. | D-050, D-064, D-175 |
| **Corte** | Lista de 1 a 4 valores do parceiro_ano × etapa × componente. A existência do corte diz que o parceiro avalia aquela etapa × componente. | D-049, D-055, `app/nucleo/models/projeto.py:33` |
| **Template e versão** | Texto-modelo por ano × componente × fascículo, guardado em versões numeradas só de inserção. A versão atual é a de maior número. | D-098, D-125, `app/nucleo/models/texto.py:22` |
| **Revista** | Projeto × componente (ex.: GO · LP). Unidade do Validado, da foto do impresso e do zip. | D-095, D-097, `app/nucleo/models/revista.py:25` |
| **Fascículo** | Parte da revista: F1 (escalas e textos) e F2 (infográfico com tour e modais, num SVG gerado pelo servidor). Lista fixa no código. | D-122, `app/nucleo/models/texto.py:11` |
| **Seção** | Bloco `## id` do template. F1: `introducao` (D-296). F2: as 7 de `texto.SECOES["F2"]` (`abertura`, os 4 `passo-*`, `fechamento-alfa`, `fechamento-outras`; D-323). O título dos `passo-*` é fixo (`TITULOS_PASSO`, só leitura no editor); o texto de cada modal ❶–❹ e o fechamento das tarefas são campos do infográfico. A 1ª linha de cada seção é o título. Uma seção editada vira cópia da revista (`RevistaSecao`). | D-111, D-114, D-115, D-139 |
| **Foto** | JSON da revista montada, gravado com o hash. Motivos: `impresso` (clique do Impresso) e `arquivamento`. | D-077, D-151, `app/nucleo/models/revista.py:109` |
| **Validado** | Clique da Pedagógica que grava o hash da revista vista. "Está validada" = hash gravado igual ao hash atual, calculado na hora. | D-074, D-084, `app/nucleo/servicos/validacao.py:20` |
| **Impresso / "Revista Impressa Atualizada"** | Clique do perfil Impresso que grava a foto `impresso` e zera "o que mudou" daquela revista. | D-072, D-077, `app/nucleo/servicos/validacao.py:54` |
| **Intervalo mínimo (passo)** | Distância entre os níveis da régua; gera as linhas vazias. Um campo só, chamado `passo`. | D-091, D-155 |
| **Pendência** | Motivo que bloqueia o Validado (falta matriz, template, dado do infográfico, capa, variável…). | D-112, `app/nucleo/servicos/pendencias.py:88` |

---

## 2. Ciclo do ano

### 2.1 Abrir ano

| Regra | Fonte |
|---|---|
| Só se abre o ano seguinte ao maior existente (2026 → 2027). Ano repetido ou ano com buraco é recusado. | D-148, D-149, `app/nucleo/servicos/abrir_ano.py:68` |
| Banco sem ano: o primeiro ano se abre pela tela (ou `abrir_ano`) e nasce vazio, sem etapas, componentes nem cores; a carga inicial (`carregar_cadastros`) continua valendo. | D-246, `app/nucleo/servicos/abrir_ano.py:83` |
| Abrir ano não tem desfazer: a pessoa digita o ano, sem valor sugerido no campo. | D-165, D-190 |
| Tudo numa transação: se falhar no meio, nada fica. A leitura da origem é um retrato só (REPEATABLE READ). | D-125, D-149, `app/nucleo/servicos/abrir_ano.py:51` |
| Quem abre: quem tem `abrir_ano` (Admin, Pedagógica, Mídias Digitais). Tela: `/ui/anos/`. | D-079, D-192, `app/nucleo/urls/ui_anos.py:40` |

### 2.2 O que o ano novo copia do anterior

| Copiado | Não copiado (nasce em branco) |
|---|---|
| Etapas (com `escala_max`) e componentes | Parceiro_ano (a escolha de matriz) |
| Padrões do ano: cor **e** nome | Cortes |
| Matrizes, com MECs (inclusive `passo`), descritores e tarefas | Projetos, nomes de projeto, valores das variáveis |
| Templates, com a **última** versão virando a versão 1 | Template escolhido em cada fascículo, cópias de seção |
| Caminho do arquivo do item (o mesmo arquivo nos dois anos) | Sobrescritas de passo e de cor do projeto, infográficos, capa, fotos |

Fontes: D-119, D-106, D-085, D-150, D-175, `app/nucleo/servicos/abrir_ano.py:85-106`.

- Cada matriz copiada aponta `duplicada_de` para a matriz de mesmo nome no ano anterior, só para consulta (D-113, D-148, `app/nucleo/servicos/abrir_ano.py:89`).
- Parceiro é global: não precisa ser recriado no ano novo (`app/nucleo/models/cadastro.py:23`).
- No ano novo, nenhuma revista pode ser validada até alguém escolher matriz e templates; nada é atribuído automaticamente (D-106, learning "No ano novo, matriz e template de texto nascem sem escolha").
- Os cortes do ano novo são digitados de novo na grade, sem sugestão do ano anterior (D-119, D-184).
- A etapa do projeto (etapa não canônica apontada para uma canônica, D-276) não passa de ano: o ano novo copia só as etapas das matrizes (D-280, `app/nucleo/servicos/abrir_ano.py:86-92`).
- Variáveis: o botão "Copiar valores do ano anterior" é manual, por projeto, e só preenche as variáveis **vazias** com as do projeto do mesmo parceiro no ano anterior, mesmo arquivado (D-107, `app/nucleo/planilha_variaveis.py:40-62`).

### 2.3 Histórico: nada se perde entre anos

| Regra | Fonte |
|---|---|
| Dados por ano; abrir um ano nunca altera o anterior. | D-046, learning "O banco guarda o histórico de cada ano" |
| Coerência de ano é garantida pelo banco: FK composta impede corte de 2027 com etapa de 2026. | D-090, D-124, learning "Regras que o banco precisa garantir" |
| Toda tabela de negócio tem histórico por registro (django-simple-history), exceto `TemplateVersao` (só inserção, já é o histórico) e `Bloqueio` (efêmero). | D-082, D-093, `app/nucleo/models/texto.py:49`, `app/nucleo/models/controle.py:15` |
| Versões de template só aceitam INSERT: um trigger no banco recusa sempre o UPDATE e recusa o DELETE, exceto na exclusão de template sem uso e no apagar do ano (seção 9). | D-133, D-207, `app/nucleo/migrations/0006_template_versao_so_insert.py:24`, `app/nucleo/migrations/0017_versao_apagavel.py` |
| Quase todas as FKs são PROTECT: apagar algo em uso é recusado pelo banco, não cascateia. | D-129, D-205 |

---

## 3. Parceiros, projetos e matriz

### 3.1 Parceiro

| Regra | Fonte |
|---|---|
| Cidade com projeto próprio é parceiro separado do estado, com matriz e cortes independentes. | D-047, learning "Cidade com projeto próprio é parceiro separado" |
| Criar parceiro: "Nova linha" na aba Cortes de Projetos (`add_parceiro`). O parceiro nasce sem cortes e sem projeto. | D-189, `app/nucleo/urls/cortes.py:51` |
| Renomear parceiro: na aba Cortes (`change_parceiro`). Muda `{{nome_parceiro}}` e o nome inicial do projeto; se tirar o Validado, abre o modal de impacto. | D-202, `app/nucleo/urls/cortes.py:64` |

### 3.2 Projeto

| Regra | Fonte |
|---|---|
| Projeto não herda de outro projeto: aponta para uma matriz (pelo parceiro_ano) e pode ter **cópia local** de uma etapa × componente dela, que vale só para ele. | D-051, D-288, learning "Todo projeto parte da matriz Comunitária" |
| Nasce sozinho quando o parceiro_ano recebe o primeiro corte; ninguém cria projeto à mão. | D-061, `app/nucleo/servicos/cascata.py:79-84`, `app/nucleo/admin/projeto.py:64` |
| Nome inicial: `<nome do parceiro> - NOME DO PROJETO`. Enquanto o nome terminar assim, o Validado fica bloqueado. | D-065, D-093, `app/nucleo/servicos/cascata.py:83`, `app/nucleo/servicos/pendencias.py:99` |
| Um projeto **ativo** por parceiro_ano (restrição do banco). | D-047, `app/nucleo/models/projeto.py:102-105` |
| O projeto guarda: nome, valores das variáveis, sobrescrita de passo por etapa × componente e sobrescrita de cor por padrão. | D-052, D-053, D-060, D-100, `app/nucleo/models/projeto.py:66` |

### 3.3 Arquivamento de projeto

| Regra | Fonte |
|---|---|
| Revista sem corte do seu componente é arquivada; o projeto é arquivado quando todas as revistas dele estão arquivadas (todos os cortes apagados). | D-065, D-117, `app/nucleo/servicos/cascata.py:86-89` |
| Arquivar é sempre efeito da cascata; não há botão "arquivar projeto". | `app/nucleo/admin/projeto.py:67` |
| Projeto arquivado não volta: se o parceiro recebe cortes de novo no mesmo ano, nasce outro projeto com o nome inicial. | D-068, `app/nucleo/servicos/cascata.py:81` |
| As revistas do projeto novo herdam a última foto `impresso` do mesmo componente nos projetos arquivados do mesmo parceiro_ano (`herdada = true`). | D-094, D-135, `app/nucleo/servicos/cascata.py:135-149` |
| O projeto novo herda as etapas do projeto (as não canônicas apontadas) dos projetos arquivados do mesmo parceiro_ano: a mesma linha muda de projeto, com descritores, tarefas, base e foto. Se a base mudou enquanto o projeto esteve arquivado, a revisão em 3 vias abre na revista nova. | D-281, D-285, `app/nucleo/servicos/cascata.py:88-93` |
| Projeto ou revista arquivados ficam congelados: lotes, planilha de variáveis e "Copiar" pulam; o admin abre só leitura. Única exceção: a cascata tira do projeto arquivado as etapas do projeto e as entrega ao projeto novo (D-281). | D-093, D-167, `app/nucleo/lotes.py:39-56`, `app/nucleo/admin/projeto.py:70` |

### 3.4 Matriz

| Regra | Fonte |
|---|---|
| A matriz é escolha do **parceiro_ano** e vale para todos os componentes dele. | D-088, D-101, `app/nucleo/models/projeto.py:19` |
| Escolher matriz: aba Matriz do projeto ou "Atribuir matriz…" em massa na Lista (`change_parceiroano`). Modal se tirar o Validado. | D-102, D-197, `app/nucleo/servicos/matriz.py:18`, `app/nucleo/lotes.py:135` |
| Ajuste na matriz vale para todos os parceiros que a usam. Ajuste só de um projeto é feito na cópia local da etapa ("Editar só neste projeto", aba Matriz do projeto), sem mudar a matriz. Só há uma matriz em uso, a Comunitária. | D-048, D-099, D-288 |
| Exceção nova (ex.: parceiro que mudou no ano): duplicar uma matriz, ajustar a cópia e apontar o parceiro para ela. | D-101, `app/nucleo/urls/ui_matriz.py:162` |
| A cópia guarda a origem (`duplicada_de`, de qualquer ano) e mostra a tabela de diferenças; não herda nada. Apagar a origem só zera o vínculo. | D-113, D-124, `app/nucleo/models/matriz.py:17-24`, `app/nucleo/urls/ui_matriz.py:211` |
| Matriz nova nasce vazia pela tela B ("Nova matriz": ano + nome, exige `add_matriz`) e recebe o conteúdo pelo Reimportar (PDF SAEGO ou XLSX); também nasce por duplicação ou pelo comando `importar_matriz`. MEC nova só nasce por importação ou duplicação. | D-141, D-165, D-210, `app/nucleo/urls/ui_matriz.py` (`nova`) |
| Reimportar substitui só as MECs presentes no arquivo: mantém a linha da MEC (id, histórico e trava), apaga e recria descritores e tarefas. Exige digitar o nome exato da matriz. | D-071, D-141, D-146, D-165, `app/nucleo/servicos/importar_matriz.py:41` |
| Reimportar é recusado se alguém está editando uma das MECs, se a escala máxima do arquivo difere de `Etapa.escala_max` ou se o arquivo passa de 20 MB / não é PDF nem XLSX. | D-146, D-168, `app/nucleo/matriz.py:94-111` |
| A importação descarta os cortes impressos no PDF: o padrão de cada tarefa vem dos cortes do parceiro. | D-059 |
| Linhas "---" do PDF não viram tarefa; as linhas vazias vêm do `passo`. | D-141, D-155 |
| Toda edição da matriz mostra quantas revistas ativas ela afeta (e quais perdem o Validado) antes de gravar. | D-076, D-202, `app/nucleo/servicos/matriz.py:131-157` |
| Revista afetada por uma MEC = revista ativa do componente, cujo parceiro_ano usa a matriz e tem corte naquela etapa × componente. | `app/nucleo/servicos/matriz.py:146` |
| Arquivo do item é da matriz (aparece em toda revista que a usa): PDF, PNG ou JPG até 5 MB, tipo conferido pelos bytes; texto alternativo opcional. | D-180, D-185, `app/nucleo/servicos/arquivos.py:29`, `app/nucleo/matriz.py` (`ItemForm`) |
| Descritor novo, edição de campos e reordenação de descritores e tarefas são pela tela da MEC; a ordem entra na revista (impacto). | `app/nucleo/urls/ui_matriz.py:425`, `app/nucleo/urls/ui_matriz.py:505` |

---

## 4. Cortes e padrões

### 4.1 Validação dos cortes

| Regra | Fonte |
|---|---|
| De 1 a 4 cortes por parceiro_ano × etapa × componente (2 a 5 padrões). | D-050, D-055, `app/nucleo/servicos/cascata.py:31`, CHECK `corte_valores_1a4` em `app/nucleo/models/projeto.py:53` |
| Inteiros, estritamente crescentes. | D-055, `app/nucleo/servicos/cascata.py:33-37` |
| Cada corte estritamente dentro da escala: `0 < corte < escala_max` da etapa. Corte igual a 0 ou ao máximo é recusado. | D-153, `app/nucleo/servicos/cascata.py:38` |
| Escala de 2026: 1EF e 2EF vão a 1000; as demais vão a 500 (valor da etapa, editável no ano). As 4 etapas canônicas (2EF, 5EF, 9EF, 3EM) nascem em `carregar_cadastros`; as outras (1EF, 3EF, 4EF, 6EF, 7EF, 8EF, 2EM) são criadas pela carga quando a planilha Somativas pede. | D-055, D-141, D-278, `app/nucleo/management/commands/carregar_cadastros.py:6`, `app/nucleo/management/commands/importar_cortes.py` |
| Carga de 2026: o corte que falta na planilha de cortes entra como "100, 200, 300" (o relatório do comando lista cada um) e a Pedagógica corrige pela tela; todo parceiro recebe a matriz Comunitária, e o superusuário troca depois. | D-278, `app/nucleo/management/commands/importar_cortes.py` |
| `escala_max` fica só leitura quando a etapa já tem corte ou MEC. | D-168, D-193 |
| Etapa e componente precisam ser do ano do parceiro_ano; linha repetida é recusada. | D-090, `app/nucleo/servicos/cascata.py:26-30` |
| Todos os erros de uma gravação aparecem juntos; um erro, nada grava. | D-135, `app/nucleo/cortes.py:1-7` |
| Não há "intervalo mínimo entre cortes": a regra é só "crescente". O intervalo mínimo (passo) é da régua, não dos cortes. | D-055, D-091 |

### 4.2 Grade de cortes

| Regra | Fonte |
|---|---|
| Cortes são cadastrados no sistema (fonte da verdade); não há importação da planilha de cortes. A planilha de grupos é só exportada. | D-049, D-184 |
| Grade = parceiros × (etapa × componente) do ano. Digitar cria, mudar edita, esvaziar a célula apaga o corte. | D-188, `app/nucleo/cortes.py` |
| Cada célula grava sozinha (autosave). Sem bloqueio de página: conflito otimista pelo valor original (409 se outra pessoa mudou). | D-196, learning "Telas B usam Alpine…", `app/nucleo/urls/cortes.py:106` |
| Quem edita: Admin, Pedagógica e Mídias Digitais (`add_corte` + `change_corte`). Impresso só vê (POST 403). | D-188 |
| Grupo de corte é calculado: por aba etapa × componente, listas de cortes distintas ordenadas corte a corte e numeradas a partir de 1. | D-049, D-056 |

### 4.3 Cascata (cortes → projeto → revistas)

| Regra | Fonte |
|---|---|
| Gravar cortes substitui **todos** os cortes do parceiro_ano pela lista enviada e roda a cascata numa transação só. | D-135, `app/nucleo/servicos/cascata.py:44` |
| Duas cascatas do mesmo parceiro_ano não rodam ao mesmo tempo (trava na linha do parceiro_ano). | D-125, D-138, `app/nucleo/servicos/cascata.py:54-60` |
| Primeiro corte → projeto novo (se não houver ativo). Componente novo → revista nova com F1 e F2. | D-061, D-095, `app/nucleo/servicos/cascata.py:91-97` |
| Componente que perdeu todos os cortes → revista arquivada, com foto de arquivamento tirada antes de apagar os cortes. | D-117, D-138, `app/nucleo/servicos/cascata.py:61-77` |
| Componente que volta no mesmo ano → a **mesma** revista é reativada (capa, infográficos, cópias e fotos mantidos). | D-117, `app/nucleo/servicos/cascata.py:96` |
| Etapa sem corte some da revista; etapa com corte entra. | D-065, `app/nucleo/servicos/resolver.py:130` |

### 4.4 Padrões, cores e régua

| Regra | Fonte |
|---|---|
| Com n padrões, a revista usa as cores 1..n. Cor do ano em `CorPadrao` (5 por ano); `ProjetoCor` sobrescreve. | D-060, D-064, `app/nucleo/servicos/resolver.py:188` |
| Cores de 2026: `#F72628`, `#FF8D43`, `#B3CCFF`, `#0ED3FF` e `#FFFFFF` (5º provisório). | D-064, D-141 |
| Nome do padrão: `CorPadrao.nome` do ano ("Padrão 01" … "Padrão 05"); `pd01`..`pd05` do projeto sobrescrevem quando preenchidos. Pendência só se os dois estiverem vazios. | D-175, `app/nucleo/servicos/resolver.py:122`, `app/nucleo/servicos/resolver.py:229-240` |
| Mudar cor ou nome do padrão do ano muda o hash das revistas que não sobrescrevem aquele padrão; se alguma perder o Validado, abre o modal. | D-177, D-194, D-202, `app/nucleo/paleta.py:19` |
| Mesma cor com outra caixa (`#B3CCFF` × `#b3ccff`) não conta como mudança. | D-194, learning "Seletor de cor do navegador manda a cor em minúsculas" |
| Tarefa vai para o padrão da **âncora maior**: `1 + nº de cortes < fim`. O topo é aberto: 390→446 com corte 400 é P03; 350→400 continua P02. Vale para corte em qualquer valor. | D-044, D-058, `app/nucleo/servicos/resolver.py:78` |
| Linha vazia de um nível igual a um corte pertence ao padrão de cima. | D-151, `app/nucleo/servicos/resolver.py:83` |
| Passo efetivo: o do projeto, se houver sobrescrita (passo nulo nela = "sem linhas vazias", de propósito); senão o da MEC; nulo na MEC = sem linhas vazias. | D-053, D-091, `app/nucleo/servicos/resolver.py:147-164` |
| Todo nível `0 + k·passo < máximo` sem tarefa começando nele vira linha vazia, mesmo dentro de uma tarefa mais larga. | D-155, `app/nucleo/servicos/resolver.py:93` |
| Leitura cumulativa: quem alcança uma habilidade domina todas as de baixo (o destaque da revista vai para as linhas abaixo). | D-035, learning "Ao passar o mouse numa habilidade" |
| Número destacado da régua: preto ou branco pela maior razão de contraste WCAG 2 (com as cores atuais, sempre preto). | D-158 |

---

## 5. Templates, textos e variáveis

### 5.1 Template e versões

| Regra | Fonte |
|---|---|
| Template = um documento por ano × componente × fascículo; nome único nessa combinação. Revista de LP só oferece templates de LP. | D-098, `app/nucleo/models/texto.py:31-35` |
| Formato: Markdown restrito (parágrafo, negrito, itálico, listas) + `{{variavel}}` da lista fixa. HTML, links, crase, citação, título e `{{` fora da lista são recusados ao salvar. Sem lógica (`if`/`each`). | D-105, D-123, D-139, D-144, `app/nucleo/texto.py:1-30` |
| Seções do F1: exatamente `introducao` e `fechamento`. F2: exatamente as 9 de `texto.SECOES["F2"]`, todas obrigatórias (D-238). Seção repetida ou texto antes da 1ª seção é recusado. | D-111, D-114, D-139, `app/nucleo/texto.py:34-35` |
| A 1ª linha de cada seção é o título (texto puro, não editável na revista). | D-115, D-139 |
| Teto de 100 000 caracteres por template. | D-163, `app/nucleo/texto.py:32` |
| Editar o texto cria a versão N+1; nunca há UPDATE de texto. Texto igual ao atual salva só o nome, sem versão nova. | D-115, D-162, `app/nucleo/templates_texto.py:90` |
| Antes de gravar, a tela de impacto lista as revistas que usam o template, com as seções que têm cópia e se a revista já tem foto do impresso. | D-099, D-162, D-166, `app/nucleo/templates_texto.py:74` |
| O "Confirmar" só grava se o texto e a versão-base forem os da tela de impacto (assinatura válida por 30 min). Duplo clique não duplica versão. | D-163, `app/nucleo/templates_texto.py:31` |
| O editor de templates mantém o botão "Salvar" (não tem autosave). | D-196 |
| Editar exige `change_template` + `add_templateversao`; template novo nasce com a versão 1, na mesma transação (tela B "Novo template", exige `add_template` + `add_templateversao`; texto inicial com as seções fixas do fascículo). | D-162, `docs/telas/telas-b.md` (seção 2) |
| Seed: `carregar_templates` cria o template "Padrão" a partir dos `.hbs` do repositório e nunca sobrescreve; depois disso a fonte é o banco. | D-098, D-139, D-176 |
| Seed dos infográficos de LP: `carregar_infograficos` copia `templates_seed/<ano>/infograficos/*.json` (gerado dos Word da Pedagógica por `scripts/docx_infografico.py`) para cada infográfico ativo do componente e tipo, de revista ativa. Só preenche campo vazio e item sem imagem: o que a revista já tem fica, e rodar de novo não muda nada. Cada revista recebe o próprio arquivo de imagem. Seed inválido para tudo, sem gravar. A edição continua na ficha de cada revista. Recarga (`--anterior <pasta do seed anterior>`): o campo ainda igual ao seed anterior recebe o novo, o editado na revista fica (a imagem pelo sha256); o relatório separa preenchidos, atualizados e mantidos. A cascata dos cortes preenche pelo seed o infográfico que ela **cria** depois da carga (corte novo no 2EF, revista nova, projeto recriado); o que ela **desarquiva** volta como estava. Seed inválido na cascata: o infográfico nasce vazio, com aviso no log, e os cortes gravam. Ano sem pasta de seed (ex.: ano novo antes do Word) usa a do ano anterior mais recente, inteira (textos, grade, habilidade e imagens); o Word do ano novo entra depois pela recarga com `--anterior`. Chave `INFOGRAFICOS_DO_SEED` (ambiente; padrão ligada; a suíte Django desliga). | D-298, D-326, `app/nucleo/servicos/seed_infografico.py`, `app/nucleo/servicos/cascata.py` |

### 5.2 Template na revista: ao vivo e cópia por seção

| Regra | Fonte |
|---|---|
| Cada fascículo da revista escolhe um template (nulo até escolher). Escolha pela revista ou "Atribuir template…" em massa (`change_revistafasciculo`). | D-102, D-106, `app/nucleo/lotes.py:211` |
| A revista lê o template **ao vivo**: editar o template muda todas as revistas que o usam e derruba o Validado delas. | D-099, D-104 |
| Só a seção editada vira cópia (`RevistaSecao`), guardando a versão do template de onde saiu; as outras seções continuam ao vivo. | D-115, D-170, `app/nucleo/models/revista.py:86` |
| Cópia nasce só quando o texto muda; texto igual ao template não cria cópia. Cópia que a pessoa deixa igual ao template continua cópia: só o descarte explícito apaga. | D-170 |
| Template mudou numa seção com cópia: o texto da revista não muda; aparece aviso com diff "Seu texto | Template novo", com "Manter meu texto" ou "Descartar cópia". Não bloqueia o Validado. | D-087, D-115, D-170, `app/nucleo/servicos/resolver.py:385` |
| Não há fusão automática de textos. | D-115 |
| Trocar o template de um fascículo com cópias exige digitar "descartar N cópia(s)"; as cópias saem na mesma transação. | D-104, D-170, D-171, `app/nucleo/revista.py:128` |
| O lote de template pula revistas com cópia naquele fascículo e lista as puladas. | D-164, `app/nucleo/lotes.py:190-208` |
| Editar textos exige `change_revista` + `add/change_revistasecao`. Revista arquivada mostra os textos da foto e recusa gravação. | D-170, D-171, `app/nucleo/revista.py:228` |

### 5.3 Variáveis

| Regra | Fonte |
|---|---|
| Lista fixa no código: 3 automáticas (`nome_parceiro`, `nome_projeto`, `ano`) + 24 manuais, uma coluna por variável em `Projeto`, até 200 caracteres. | D-100, D-172, D-173, `app/nucleo/variaveis.py:19` |
| Lista completa, descrição e exemplos: [`docs/variaveis.md`](variaveis.md). | D-172 |
| Valores só no projeto; renascem vazios a cada ano. | D-100, D-119 |
| Variável usada sem valor: destaque vermelho no preview e pendência que bloqueia o Validado. Variável não usada não cobra. Valor só com espaços conta como vazio. | D-100, D-144, D-151, `app/nucleo/servicos/resolver.py:285-289` |
| `pd01`..`pd05` são o nome dos padrões (regra 4.4) e também podem ser usados nos textos. | D-173, D-175 |
| Mudar uma variável derruba o Validado só da revista cujo texto efetivo a usa (o hash cobre o texto renderizado, não o valor cru). | D-125, D-151 |
| Edição: na ficha do projeto ou na planilha projetos × variáveis, com autosave por célula. | D-107, D-204, `app/nucleo/urls/ui_projeto.py:371` |

---

## 6. Revista: ciclo de vida, Validado e impresso

### 6.1 Ciclo de vida

| Estado | Como entra | Como sai | Fonte |
|---|---|---|---|
| Ativa | Cascata cria (componente com corte) ou reativa (corte voltou no mesmo ano) | Perde todos os cortes do componente | D-117, `app/nucleo/servicos/cascata.py:91-97` |
| Arquivada | Cascata: foto de arquivamento + `arquivada_em` | Cortes do componente voltam no mesmo ano (mesma linha) | D-117, `app/nucleo/servicos/cascata.py:61-77` |

- Revista nunca é apagada e não nasce à mão (D-117, `app/nucleo/admin/revista.py:215-224`).
- Uma revista por projeto × componente (`app/nucleo/models/revista.py:49`).
- Revista arquivada mostra o conteúdo da foto de arquivamento, não os dados vivos (D-117, `app/nucleo/servicos/resolver.py:248-256`).
- Revista arquivada não pode ser validada nem marcada impressa (`app/nucleo/servicos/validacao.py:35`, `app/nucleo/servicos/validacao.py:66`).
- Preview abre sempre; fascículo sem template aparece como faixa vermelha (D-116, `app/nucleo/servicos/resolver.py:58`).

### 6.2 Arquivos da revista: capa e imagens dos itens

| Regra | Fonte |
|---|---|
| O F2 não tem arquivo enviado: o servidor gera o SVG a partir dos infográficos (seção 6.6). O upload do SVG, o sanitizador, a conferência de ids e o gabarito saíram na fase 4 do F2 (migração 0024). | D-239, D-256 |
| Capa: PNG, JPG ou WebP até 5 MB, tipo pela assinatura dos bytes. É campo da revista, fora do template. | D-109, D-137, `app/nucleo/servicos/arquivos.py:64` |
| Imagem do item do infográfico (passo Tarefas): PNG, JPG ou WebP até 5 MB, tipo pela assinatura dos bytes. | D-232, D-254, `app/nucleo/servicos/arquivos.py:75` |
| Bloco "Tarefas por nível de complexidade" de MT (todo parceiro, Alfa e Outras Etapas): por nível, não por descritor e etapa. As 4 linhas têm bolinha, número, barrinhas 1 a 4 (a barra k acende com a cor do nível k até o nível da linha) e o texto da habilidade do item (até 500 caracteres; texto longo faz a linha crescer). A coluna Itens é a de LP; o modal do item se chama "Nível N". Na ficha, o item de MT tem Habilidade no lugar de Etapa e Descritor. Um SVG só para LP e MT; a regra é o componente (`TAREFAS_POR_NIVEL`). | D-305, `app/nucleo/servicos/f2.py`, `app/nucleo/templates/revista/f2.svg` |
| Trocar a capa ou a imagem de um item muda o hash (derruba o Validado); reenviar o mesmo arquivo não muda. | D-118, D-151, D-237 |
| Arquivo antigo é apagado do disco só depois do commit e só se o caminho mudou. | D-137 |

### 6.3 Validado

| Regra | Fonte |
|---|---|
| O estado "validada" não é guardado: é `hash_validado == hash atual`, calculado na hora. | D-084, D-125, `app/nucleo/servicos/validacao.py:20` |
| Hash = sha256 do JSON canônico da revista montada (escalas, cores, textos renderizados de F1 e F2, infográficos com o `imagem_sha256` dos itens, `capa_sha256`). Passo desligado não entra (D-243). | D-118, D-125, D-151, D-237, `app/nucleo/servicos/resolver.py:293` |
| O clique envia o hash da versão vista; se a revista mudou, o servidor recusa. | D-089, `app/nucleo/servicos/validacao.py:39` |
| Revalidar a mesma versão não troca quem validou nem quando. | D-174, `app/nucleo/servicos/validacao.py:41` |
| Validação em lote: a tela mostra cada revista e envia pares (revista, hash visto); o servidor recusa as que mudaram. | D-120, `app/nucleo/urls/painel.py:165` |
| Quem valida: `validar_revista` (Admin, Pedagógica, Mídias Digitais). | D-074, `app/nucleo/permissoes.py:76` |

**Pendências que bloqueiam o Validado** (`app/nucleo/servicos/pendencias.py`: `pendencias_f1`, `pendencias_f2` e as da revista em `pendencias`; a ordem da lista é a da tabela, D-252):

| Código | Condição | Fonte |
|---|---|---|
| `matriz` | parceiro_ano sem matriz | D-088, D-106 |
| `corte_sem_matriz` | etapa **canônica** (2EF, 5EF, 9EF, 3EM) com corte que a matriz escolhida não tem; corrige-se na matriz | D-093, D-276 |
| `etapa_sem_base` | etapa **não canônica** com corte e sem etapa do projeto; corrige-se apontando para uma etapa canônica (aba Matriz do projeto) | D-276 |
| `corte_invalido` | cortes fora de ordem ou da escala (defensivo) | D-154 |
| `template_f1`, `template_f2` | fascículo sem template | D-112 |
| `infografico` | habilidade vazia; texto do clique do Descritor vazio; passo ligado sem dado (Habilidades: código ou texto e o texto do clique; Progressão: 2 marcas e o texto do clique; Tarefas: o texto do clique, 4 imagens e, em MT, o texto da habilidade nos 4 itens); passo desligado não gera pendência. Resolve-se no passo "Infográficos" da ficha da revista | D-237, D-243, D-250, D-254, D-305, D-323 |
| `capa` | falta capa | D-112 |
| `variaveis` | variável usada nos textos efetivos sem valor | D-100 |
| `nome_projeto` | nome ainda termina em " - NOME DO PROJETO" | D-093 |

**O que tira o Validado**: qualquer mudança que altere a revista montada, venha de onde vier.

| Origem da mudança | Afeta | Fonte |
|---|---|---|
| Descritor, tarefa, ordem, arquivo do item ou passo da MEC | Todas as revistas ativas que usam a MEC | D-076, D-078 |
| Texto do template | Todas as revistas que usam o template, na seção sem cópia | D-099 |
| Cópia de seção, troca de template | Só a revista | D-115 |
| Variável do projeto | Só as revistas cujo texto usa a variável | D-125 |
| Nome do projeto ou do parceiro | Revistas que usam a variável correspondente | D-125, D-202 |
| Corte (inclui mudar o padrão de uma tarefa) | Revista do componente | D-077 |
| Cor ou nome do padrão do ano; sobrescrita de cor/`pdNN` | Revistas com aquele padrão que não sobrescrevem | D-153, D-175 |
| Troca de matriz do parceiro_ano | Revistas do parceiro | D-101 |
| Capa; infográficos (textos, passos ligados, imagem dos itens) | Só a revista | D-118, D-237 |

- Desfazer a mudança faz o Validado voltar sozinho (o hash volta) (D-094, `app/nucleo/servicos/validacao.py:3-4`).
- Seção desatualizada (template mudou sob uma cópia) só avisa; não bloqueia (D-087).

**Modal de impacto (D-202)**: nas telas B, a gravação que tira o Validado de alguma revista **não grava**; o servidor devolve a lista e a tela abre o modal. Gravação que só afeta revistas não validadas grava direto, sem modal. O cálculo simula a gravação num savepoint desfeito e compara o hash (`app/nucleo/servicos/impacto.py:23`, D-196, D-202). O admin mantém o checkbox "Confirmo: afeta N revista(s)" (`app/nucleo/matriz.py:130-155`).

**Revisão da base da etapa do projeto (D-280, D-284)**: quando a etapa de matriz de onde a etapa do projeto foi clonada muda, a revista ganha a pendência `base` e perde o Validado. A saída é concluir a revisão na tela "Revisar mudanças da base" (`/ui/revisao/<pk>/`, rota `ui_revisao`, `app/nucleo/urls/ui_revisao.py`, D-292); a regra fica em `app/nucleo/servicos/etapa_projeto.py` (`pendente`, `revisao`, `concluir`). Quem edita a etapa da matriz é avisado antes (D-294): o editor mostra um aviso fixo com os projetos que têm cópia a partir dela ("N projeto(s) têm cópia a partir desta etapa: … Mudança aqui abre revisão neles."), e o modal de impacto, quando abre, ganha a linha "Abre revisão em N projeto(s) com cópia desta etapa: …" (`ui_matriz._abre_revisao`, sobre `etapa_projeto.derivadas`).

| Regra | Fonte |
|---|---|
| A revisão compara 3 fotos, célula por célula (passo, cada campo do descritor e da tarefa, ou o item inteiro): a base no clone, a base agora e o projeto. "Entra" = só a base mudou; "conflito" = os dois mudaram. | D-280 |
| Cada item recebe "usar o da base", "manter o meu" ou um texto editado à mão (só em campo de texto). "Entra" sem escolha vale "usar o da base"; conflito sem escolha recusa a conclusão inteira. | D-284 |
| "Usar o da base" grava o valor da base como está (com as quebras de linha); item inteiro é apagar o do projeto e copiar o da base. Arquivo de item trocado sai do disco só se nenhuma tarefa o usa. | D-150, D-284 |
| Quem conclui devolve o `visto` (hash dos itens que a tela mostrou). Se a base ou o projeto mudaram desde então, nada é gravado e a pessoa reabre a revisão. | D-284 |
| Ao concluir, a foto passa a ser a base de agora: o que foi mantido não volta a ser perguntado. | D-280 |
| "Manter o meu" em tudo devolve o Validado sozinho (o conteúdo não mudou); "usar o da base" muda a revista, que precisa ser validada de novo. | D-094 |
| Não há revisão em cópia solta (sem base) nem em projeto arquivado. | D-282 |
| Entradas da tela: na aba Matriz do projeto, a linha da cópia ganha o selo "A base mudou" e o link "Revisar mudanças da base"; o editor da cópia mostra um aviso com o mesmo link. Os dois aparecem só enquanto `pendente(mec)` (a mesma condição da pendência `base`) e para todo perfil que vê a tela. A pendência `base` do Painel e da ficha da revista continua levando à aba Matriz. | D-292 |
| A tela mostra dois grupos: "Precisa da sua decisão" (os dois mudaram; aberto, sem opção marcada) e "Entram da base sem conflito" (só a base mudou; recolhido, com "Usar o da base" marcado). Cada mudança mostra "No projeto" ao lado de "Na base agora", com o que saiu e o que entrou marcado palavra por palavra, e "Como era quando o projeto copiou" num recolhível. | D-292 |
| Opções por mudança: "Manter o do projeto", "Usar o da base" e, só em campo de texto, "Escrever outro texto" (o campo parte do texto do projeto com as quebras de linha). Item inteiro: "Trazer para o projeto" ou "Não trazer" (novo na base); "Apagar também" ou "Manter" (apagado na base). | D-292 |
| Mudança de ordem é agrupada: uma escolha para a ordem dos descritores e uma por descritor para a ordem das tarefas ("Usar a ordem da base" ou "Manter a ordem do projeto"); a escolha vale para todas as posições do grupo. A ordem das tarefas não muda a revista. | D-292 |
| Imagem do item: a tela mostra a do projeto e a da base. A de antes só aparece se o arquivo ainda existe; se foi apagado, a tela avisa "A imagem de antes não existe mais." e nada é guardado para isso. | D-283, D-292 |
| "Concluir revisão" fica sempre ativo: o navegador leva o foco à decisão que falta (`required` nos rádios) e o serviço recusa a conclusão incompleta. Nada é gravado antes de concluir; "Voltar sem concluir" não grava. | D-292 |
| Se a base ou a etapa mudou depois que a tela abriu (`visto` diferente), a resposta é 409: nada é gravado, a tela mostra a lista de agora e as escolhas feitas são descartadas. | D-284, D-292 |
| Concluir passa pelo modal de impacto quando tira o "Validado" de alguma revista. A revisão usa o bloqueio da própria etapa do projeto: quem revisa e quem edita a cópia se excluem. | D-202, D-292 |
| Só leitura (sem form e sem botões; o POST dá 403): perfil sem permissão de matriz (Impresso) e projeto arquivado. Com outra pessoa no bloqueio, a tela abre só leitura. Etapa da matriz e cópia solta dão 404. Etapa em dia mostra "Esta etapa está em dia com a base". | D-292 |
| A revista mostra os descritores na ordem do editor (lista `ordem` de cada etapa no JSON do F1), com qualquer código. Reordenar descritores muda a revista e tira o "Validado"; reordenar tarefas não muda (a tarefa entra na escala pela faixa). `scaleRange`, `cortes`, `padroes` e `ordem` não podem ser código de descritor. | D-290, D-291 |
| "Editar só neste projeto" (aba Matriz do projeto) cria a cópia local de qualquer etapa × componente que a matriz do parceiro tem: a base é a própria etapa da matriz, com foto e revisão em 3 vias. Sem o botão, o projeto lê a matriz e não entra em revisão. Depois de criar, abre o editor na cópia. Passa pela mesma simulação do "Validado" do apontar. | D-288, D-289 |
| Apontar é pela aba Matriz do projeto: uma linha por etapa não canônica com corte que a matriz não cobre, com a lista das etapas canônicas do mesmo componente (qualquer matriz, qualquer ano) e o botão "Apontar". Grava sob o bloqueio da ficha, por `servicos.etapa_projeto.criar`. | D-276, D-286 |
| Apontar muda a revista: se alguma revista validada perde o "Validado", nada é gravado antes de a pessoa confirmar no modal de impacto; depois da gravação, o aviso lista quem perdeu. | D-202, D-286 |
| A etapa do projeto é editada no editor da matriz (mesma tela, mesmo bloqueio, mesma permissão de "editar matriz"); o voltar leva à aba Matriz do projeto. Etapa de projeto arquivado é só leitura. | D-093, D-286 |
| Desfazer é pela aba Matriz do projeto, com confirmação forte (digitar a etapa e o componente, ex.: `4EF LP`): apaga a cópia do projeto (descritores, tarefas e arquivos de item que só ela usa). Na etapa não canônica apontada ("Desfazer o apontamento"), a etapa volta à pendência `etapa_sem_base`; na cópia local ("Desfazer a cópia", D-288), a revista volta a usar a etapa da matriz. A página lista as revistas que perdem o "Validado"; recusa se outra pessoa está com a etapa aberta no editor. A base não muda. | D-181, D-287 |

Quando existem a etapa da matriz e a cópia do projeto, **a cópia sempre vale**, sem pendência de escolha (D-288; a pendência `etapa_em_dobro` e o `escolher` saíram). Voltar à matriz é desfazer a cópia (D-287).

### 6.4 Foto e impresso

| Regra | Fonte |
|---|---|
| "Revista Impressa Atualizada" só é aceito se a revista está validada exatamente no hash que a tela mostrou. | D-074, D-089, `app/nucleo/servicos/validacao.py:54-76` |
| O clique grava uma foto `impresso` com o resolvido inteiro; se o hash da foto diferir do visto, desfaz. Roda com o bloqueio do projeto. | D-151, D-178, `app/nucleo/urls/impresso.py:202-211` |
| "O que mudou" = diferença entre a última foto `impresso` e a revista atual, nunca contra a última validação. Primeira vez: sem foto anterior. | D-077, learning "O que mudou para o impresso vem de um botão" |
| O impresso compara escalas (com fim e item), cores e textos do F1, seções do F2 e os textos dos infográficos; capa e imagem dos itens ficam fora do diff. | D-112, D-118, D-153, D-178, D-256, `app/nucleo/servicos/resolver.py:368` |
| Textos de cada infográfico que o impresso confere: habilidade, textos dos passos ❶ ❷ ❸ (descritor, habilidades, progressão: a ordem do tour), referencial (uma linha por etapa) e tarefas (descritor e rótulo, ou a habilidade em MT; texto alternativo, análise). Fonte única do "o que mudou" e da planilha. | D-256, D-305, `app/nucleo/servicos/f2.py:58` |
| "O que mudou" tem um grupo por infográfico, com o título completo (ex.: "Avaliação e Currículo – Outras Etapas"); a planilha F2 ganha uma aba por infográfico ("Alfa", "Outras Etapas"; colunas Campo e Texto). | D-256, `app/nucleo/urls/impresso.py:61`, `app/nucleo/servicos/planilhas.py:148` |
| Trocar só a imagem de um item não deixa o impresso pendente. | D-118, D-256 |
| Foto do impresso anterior à fase 4 do F2 não tem os infográficos: a revista com infográfico preenchido fica pendente uma vez, com os textos do infográfico como novos. | D-256 |
| Mudança de formatação (negrito, itálico, listas) aparece no diff. | D-178 |
| O impresso não baixa de novo para saber o que mudou; as planilhas (por revista) podem ser baixadas a qualquer momento. | D-072, D-078, D-177 |
| Planilhas do impresso: células sempre texto (sem fórmula) e caracteres de controle removidos. | D-168, D-178 |
| Quem marca: o perfil Impresso e o Admin. | D-220, `app/nucleo/permissoes.py:20` |

### 6.5 Entrega (zip)

| Regra | Fonte |
|---|---|
| Um zip por revista: site estático com sumário (`index.html`), F1 e uma página F2 por infográfico ativo, aberto por duplo clique. | D-103, D-109, D-159, D-233 |
| Revista com pendência não gera zip (lista as pendências). | D-159, `app/nucleo/servicos/empacotar.py:31` |
| Leva só os itens que o HTML usa; zip reprodutível (mesmo conteúdo, mesmos bytes). | D-160 |
| "Baixar zip" fica na lista de revistas (não no Painel). | D-179 |

### 6.6 F2 montado pelo sistema

Direção aprovada em 06/11; fases 1 a 4 feitas na `integ/f2-gerado` (fase 0: o protótipo estático `example/f2-gerado/`). Os infográficos se preenchem no passo "Infográficos" da ficha da revista (D-254); o SVG enviado pelo design saiu na fase 4 (D-256). Detalhes: [`docs/superpowers/specs/2026-11-06-f2-na-interface-mapeamento.md`](superpowers/specs/2026-11-06-f2-na-interface-mapeamento.md) e [`docs/superpowers/specs/2026-11-06-f2-campos-do-docx.md`](superpowers/specs/2026-11-06-f2-campos-do-docx.md).

| Decidido | Fonte |
|---|---|
| O F2 é todo preenchido na interface, sobre passos canônicos (`abertura` e `descritor` fixos; `habilidades`, `progressao` e `tarefas` desligáveis). | D-227 |
| O servidor gera o SVG (texto real, no hash e no "o que mudou"); o `svg-tour.js` fica intocado. Não há upload de SVG. | D-227, D-228, D-239 |
| Até 2 infográficos por revista, derivados dos cortes pela cascata: "Alfa" se há corte no 2EF; "Outras Etapas" se há corte em outra etapa. | D-230 |
| Passos desligados por infográfico (revista × tipo), gravados com o modal de impacto. | D-229, D-230 |
| Abertura (4 parágrafos) também na web; um modal por item de tarefa (`dlg-tarefa-1..4`); item e suporte numa imagem só (`Tarefa.arquivo`); fechamento só texto. | D-232 |
| ~~O 1º parágrafo do `tarefas-fechamento` (itens do D05 de LP) saiu do seed F2; a migração 0025 o tira das cópias iguais ao seed, e texto editado fica.~~ (substituída pela D-323: o fechamento das tarefas é campo do infográfico) | D-240, D-256 |
| O cartão do tour (antes do 1º passo) mostra só o título da `abertura`: os parágrafos dela já estão na página, logo acima. | D-258 |
| ~~O `tarefas-fechamento` aparece na web, sem título, logo depois do infográfico, e some com o passo Tarefas desligado (antes, só no impresso).~~ (substituída pela D-323: o fechamento das tarefas é campo do infográfico) | D-258 |
| ~~O fechamento das tarefas é por tipo: a página Alfa usa `tarefas-fechamento-alfa` e a de Outras Etapas, `tarefas-fechamento-outras`. A migração 0031 dividiu a seção (MT com o mesmo texto nas duas até chegarem os Word de MT) e trouxe os textos de LP de 27/11.~~ (substituída pela D-323: o fechamento das tarefas é campo do infográfico) | D-306 |
| Link no texto do template: `[texto](https://…)` abre em outra aba; `[texto](#pendente)` (endereço ainda não definido) sai como a variável vazia, sem link. Outro destino é recusado. No impresso o link vira `[texto](url)`. O link "Acesse aqui o template do Infográfico" de LP aponta para o PDF `Avaliacao_e_Curriculo_2026_Template_LP.pdf` (migração 0036: só onde ainda estava `#pendente`); o de MT, para `Avaliacao_e_Curriculo_2026_Template_MT.pdf` (migração 0037, mesma regra). Nenhum link de template fica `#pendente`. | D-307, D-318, D-319 |
| O "Agora é com você" é por tipo: `fechamento-alfa` e `fechamento-outras`. A migração 0034 dividiu a seção (MT Alfa com o texto do Word de 27/11, que cita o 3º ano; as outras com o texto anterior). | D-312 |
| O MT Alfa nasce preenchido pelo seed do Word (`mt-alfa.json`), como o LP: referencial só até o 7EF (8EF–3EM só com a marca), itens por nível com a habilidade do Word, sem etapa nem descritor. | D-311 |
| ~~O MT Outras Etapas também nasce do seed do Word (`mt-outras.json`): referencial 4EF–9EF com código BNCC, 1EF–3EF sem marca (o "-" do Word vira vazio) e 1EM–3EM só com a marca. O "Agora é com você" de MT Outras (`fechamento-outras`) é o texto do Word, igual ao do Alfa (pendência: o parágrafo cita o 3º ano). A migração 0035 só troca o texto que ainda é o antigo do seed. MT não tem "Fechamento das tarefas" (Alfa nem Outras Etapas): as duas seções ficam no template de MT só com o título, sem corpo, para a Pedagógica preencher se mudar de ideia; `texto.SECOES_OPCIONAIS` libera o corpo vazio só nessas duas (as demais seções seguem obrigatórias) e a página F2 não mostra o bloco vazio. A migração apaga a cópia da revista que ainda era o texto antigo.~~ (substituída pela D-323: o fechamento das tarefas é campo do infográfico) | D-317 |
| PDF das atividades: um por ano × componente × tipo, enviado, trocado, baixado e removido (confirmação, D-309) na aba F2 da tela Templates, um cartão por componente × tipo com área de soltar (só PDF, até 20 MB; D-310). Permissões próprias do modelo `atividades`; Impresso só vê. A página F2 do tipo mostra "Acesse aqui as atividades" depois do fechamento; o zip leva `arquivos/atividades-<tipo>.pdf`. Sem PDF, sem link e sem pendência. Fora do hash do Validado. | D-308 |
| ~~O modal ❶ é o `dlg-descritor` do template seguido do texto ❶ da revista~~ (substituída pela D-323). | D-242, D-258 |
| Um modal, um campo: o texto de cada clique ❶–❹ é só o campo do infográfico (`texto_descritor`, `texto_habilidades`, `texto_progressao`, `texto_tarefas`); o título do balão e do modal vem de `TITULOS_PASSO`, na ordem Descritor · Descrição das habilidades na BNCC · Progressão da habilidade na BNCC · Tarefas por nível de complexidade, a mesma da ficha. O fechamento das tarefas é o campo `texto_fechamento_tarefas` (aparece depois dos itens e some com o passo Tarefas desligado), no lugar das seções `tarefas-fechamento-*`. A migração 0038 levou o texto efetivo das seções para os campos e tirou as seções do template (sem volta: o texto antigo fica na versão anterior). | D-323 |
| Referencial: a mescla com a etapa de cima é explícita, por coluna ("Junta com a de cima" na marca e na habilidade, independentes; 1EF não junta). Marca juntada herda a da etapa de cima e vira uma letra só, no meio do grupo; habilidade juntada estende a célula de cima. Vazio sem juntar fica vazio no infográfico (antes, código e texto vazios estendiam a célula de cima e criavam mescla falsa). | D-301, `app/nucleo/servicos/resolver.py::_etapas`, `app/nucleo/servicos/f2.py::_tabela` |

---

## 7. Edição concorrente

### 7.1 Bloqueio de escrita

| Regra | Fonte |
|---|---|
| Quem abre primeiro edita; os outros veem em "Somente leitura". Bloqueio é só de escrita: todos continuam vendo. | D-080, D-081, learning "Bloqueio de edição trava só a escrita" |
| Alvos e granularidade: **MEC** (matriz × etapa × componente), **projeto inteiro** e **template inteiro**. Exatamente um alvo por trava. | D-081, D-109, `app/nucleo/models/controle.py:30-37` |
| A revista trava o projeto dela. | D-140 |
| Expira em 30 s sem renovação; a página renova a cada 10 s (também ao voltar à aba). | D-081, D-143, `app/nucleo/servicos/bloqueio.py:21`, `app/nucleo/static/nucleo/bloqueio.js:69` |
| Relógio é sempre o `now()` do banco. | D-140, `app/nucleo/servicos/bloqueio.py:1-12` |
| A mesma pessoa em outra aba ou recarga assume o bloqueio; a aba antiga perde a escrita e mostra "Você perdeu o bloqueio". Outra pessoa continua barrada. | D-191, `app/nucleo/servicos/bloqueio.py:44-60` |
| Renovar nunca readquire: bloqueio perdido = formulário possivelmente velho; o texto digitado continua copiável. | D-140, D-143 |
| Página restaurada do bfcache (Voltar/Avançar) recarrega: o GET novo adquire outro bloqueio, em vez de mostrar "Você perdeu o bloqueio". Vale para telas B e admin. | D-222, `app/nucleo/static/nucleo/bloqueio.js:91` |
| Toda escrita confere o bloqueio dentro da transação (`FOR SHARE`); excluir também é negado com bloqueio de outra pessoa. | D-143, `app/nucleo/servicos/bloqueio.py:83`, `app/nucleo/admin/bloqueio.py:65-70` |
| Lotes (matriz, template, planilha de variáveis, impresso) adquirem o bloqueio de cada projeto só durante a escrita; projeto aberto por outra pessoa é pulado e listado. | D-121, D-164, `app/nucleo/lotes.py:39` |
| "Em edição por … será pulado" (Lista, Lotes, Validar) ignora o bloqueio do próprio usuário: o lote o toma. | D-221, `app/nucleo/lotes.py:93` |
| Reimportar matriz é recusado se uma MEC substituída está em edição. | D-146 |

### 7.2 Autosave e conflito otimista

| Regra | Fonte |
|---|---|
| Campo salva ao sair dele (telas B); o editor de templates mantém "Salvar". | D-196 |
| Clique que sai da página com campo não salvo abre o diálogo do sistema: Salvar e sair, Descartar e sair, Continuar editando. Voltar, fechar e recarregar mantêm o aviso nativo do navegador. | D-223, `app/nucleo/static/ui/componentes/autosave.js:518` |
| Protocolo único: 200 gravou; 200 com `impacto` = não gravou, abrir modal; 422 erro de validação; 409 conflito; 403 sem permissão. | `app/nucleo/ui_autosave.py:1-14` |
| 409 por conflito: o cliente manda o valor `original`; se o banco tem outro valor, nada grava e a resposta traz o `atual`. O próximo envio grava por cima, de propósito. | D-168, D-204, `app/nucleo/urls/ui_projeto.py:383-399` |
| Grade de Cortes e planilha de Variáveis não têm bloqueio de página: usam esse conflito otimista por célula. | D-165, D-204, learning "Telas B usam Alpine…" |
| Planilha de Variáveis: um 409 de bloqueio (projeto aberto por outra pessoa) trava só a linha daquele projeto, não a planilha inteira. | D-204, `app/nucleo/templates/ui/parciais/variaveis_linha.html:7`, `app/nucleo/static/ui/componentes/autosave.js:181` |
| Na revista e na ficha do projeto, um 409 trava a página inteira. | D-204 |
| Grade de cortes do admin aceita até 10 000 campos por POST (~340 parceiros com 28 células). | D-203, `app/sistema/settings.py:101` |

---

## 8. Perfis e permissões

Fonte única: `app/nucleo/permissoes.py`. Grupos fixos criados por migração; mudar a tabela exige migração de dados nova (o teste `GruposNoBancoTest` falha sem ela) (D-136, learning "No admin só se exclui a sobrescrita do projeto").

- **Admin** = Pedagógica + gerenciar usuários + apagar o ano + marcar impressa (D-083, D-220, `app/nucleo/permissoes.py`, `ADMIN_MARCA_IMPRESSA = True`).
- **Mídias Digitais** = exatamente a Pedagógica (D-073, `app/nucleo/permissoes.py:95`).
- **Impresso** = ver tudo + marcar impressa (D-074, `app/nucleo/permissoes.py:96`).
- Todos os perfis veem tudo (`ver_tudo`) (`app/nucleo/permissoes.py:44`).

### 8.1 Matriz perfil × ação

| Ação | Admin | Pedagógica | Mídias | Impresso | Fonte |
|---|:-:|:-:|:-:|:-:|---|
| Ver tudo (telas, preview, planilhas, zip) | ✓ | ✓ | ✓ | ✓ | `permissoes.py:44` |
| Abrir ano | ✓ | ✓ | ✓ | — | D-079, `permissoes.py:45` |
| Criar/editar parceiro, etapa, componente, parceiro_ano (matriz do parceiro) | ✓ | ✓ | ✓ | — | `permissoes.py:49` |
| Editar paleta do ano (cor e nome dos padrões) | ✓ | ✓ | ✓ | — | D-079, `permissoes.py:60` |
| Criar/duplicar/reimportar/editar matriz, MEC, descritor, tarefa, item | ✓ | ✓ | ✓ | — | D-079, `permissoes.py:50-57` |
| **Excluir** descritor e tarefa (confirmação forte) | ✓ | ✓ | ✓ | — | D-181, `permissoes.py:50-57` |
| Preencher cortes (criar, editar, esvaziar) | ✓ | ✓ | ✓ | — | D-188, `permissoes.py:58` |
| **Excluir** parceiro, etapa, componente, matriz ou template, só se nada os usa; desativar parceiro | ✓ | ✓ | ✓ | — | D-205, D-207, D-208, `permissoes.py:47` |
| **Apagar o ano inteiro** | ✓ | — | — | — | D-206, `permissoes.py:48` |
| Criar/editar template (nova versão) | ✓ | ✓ | ✓ | — | D-102, `permissoes.py:59` |
| Editar projeto (nome, variáveis), revista (capa, template, textos, infográficos) | ✓ | ✓ | ✓ | — | `permissoes.py:67-81` |
| **Excluir** sobrescrita de passo e de cor do projeto ("voltar ao do ano/matriz") | ✓ | ✓ | ✓ | — | D-166, `permissoes.py:68-69` |
| Validar revista | ✓ | ✓ | ✓ | — | D-074, `permissoes.py:76` |
| Marcar "Revista Impressa Atualizada" | ✓ | — | — | ✓ | D-177, D-220, `permissoes.py:20` |
| Criar/editar/desativar usuário; excluir só quem não tem rastro | ✓ | — | — | — | D-142, D-218, `permissoes.py:83` |
| Pôr alguém no grupo Impresso | ✓ | — | — | — | D-220 |
| Pôr alguém no grupo Admin | só superusuário | — | — | — | D-168, D-220 |

### 8.2 Regras de usuários

| Regra | Fonte |
|---|---|
| Usuário sai desativado (`is_active`). Excluir só pela tela Usuários e só quem não tem rastro: nenhuma edição no histórico (`history_user`), versão de template, validação, foto de revista nem ação no admin. Com rastro, a página lista o que impede e manda desativar. Mesma regra de quem pode desativar; o admin do Django não exclui (sem `auth.delete_user`). | D-142, D-205, D-218, `app/nucleo/usuarios.py::rastros` |
| O formulário de usuário não tem `is_superuser`, `is_staff` nem permissões avulsas; usuário novo nasce `is_staff`. | D-142, `app/nucleo/admin/usuarios.py:34-75` |
| Superusuário só por comando, com acesso ao servidor: `createsuperuser` (novo) ou `tornar_superusuario <usuario>...` (quem já existe; nome inexistente não muda nada). Ele tem tudo; o que o Admin não tem é pôr alguém no grupo Admin e alterar outro Admin. | D-142, D-219, D-220, `app/nucleo/management/commands/tornar_superusuario.py` |
| O Admin (não superusuário) atribui Pedagógica, Mídias Digitais e Impresso; não vê superusuários; não muda os próprios grupos nem se desativa; não altera (dados, senha, grupo, ativo) outro Admin, só vê (D-211). O Impresso ele gerencia por inteiro e ele mesmo marca impressa (D-220, substitui a parte da D-211 que deixava o Impresso só com o superusuário). | D-168, D-211, D-220, `app/nucleo/usuarios.py` (módulo comum do admin e da tela B) |
| Gerenciar usuários também pela tela B (`/ui/usuarios/`): listar, criar (nasce `is_staff`), trocar o grupo (um por usuário na B), ativar/desativar, redefinir a senha. Exige `auth.change_user` (criar: também `add_user`). O superusuário não tem restrição. Ações da linha em botões-ícone; "Mudar" só aparece quando o grupo escolhido muda. | D-190, D-210, D-217, `app/nucleo/urls/ui_usuarios.py` |
| "Link de acesso" (tela Usuários, só POST): link para a pessoa definir a própria senha, o mesmo do `criar_usuarios`, com mensagem pronta para enviar. Mesma regra de "Redefinir senha" (`pode_editar`) e só para ativo. Vale `PASSWORD_RESET_TIMEOUT` (3 dias) e cai quando a senha muda ou a pessoa entra. O endereço vem do `Origin` do POST (https atrás do proxy). A página aberta pelo link é tela B, não o admin (D-212). | D-216, `app/nucleo/usuarios.py::caminho_definir_senha`, `app/nucleo/urls/conta.py` |

### 8.3 Regras de tela

| Regra | Fonte |
|---|---|
| Toda função que o perfil pode usar precisa de controle na tela B; link para o admin não conta. O que o perfil não pode usar não aparece. | D-189, D-190, learning "Toda função do back precisa de botão na tela nova" |
| Cada controle confere a permissão no template e a view repete a conferência (403). | learning "Toda função do back precisa de botão na tela nova" |
| `hash_validado`, `validado_*` e `arquivada_em` só são escritos pelos serviços, nunca por formulário. | D-142 |
| Login e logout próprios das telas B (`/conta/entrar/`, `/conta/sair/`); `/admin/login/` redireciona para eles. Ninguém vê o login do admin. | D-212, `app/nucleo/urls/conta.py`, `app/sistema/urls.py:9` |

---

## 9. Exclusão

Regra geral (D-205): uma entidade pode ser excluída quando nada depende dela. Quando algo depende, a página `/ui/excluir/<modelo>/<pk>/` mostra o que impede, com contagem e links, e não apaga nada. O PROTECT continua no banco. A confirmação é sempre digitar o código ou o nome. O Impresso nunca exclui. Serviço: `app/nucleo/servicos/exclusao.py`; rota: `app/nucleo/urls/ui_excluir.py`; página: `templates/ui/excluir.html`.

| Entidade | Em uso quando | Em uso → | Quem exclui | Onde | Fonte |
|---|---|---|---|---|---|
| Ano | — | O Admin apaga o **ano inteiro**, com tudo o que há nele; a página mostra as contagens e pede que ele digite o ano | Só Admin (`delete_ano`) | Lista de anos (lixeira) | D-206 |
| Parceiro | Tem Corte ou Projeto em algum ano (ParceiroAno vazio sai junto) | Oferece **Desativar** (`desativado_em`): some dos anos em que não tem dados; Reativar desfaz | Pedagógica, Mídias, Admin | Grade de Cortes (lixeira no nome) | D-205, D-208 |
| Etapa | Tem Corte, MEC ou passo do projeto | Explica | Pedagógica, Mídias, Admin | Página do ano (por linha) | D-205 |
| Componente | Tem revista, MEC, corte, passo do projeto ou template | Explica | Pedagógica, Mídias, Admin | Página do ano (por linha) | D-205 |
| Matriz | Algum parceiro usa (`ParceiroAno.matriz`), outra pessoa edita uma MEC dela ou uma etapa dela é base de etapa de projeto ativo (MEC, descritor e tarefa saem junto) | Explica, com link para Lotes e para os projetos com etapa derivada | Pedagógica, Mídias, Admin | Fim da página da matriz | D-205, D-280 |
| Template | Alguma revista usa o template ou uma versão dele, ou outra pessoa o edita | Explica, com links para as revistas. Sem uso, sai **com as versões** | Pedagógica, Mídias, Admin | Lista (lixeira) e fim do editor | D-207 |
| Corte | Nunca | Esvaziar a célula apaga e arquiva a revista | Quem preenche cortes | Grade | D-188, `servicos/cascata.py:121-122` |
| Descritor, Tarefa | Regra própria, com impacto no Validado | — | Pedagógica, Mídias, Admin | Tela da MEC | D-181 |
| Sobrescrita, cópia de seção, arquivo do item | Nunca | Voltar ao valor herdado / descartar cópia / remover arquivo | Editores | Ficha do projeto, revista, MEC | D-166, D-170, D-150 |
| Projeto, Revista | Sempre (a revista existe enquanto houver corte) | Arquivam pela cascata ao limpar os cortes | — | — | D-065, D-117 |
| Usuário | Tem rastro: histórico, versão de template, validação, foto ou ação no admin | Desativar | Admin (Pedagógica, Mídias e Impresso), superusuário | Tela Usuários (ícone "Excluir") | D-142, D-218 |
| Foto | — | Nunca se apaga: é o histórico (exceto ao apagar o ano inteiro) | — | — | D-206 |

Travas que continuam:
- **Versões de template:** o trigger recusa sempre o UPDATE. O DELETE só passa quando a transação liga `SET LOCAL revista.apagar_versoes = 'on'`, e só fazem isso a exclusão de template sem uso e o apagar do ano (migração `0017_versao_apagavel`, D-206/D-207).
- **Admin do Django:** o "Excluir" leva à mesma página da tela B, e não existe exclusão em massa (`ExclusaoAdminMixin`, `admin/cadastro.py`).
- **Teste-trava:** `tests/test_exclusao.py` lista toda FK que não é PROTECT contra uma lista permitida, para nenhuma cascata nova apagar histórico.

Etapa do projeto na exclusão (D-280, D-282):
- Apagar o ano e o `limpar_e2e` levam a etapa do projeto junto, antes do projeto (`ORDEM_ANO` em `servicos/exclusao.py`, `dependentes` em `management/commands/limpar_e2e.py`).
- A base que some sem passar pela tela (ano da base apagado, ou base excluída quando o projeto derivado já está arquivado) deixa a etapa do projeto como **cópia solta**: fica com o conteúdo e com a foto, sem base e sem pendência de revisão (`ON DELETE SET NULL`).

---

## 10. Divergências e pontos em aberto

### 10.1 Decisão ou documento × código

Situação em 09/11. **Resolvida** = o documento já diz o que o código faz. **Aberta** = precisa de mudança de código ou de resposta do usuário; nenhuma mudança de código foi feita aqui.

| # | Decisão / documento | Código (vale este) | Situação |
|---|---|---|---|
| 1 | ~~D-205: excluir o que não está em uso.~~ | Ver seção 9. | **Resolvida** em 04/11 (E0–E5, D-206 a D-208). |
| 2 | ~~`docs/modelo-er.md`: aquisição do bloqueio aceitava `sessao_edicao = EXCLUDED.sessao_edicao`.~~ | Aceita o **mesmo usuário**, em qualquer sessão (D-191, `app/nucleo/servicos/bloqueio.py:56`). | **Resolvida** em 05/11: o ER descreve o `ON CONFLICT` atual, o TTL de 30 s e a perda de renovação da sessão antiga. |
| 3 | ~~`docs/modelo-er.md`: "a foto do impresso guarda só os textos (D-112)" e "foto em REPEATABLE READ".~~ | A foto guarda o resolvido inteiro; o diff do impresso cobre escalas, cores e textos (`app/nucleo/servicos/resolver.py:299`, D-151, D-153). A foto roda em READ COMMITTED, na transação do chamador, com savepoint no clique do impresso (D-178, `app/nucleo/servicos/foto.py:7-31`, `app/nucleo/servicos/validacao.py:72`). | **Resolvida** em 05/11: o ER foi corrigido. |
| 4 | D-055: faixa 0–1000 no 2EF e 0–500 nas demais, limites aceitos. | O limite vem de `Etapa.escala_max`, campo editável da etapa (`app/nucleo/models/cadastro.py:60`, `app/nucleo/urls/ui_anos.py:90-98`), e o corte fica **estritamente** dentro de `(0, escala_max)` (D-153, `app/nucleo/servicos/cascata.py:38`). Os números 1000 e 500 só existem na carga inicial (`app/nucleo/management/commands/carregar_cadastros.py:6`). | **Aberta.** A D-153 já trocou "aceitos" por "estritamente"; falta decidir o resto. **Pergunta ao usuário:** o limite correto é o `escala_max` de cada etapa (como o código faz) ou os números fixos 1000 e 500? Se for o `escala_max`, a D-055 deve ser reescrita assim no `state.md`, e etapa nova pode ter outra escala sem mudar código. |
| 5 | D-076, D-099, D-180: avisar "afeta N revistas" antes de salvar. | As telas B só abrem o modal quando alguma revista **perde o Validado** (D-202, `app/nucleo/servicos/impacto.py:23`). O admin continua pedindo o checkbox "Confirmo: afeta N revista(s)" sempre que há revista afetada (`app/nucleo/matriz.py:146-147`; o `ImpactoForm(modal=True)` das telas B desliga isso, `app/nucleo/matriz.py:130`). | **Aberta.** A D-202 manteve o admin como está de propósito, mas o `state.md` ainda lista a pergunta. **Pergunta ao usuário:** igualar o admin ao modal das telas B (avisar só quando perde o Validado) ou manter os dois comportamentos? |
| 6 | D-047: parceiro tem no máximo **um** projeto. | A restrição é um projeto **ativo** por parceiro_ano; os arquivados se acumulam (D-068, `app/nucleo/models/projeto.py:102-105`). | **Resolvida nos documentos** (seção 3.2 aqui e o ER já dizem "ativo"). Falta só uma nota "ativo, ver D-068" na D-047 do `state.md`, que não foi tocado. |
| 7 | D-107: "Copiar valores do ano anterior". | Copia só para variáveis **vazias**; não sobrescreve o que já foi digitado (`app/nucleo/planilha_variaveis.py:51-62`). | **Resolvida nos documentos** (seção 2.2 aqui). Falta só registrar a regra mais estreita na D-107 do `state.md`. |
| 8 | `app/nucleo/permissoes.py:17`: "Pergunta em aberto: admin pode clicar Revista Impressa Atualizada?" | A D-220 trocou a resposta: o Admin marca (`ADMIN_MARCA_IMPRESSA = True`, `app/nucleo/permissoes.py:20`); o comentário agora explica a D-220. | **Resolvida** em 05/11 (D-220). |
| 9 | `app/nucleo/permissoes.py:14`: usuário não se apaga porque "histórico usa SET_NULL". | `Revista.validado_por`, `FotoRevista.criada_por` e `TemplateVersao.criada_por` são PROTECT (`app/nucleo/models/revista.py:37`, `:116`; `app/nucleo/models/texto.py:57`). | **Resolvida** em 05/11: o comentário (`app/nucleo/permissoes.py:13-14`) agora diz "desativa; só sai quem não tem rastro, pela tela Usuários" (D-218). |
| 10 | `app/nucleo/models/controle.py:18`: "apagar o alvo apaga a trava (CASCADE)". | O CASCADE existe só no ORM; no banco a FK é NO ACTION, então um DELETE direto no banco é recusado se há trava (D-133). | **Resolvida** (D-234): o comentário diz CASCADE do Django e NO ACTION no banco; o ER já dizia. |
| 11 | Regra "toda função do back na tela B" (D-189, D-190). | Ainda só no admin: usuários, criar template, criar matriz (a primeira só por comando), planilha de grupos de corte, gabarito de ids, baixar item (`docs/telas/telas-b.md`, seção 2). | **Resolvida** por S6–S9 (D-210) e pelo login próprio (D-212): sobram no admin só o índice e o histórico por registro. |
| 12 | Este documento (seção 5.3) dizia "25 manuais". | `VARIAVEIS` tem 27 itens: 3 automáticas e **24** manuais (`app/nucleo/variaveis.py:21-50`, `docs/variaveis.md`). | **Resolvida** em 05/11: seção 5.3 corrigida. |

### 10.2 Perguntas em aberto do `state.md` que afetam regra de negócio

Só as não marcadas `[x]`.

| Pergunta | Depende de | Observação |
|---|---|---|
| Seeds 2026 (D-139): `f2-mt.hbs` é cópia do LP; modais `dlg-p4-i1..i4` com "Conteúdo em breve."; fechamento do F1 = "Utilização dos resultados"?; nome do template "Padrão". | Pedagógica | A abertura do F1 de MT já foi trocada (D-176). |
| Bloqueio (D-140): portar a saída por inatividade do editor antigo? POST recusado deve reexibir o digitado em vez de descartar? | usuário | Hoje o bloqueio só cai por falta de renovação (30 s). |
| Autor da foto herdada (D-135): usuário da cascata (atual) ou autor da foto original? | usuário | Hoje: usuário da cascata. |
| Intervalo mínimo e cor sobrescritos não têm `versao_base`: mudança no valor da matriz/ano não avisa o projeto que sobrescreveu. Precisa? | usuário | — |
| `skills[]` → "relacionadas" × "correspondente" na planilha: a heurística pelo "(" serve ao impresso? | equipe de impressão | Mesma heurística no importador (D-141). |
| Alternativa de exibição da escala (régua proporcional ou lista por padrão). | Pedagógica | Recomendação vigente: manter a régua. |
| Versões 2 a 8 do template "Padrão (F1)" LP 2026 (texto de teste E2E) continuam no banco de dev; a v9 já tem o texto limpo, mas a v8 é a base de cópias de seção. | usuário | Dado do ambiente de dev, não regra. Versão só sai com o template (D-207). |
| Editor de templates ainda usa o aviso nativo ao sair com alteração; levar o diálogo da D-223 para ele? | usuário | — |
| F1 e F2 deixam de ficar na mesma página (aviso de 05/11, ainda sem decisão D-xxx). | usuário | Afeta a página única (D-156) e o zip (seção 6.5, D-159). |
| F2 montado pelo sistema (seção 6.6): fase 5 ainda não disparada; fases 1 a 4 esperam o merge na `main`. | usuário | D-227 a D-232, D-249, D-256. |

Perguntas ainda abertas no `state.md` que **já têm resposta** em decisão posterior (fechar no `state.md`):

| Pergunta aberta | Respondida por |
|---|---|
| "Admin pode clicar Revista Impressa Atualizada?" | D-177 (não), depois D-220 (sim) |
| "Lista real de perfis e matriz papel × ação" | D-073, D-136, D-142, D-166, D-181 (seção 8) |
| "Onde guardar o status 'aplicado no impresso'…" | D-077 (foto `impresso`) |
| "Migrar `api/` para Django mantendo o React?" | D-121, D-183 (Django, telas B próprias) |
| "Levar a opção 1 (D-032) para `revista/`?" | D-033, D-038 (portada; demo apagada) |
| "`docs/modelo-er.md` está desatualizado em dois pontos (bloqueio e foto). Corrigir?" | Corrigido em 05/11 (seção 10.1, linhas 2 e 3) |
