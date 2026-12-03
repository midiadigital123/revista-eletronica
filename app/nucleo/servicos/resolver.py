"""Revista resolvida: o que o preview, o hash, a foto, o zip e o painel leem (S07).

Só leitura; quem grava é `foto.fotografar`. Formato de `resolver(revista)`:

    {
      "f1": {
        "etapas": ["5ef", "9ef"],     # ordem das abas: o jsonb da foto não guarda a ordem das chaves
        "dados": {"5ef": {...}},      # exatamente o JSON que o JS do F1 lê (D-130, D-131)
        "cores": {"padrao-1": "#F72628", ...},   # efetivas, até o maior n das etapas (D-060, D-064)
        "secoes": [{"id", "titulo", "corpo"}],   # None sem template
      },
      "f2": {"secoes": [...] ou None, "infograficos": [...]},   # só os ativos, por `tipo` (D-237)
      "capa_sha256": ...,
      "lacunas": [{"tipo": "template", "fasciculo": "F1"}, {"tipo": "variavel", "nome": "..."}],
    }

Cada infográfico (o que `servicos/f2.gerar` consome):

    {"tipo", "titulo",                    # rótulo do TipoInfografico
     "passos": [ligados, na ordem de PASSOS (models/revista.py)],
     "habilidade": str,
     "textos": {"descritor", "progressao", "habilidades"},  # passo desligado: ""
     "etapas": [{"etapa", "rotulo", "marca", "codigo", "texto"[, "junta_marca", "junta_habilidade"]}],
                                          # ordem do referencial, só as gravadas; mescla já aplicada (D-301)
                                          # habilidades desligado: codigo e texto ""; com progressao também: []
     "itens": [{"posicao", "etapa", "rotulo", "descritor"[, "habilidade"], "imagem", "imagem_sha256", "texto_alternativo", "analise"}]
     [, "por_nivel": True]}               # passo tarefas desligado: [] (D-243)
                                          # por_nivel e habilidade só nos componentes de TAREFAS_POR_NIVEL
                                          # (D-305): o hash de LP não muda; foto antiga não tem a chave

Só `textos.*` e `itens[].analise` são HTML (`texto.renderizar`, variáveis contadas em `usadas`); o resto
é texto cru (o f2.svg faz o autoescape). `imagem`/`imagem_sha256` nulos saem "" (o hash não varia
entre os dois); `rotulo` de item sem etapa: "".

`titulo` e `corpo` são HTML já escapado (o `titulo` pode ter o `<span class="variavel-vazia">`):
quem consome usa `|safe`/innerHTML, nunca como texto.
Linha da tarefa com arquivo: `item: {"id": <nome sem extensão>, "tipo": <extensão>}` (o JS monta
`arquivos/itens/<id>.<tipo>`), mais `"alt"` quando a tarefa tem texto alternativo (D-180);
sem arquivo, sem a chave.
Fascículo sem template: `secoes` None e `faixa` com o HTML da faixa vermelha (D-116).
Variável vazia: já sai de `texto.renderizar` como `<span class="variavel-vazia">` (D-139).
Os valores das variáveis e o nome do projeto não entram aqui, só os textos renderizados:
assim uma variável usada só no LP não muda o hash do MT (D-125). Exceção: `pd01`..`pdNN`
são os rótulos dos padrões em `dados[etapa]["padroes"]`, então mudam o hash de toda revista
que tem aquele padrão. `pdNN` vazio no projeto vale `CorPadrao.nome` do ano (D-175): mudar o
nome do ano muda o hash só das revistas que não sobrescrevem.
"""

import contextlib
import contextvars
import hashlib
import json
from pathlib import PurePosixPath

from django.db.models import Prefetch

from nucleo import texto
from nucleo.models import (
    CorPadrao,
    Corte,
    Descritor,
    FotoRevista,
    MatrizEtapaCC,
    ProjetoCor,
    ProjetoPasso,
    Revista,
    RevistaFasciculo,
    RevistaInfografico,
    RevistaInfograficoItem,
    RevistaSecao,
    Tarefa,
    TemplateVersao,
)
from nucleo.models.revista import PASSOS, TAREFAS_POR_NIVEL, EtapaReferencial, Motivo, TipoInfografico
from nucleo.variaveis import VARIAVEIS

VAZIO = "---"  # linha sem habilidade (CONTEUDO_VAZIO do contrato)
FAIXA_SEM_TEMPLATE = '<div class="faixa-vermelha" role="alert">Falta escolher o template do {}.</div>'


def carregar(pk):
    """Revista com projeto, parceiro_ano, parceiro e ano num SELECT só (o resolver lê todos)."""
    return Revista.objects.select_related("projeto__parceiro_ano__parceiro", "projeto__ano").get(pk=pk)


def canonico(obj):
    """JSON canônico do hash (D-125): chaves ordenadas, separadores fixos, UTF-8."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256(obj):
    return hashlib.sha256(canonico(obj).encode()).hexdigest()


# --- Escala do F1 (portado de contrato/schemas.ts, generalizado para N padrões) ---------


def padrao_da_tarefa(fim, cortes):
    """Âncora maior (D-044, D-058): o padrão mais alto cujo início é < fim (topo aberto)."""
    return 1 + sum(c < fim for c in cortes)


def padrao_do_nivel(nivel, cortes):
    """padraoDoNivel: nível igual ao corte já é do padrão de cima."""
    return 1 + sum(c <= nivel for c in cortes)


def niveis_do_passo(minimo, maximo, passo):
    """niveisDoPasso: min + k·passo < max, crescentes."""
    return list(range(minimo, maximo, passo))


def escala(tarefas, cortes, minimo, maximo, passo):
    """`scale` de um descritor: {"padrao-1".."padrao-n": linhas de cima para baixo}, n = cortes + 1.

    `tarefas`: [(inicio, fim, texto, arquivo[, alt])]. Cada uma vai para o padrão da âncora maior.
    Com passo, cada nível do passo sem tarefa começando nele vira uma linha "---" no padrão
    do nível, mesmo dentro do intervalo de uma tarefa mais larga (linhasVaziasDoPasso, D-155);
    passo nulo = sem linhas vazias (D-091).
    """
    saida = {f"padrao-{k}": [] for k in range(1, len(cortes) + 2)}
    for inicio, fim, conteudo, arquivo, *extra in tarefas:
        linha = {"level": inicio, "fim": fim, "content": conteudo}
        if arquivo:
            caminho = PurePosixPath(arquivo)
            linha["item"] = {"id": caminho.stem, "tipo": caminho.suffix.lstrip(".")}
            if extra and extra[0]:
                linha["item"]["alt"] = extra[0]
        saida[f"padrao-{padrao_da_tarefa(fim, cortes)}"].append(linha)
    if passo:
        existentes = {t[0] for t in tarefas}
        for nivel in niveis_do_passo(minimo, maximo, passo):
            if nivel not in existentes:
                saida[f"padrao-{padrao_do_nivel(nivel, cortes)}"].append(
                    {"level": nivel, "fim": min(nivel + passo, maximo), "content": VAZIO}
                )
    for linhas in saida.values():
        linhas.sort(key=lambda linha: -linha["level"])  # estável: mesmo nível mantém a ordem
    return saida


def rotulo_do_padrao(k, valores):
    """Rótulo do padrão k na escala: `pdNN` efetivo (projeto, senão o nome do ano: D-175).
    Vazio: o próprio `{{pdNN}}`, que o JS destaca como variável vazia (D-116). Texto puro: o JS escapa."""
    nome = f"pd{k:02d}"
    valor = valores.get(nome)
    return f"{{{{{nome}}}}}" if valor is None or not str(valor).strip() else str(valor)


_LOTE = contextvars.ContextVar("resolver_lote", default=None)


@contextlib.contextmanager
def lote():
    """Várias revistas resolvidas na mesma requisição (listas do Painel, Projetos e Impresso, D-322): os
    descritores de cada MEC são lidos uma vez e servem a todas. Vale só dentro do bloco: nada sobrevive
    à requisição, então nenhuma edição fica de fora. Só para leitura: dentro do bloco, a simulação do
    "Validado" (`perdem_validado`) e qualquer gravação não veriam os descritores mudados."""
    token = _LOTE.set({})
    try:
        yield
    finally:
        _LOTE.reset(token)


def _descritores(mecs):
    """{mec_id: [Descritor com tarefa_set]}, na ordem do editor. Dentro de `lote()`, só as MECs ainda não lidas."""
    memo = _LOTE.get()
    faltam = [m.pk for m in mecs if memo is None or m.pk not in memo]
    lidos = {pk: [] for pk in faltam}
    for d in (
        Descritor.objects.filter(matriz_etapa_cc__in=faltam)  # lista vazia: sem SELECT
        .prefetch_related(Prefetch("tarefa_set", queryset=Tarefa.objects.order_by("ordem", "pk")))
        .order_by("ordem", "codigo")
    ):
        lidos[d.matriz_etapa_cc_id].append(d)
    if memo is None:
        return lidos
    memo.update(lidos)
    return {m.pk: memo[m.pk] for m in mecs}


def _f1_escalas(revista, projeto, variaveis):
    pa = projeto.parceiro_ano
    cortes = list(
        Corte.objects.filter(parceiro_ano=pa, componente_id=revista.componente_id)
        .select_related("etapa")
        .order_by("etapa__ordem", "etapa__codigo")
    )
    from nucleo.servicos import etapa_projeto  # importa este módulo: no topo seria circular

    pares = etapa_projeto.mecs_por_etapa(projeto, revista.componente_id, [c.etapa_id for c in cortes]) if cortes else {}
    mecs = {e: etapa_projeto.vigente(*par) for e, par in pares.items()}
    # D-053, D-091: existir a linha é "sobrescrevi"; passo nulo nela é "sem linhas vazias".
    passos = {
        p.etapa_id: p.passo
        for p in ProjetoPasso.objects.filter(projeto=projeto, componente_id=revista.componente_id)
    }
    descritores = _descritores(mecs.values())

    etapas, dados, lacunas = [], {}, []
    for corte in cortes:
        etapa, valores = corte.etapa, corte.valores
        mec = mecs.get(etapa.pk)
        passo = passos[etapa.pk] if etapa.pk in passos else (mec.passo if mec else None)
        n = len(valores) + 1
        chave = etapa.codigo.lower()
        etapas.append(chave)
        if mec and etapa_projeto.pendente(mec):
            lacunas.append({"tipo": "base", "etapa": chave})
        dados[chave] = {
            "scaleRange": {"min": 0, "max": etapa.escala_max},
            "cortes": {f"padrao-{i}": v for i, v in enumerate(valores, 1)},
            "padroes": [{"chave": f"padrao-{k}", "rotulo": rotulo_do_padrao(k, variaveis)} for k in range(1, n + 1)],
        }
        for d in descritores.get(mec.pk if mec else None, []):
            tarefas = [(t.inicio, t.fim, t.texto, t.arquivo, t.texto_alternativo) for t in d.tarefa_set.all()]
            dados[chave][d.codigo] = {
                "description": d.descricao,
                "prerequisites": list(d.prerequisitos),
                "bncc": {
                    "practices": d.praticas,
                    "knowledge": d.conhecimento,
                    "skills": [s for s in (d.habilidades_relacionadas, d.habilidade_correspondente) if s],
                },
                "scale": escala(tarefas, valores, 0, etapa.escala_max, passo),
            }
        # A ordem do editor (D-291): lista própria, porque o hash ordena as chaves e a perderia.
        dados[chave]["ordem"] = [d.codigo for d in descritores.get(mec.pk if mec else None, [])]
    return etapas, dados, lacunas


def cores_efetivas(revista, projeto, padroes):
    """Cores 1..padroes: ProjetoCor sobrescreve CorPadrao do ano (D-060, D-064)."""
    cores = dict(CorPadrao.objects.filter(ano_id=revista.ano_id).values_list("padrao", "cor"))
    cores.update(ProjetoCor.objects.filter(projeto=projeto).values_list("padrao", "cor"))
    return {f"padrao-{k}": cores[k] for k in range(1, padroes + 1) if k in cores}


# --- Textos -----------------------------------------------------------------------


def versao_atual(template_id):
    return TemplateVersao.objects.filter(template_id=template_id).order_by("-numero").first()


def secoes_efetivas(fasciculo):
    """[(id, titulo, corpo)] do RevistaFasciculo: última versão do template, com as cópias
    no lugar das seções editadas (D-104, D-115). None sem template.

    `RevistaSecao.texto` é só o corpo: o título não é editável e vem do template.
    Cópia de seção que saiu do template continua, com o título da versão de onde saiu.
    """
    if fasciculo is None or fasciculo.template_id is None:
        return None
    versao = versao_atual(fasciculo.template_id)
    if versao is None:
        return None
    copias = {
        c.secao: c
        for c in RevistaSecao.objects.filter(revista_fasciculo=fasciculo)
        .select_related("template_versao")
        .order_by("secao")  # ordem estável das órfãs: entra no hash
    }
    saida = []
    for id_, (titulo, corpo) in texto.secoes(versao.texto).items():
        copia = copias.pop(id_, None)
        saida.append((id_, titulo, copia.texto if copia else corpo))
    for id_, copia in copias.items():
        saida.append((id_, texto.secoes(copia.template_versao.texto).get(id_, ("", ""))[0], copia.texto))
    return saida


def valores_das_variaveis(projeto):
    pa = projeto.parceiro_ano
    valores = {v.nome: getattr(projeto, v.nome) for v in VARIAVEIS if not v.automatica}
    # pdNN vazio no projeto: vale o nome do padrão no ano (D-175), no rótulo da escala e nos textos.
    for k, nome in CorPadrao.objects.filter(ano_id=projeto.ano_id).values_list("padrao", "nome"):
        if not str(valores[f"pd{k:02d}"] or "").strip():
            valores[f"pd{k:02d}"] = nome
    valores.update(nome_parceiro=pa.parceiro.nome, nome_projeto=projeto.nome, ano=str(projeto.ano.ano))
    return valores


def _etapas(etapas, tabela):
    """Linhas do referencial no resolvido, já com a mescla aplicada (D-301): `junta_marca` herda a marca
    da etapa de cima (não gravada: sem marca); `junta_habilidade` sai sem código e texto. 1EF não junta.
    As chaves `junta_*` só entram quando ligadas e com a tabela visível: quem não mescla mantém o hash."""
    valores, rotulos = EtapaReferencial.values, dict(EtapaReferencial.choices)
    marcas, saida = {}, []
    for e in etapas:
        i = valores.index(e.etapa)
        jm, jh = i > 0 and e.junta_marca, i > 0 and e.junta_habilidade
        marcas[e.etapa] = marcas.get(valores[i - 1], "") if jm else e.marca
        linha = {"etapa": e.etapa, "rotulo": rotulos[e.etapa], "marca": marcas[e.etapa],
                 "codigo": e.codigo if tabela and not jh else "", "texto": e.texto if tabela and not jh else ""}
        if tabela:
            linha.update({k: True for k, v in (("junta_marca", jm), ("junta_habilidade", jh)) if v})
        saida.append(linha)
    return saida


def _infograficos(revista, renderizado):
    """Infográficos ativos no formato do topo. `renderizado(texto)`: HTML, contando as variáveis.

    Entrar no resolvido muda o hash: derruba o "Validado" de toda revista uma vez (D-237).
    """
    ordem = {e: i for i, e in enumerate(EtapaReferencial.values)}
    rotulos = dict(EtapaReferencial.choices)
    saida = []
    for inf in (
        RevistaInfografico.objects.filter(revista=revista, arquivado_em__isnull=True)
        .order_by("tipo")
        .select_related("componente")  # TAREFAS_POR_NIVEL sem consulta a mais
        .prefetch_related(
            "revistainfograficoetapa_set",
            Prefetch("revistainfograficoitem_set", queryset=RevistaInfograficoItem.objects.order_by("posicao")),
        )
    ):
        etapas = sorted(inf.revistainfograficoetapa_set.all(), key=lambda e: ordem[e.etapa])
        # Etapa invisível sai do hash (D-243): código e texto só aparecem na tabela (habilidades),
        # a marca também na progressão; sem os dois passos, nada da etapa aparece.
        tabela = "habilidades" not in inf.passos_desligados
        if not tabela and "progressao" in inf.passos_desligados:
            etapas = []
        por_nivel = inf.componente.codigo in TAREFAS_POR_NIVEL
        saida.append({
            **({"por_nivel": True} if por_nivel else {}),
            "tipo": inf.tipo,
            "titulo": TipoInfografico(inf.tipo).label,
            "passos": [p for p in PASSOS if p not in inf.passos_desligados],
            "habilidade": inf.habilidade,
            "textos": {  # texto de passo desligado é invisível: não renderiza, não conta variável
                "descritor": renderizado(inf.texto_descritor),
                **{chave: "" if passo in inf.passos_desligados else renderizado(getattr(inf, f"texto_{chave}"))
                   for chave, passo in (("progressao", "progressao"), ("habilidades", "habilidades"),
                                        ("tarefas", "tarefas"), ("fechamento_tarefas", "tarefas"))},
            },
            "etapas": _etapas(etapas, tabela),
            "itens": [
                {
                    "posicao": i.posicao, "etapa": i.etapa, "rotulo": rotulos.get(i.etapa, ""), "descritor": i.descritor,
                    **({"habilidade": i.habilidade} if por_nivel else {}),
                    "imagem": i.imagem or "", "imagem_sha256": i.imagem_sha256 or "",
                    "texto_alternativo": i.texto_alternativo, "analise": renderizado(i.analise),
                }
                for i in inf.revistainfograficoitem_set.all()
            ] if "tarefas" not in inf.passos_desligados else [],  # invisível: fora do hash e do zip (D-243)
        })  # fmt: skip
    return saida


# --- Resolver, hash e impresso ---------------------------------------------------


def resolver(revista):
    """Revista montada (formato no topo do módulo). Arquivada: a foto de arquivamento (D-117).

    Passe a revista de `carregar(pk)`: com outra instância, cada FK do projeto é um SELECT a mais.
    """
    if revista.arquivada_em is not None:
        foto = (
            FotoRevista.objects.filter(revista=revista, motivo=Motivo.ARQUIVAMENTO)
            .order_by("-criada_em", "-pk")
            .first()
        )
        if foto is not None:
            return foto.conteudo

    projeto = revista.projeto
    valores = valores_das_variaveis(projeto)
    fasciculos = {f.fasciculo: f for f in RevistaFasciculo.objects.filter(revista=revista)}
    lacunas, usadas = [], set()

    def textos(fasciculo):
        efetivas = secoes_efetivas(fasciculos.get(fasciculo))
        if efetivas is None:
            lacunas.append({"tipo": "template", "fasciculo": fasciculo})
            return {"secoes": None, "faixa": FAIXA_SEM_TEMPLATE.format(fasciculo)}
        secoes = []
        for id_, titulo, corpo in efetivas:
            usadas.update(texto.variaveis_usadas(titulo), texto.variaveis_usadas(corpo))
            secoes.append(
                {
                    "id": id_,
                    "titulo": texto.renderizar_texto_puro(titulo, valores),
                    "corpo": texto.renderizar(corpo, valores),
                }
            )
        return {"secoes": secoes}

    def renderizado(corpo):
        usadas.update(texto.variaveis_usadas(corpo))
        return texto.renderizar(corpo, valores)

    etapas, dados, lacunas_f1 = _f1_escalas(revista, projeto, valores)
    lacunas += lacunas_f1  # base (etapa do projeto)
    padroes = max((len(d["padroes"]) for d in dados.values()), default=0)
    usadas.update(f"pd{k:02d}" for k in range(1, padroes + 1))  # rótulos da escala: só os padrões que a revista tem
    f1 = {"etapas": etapas, "dados": dados, "cores": cores_efetivas(revista, projeto, padroes), **textos("F1")}
    f2 = {**textos("F2"), "infograficos": _infograficos(revista, renderizado)}
    # Mesmo critério de "vazio" de texto._valor.
    lacunas += [
        {"tipo": "variavel", "nome": n}
        for n in sorted(usadas)
        if valores.get(n) is None or not str(valores[n]).strip()
    ]
    return {"f1": f1, "f2": f2, "capa_sha256": revista.capa_sha256, "lacunas": lacunas}


def hash_validado(revista, resolvido=None):
    """sha256 do JSON canônico do resolvido. O resolvido já traz o imagem_sha256 dos itens dos
    infográficos e o capa_sha256, então trocar uma imagem ou a capa muda o hash (D-118, D-237).
    `resolvido`: reaproveita um já montado."""
    return sha256(resolver(revista) if resolvido is None else resolvido)


def impresso_de(resolvido):
    """Parte do resolvido que o impresso confere: escalas, cores e textos do F1; seções e infográficos
    do F2, estes sem a imagem dos itens (trocar a imagem não deixa o impresso pendente, D-118).
    Sem SVG nem capa (D-066, D-072, D-077, D-112). Serve também para fotos antigas (S13): sem a
    chave `infograficos`, lista vazia (o diff mostra os infográficos como novos)."""
    f1, f2 = resolvido["f1"], resolvido["f2"]
    sem_imagem = lambda i: {k: v for k, v in i.items() if k not in ("imagem", "imagem_sha256")}  # noqa: E731
    return {
        "f1": {k: f1.get(k) for k in ("etapas", "dados", "cores", "secoes")},
        "f2": {
            "secoes": f2.get("secoes"),
            "infograficos": [inf | {"itens": [sem_imagem(i) for i in inf["itens"]]} for inf in f2.get("infograficos", [])],
        },
    }


def conteudo_impresso(revista):
    return impresso_de(resolver(revista))


# --- Seções desatualizadas (pendências: servicos/pendencias.py) ---------------------


def secoes_desatualizadas(revista):
    """Cópias (RevistaSecao) cuja seção mudou no template depois da versão de onde saíram (D-115).

    Só avisa; não bloqueia o "Validado" (D-087). Seção que saiu do template conta como mudada.
    """
    atuais, saida = {}, []
    copias = (
        RevistaSecao.objects.filter(revista_fasciculo__revista=revista)
        .select_related("template_versao", "revista_fasciculo")
        .order_by("revista_fasciculo__fasciculo", "secao")
    )
    for copia in copias:
        if copia.template_id not in atuais:
            atuais[copia.template_id] = texto.secoes(versao_atual(copia.template_id).texto)
        base = texto.secoes(copia.template_versao.texto).get(copia.secao)
        if base != atuais[copia.template_id].get(copia.secao):
            saida.append(copia)
    return saida
