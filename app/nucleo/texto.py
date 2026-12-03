"""Templates de texto: seções, validação e renderização (D-105, D-114, D-123, D-125).

Formato: Markdown restrito (negrito, itálico, parágrafos, listas, link https (D-307) e fórmula `$LaTeX$` (D-314)) com
`{{variavel}}` da lista fixa `VARIAVEIS`. Não há motor Handlebars: a variável
é só um marcador trocado pelo valor escapado.

O documento é uma sequência de seções `## id`. Em toda seção a 1ª linha é o
título (texto puro) e o resto é o corpo em Markdown.
"""

import difflib
import functools
import re
from collections import Counter
import secrets
from html import escape, unescape

from django.core.exceptions import ValidationError
from django.utils.html import strip_tags
from latex2mathml.converter import convert as latex_para_mathml
from markdown_it import MarkdownIt

from nucleo.variaveis import VARIAVEIS

NOMES = frozenset(v.nome for v in VARIAVEIS)

SECAO = re.compile(r"^## +(\S+) *$", re.M)
VAR = re.compile(r"\{\{([a-z_][a-z0-9_]*)\}\}")
CHAVES = re.compile(r"\{\{[^{}]*\}\}|\{\{|\}\}|[{}]")  # linear: sem .*? (ReDoS)
CONTROLE = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f‪-‮⁦-⁩]")  # controle e bidi
REF_LINK = re.compile(r"^ {0,3}\[[^\]]+\]:", re.M)  # definição de referência some do token stream

# Teto do texto de um template, em caracteres (form do admin e preview recusam acima).
# O maior seed de 2026 (f2-mt.hbs) tem ~9,6 mil: 100 mil dá folga de 10x.
TEXTO_MAX = 100_000

SECOES_F1 = ("introducao",)
SECOES_F2 = (
    "abertura", "passo-descritor", "passo-habilidades", "passo-progressao", "passo-tarefas",
    "dlg-descritor", "dlg-tarefas", "tarefas-fechamento-alfa", "tarefas-fechamento-outras",
    "fechamento-alfa", "fechamento-outras",  # "Agora é com você" por tipo (D-312)
)  # fmt: skip
SECOES = {"F1": SECOES_F1, "F2": SECOES_F2}
# Seções que podem ficar sem corpo (D-317): MT não tem "Fechamento das tarefas"; o campo fica vazio, no template,
# para a Pedagógica preencher se mudar de ideia. Vazia, a página F2 não mostra o bloco (`f2.html`).
SECOES_OPCIONAIS = ("tarefas-fechamento-alfa", "tarefas-fechamento-outras")

# Marcador neutro da variável: caracteres de uso privado do Unicode em volta de um
# nonce por chamada. O markdown-it os trata como letras (nem pontuação nem espaço),
# então `**{{x}}**` continua negrito, e eles não abrem nenhuma regra. O nonce
# impede forjar o marcador (inclusive por entidade, como `&#xE000;`).
INI, FIM = "\ue000", "\ue001"

# Link (D-307): só `https://…`, aberto em outra aba, ou `#pendente` (endereço ainda não definido), que sai como
# a variável vazia: vermelho no preview e sem link.
PENDENTE = "#pendente"


def _href_ok(href):
    return href == PENDENTE or href.startswith("https://")


def _links(state):
    """Regra do markdown-it: dá a cada link o destino da revista; link fora da regra vira <span> sem destino."""
    for tok in state.tokens:
        aberto = None
        for t in tok.children or []:
            if t.type == "link_open":
                href = t.attrGet("href") or ""
                if href.startswith("https://"):
                    t.attrs = {"href": href, "target": "_blank", "rel": "noopener"}
                else:
                    t.tag, t.attrs = "span", ({"class": "variavel-vazia"} if href == PENDENTE else {})
                aberto = t
            elif t.type == "link_close" and aberto is not None:
                t.tag, aberto = aberto.tag, None


# Fórmula (D-314): `$\frac{6}{180} = \frac{15}{x}$` vira MathML, que o navegador desenha sem JS nem fonte.
# Regra do Pandoc contra dinheiro: o `$` de abertura não vem colado a letra ou dígito ("R$5") e tem não-espaço
# depois; o de fechamento tem não-espaço antes e não é seguido de dígito ("$5 a $10").
FORMULA = re.compile(r"(?<![\w$\\])\$(?=[^\s$])([^$\n]*?[^\s$\\])\$(?!\d)")
# \href e \style do LaTeX viram atributos no MathML: link javascript: e CSS não entram na revista.
ATRIBUTO_PROIBIDO = re.compile(r'\s(?:href|style|class|id)="[^"]*"')


def _formula(state, silent):
    m = FORMULA.match(state.src, state.pos)
    if not m:
        return False
    if not silent:
        state.push("formula", "math", 0).content = m[1]
    state.pos = m.end()
    return True


def _mathml(latex):
    try:
        mathml = ATRIBUTO_PROIBIDO.sub("", latex_para_mathml(latex))
    except Exception:  # LaTeX que o conversor não entende: sai o texto, a página não quebra
        return escape(f"${latex}$")
    return mathml.replace("<math ", f'<math alttext="{escape(latex)}" ', 1)


# Renderização: só as regras do formato; o resto (imagem, título, HTML, código) sai como texto literal,
# mesmo que tenha escapado da validação.
_md = MarkdownIt("zero", {"html": False}).enable(["emphasis", "list", "newline", "escape", "entity", "link"])
_md.core.ruler.push("links_revista", _links)
_md.inline.ruler.before("escape", "formula", _formula)  # antes do escape e da ênfase: x_1 e \{ ficam no LaTeX
_md.add_render_rule("formula", lambda self, tokens, idx, options, env: _mathml(tokens[idx].content))

# Validação: CommonMark completo com HTML ligado, para enxergar o que é recusado.
_md_validacao = MarkdownIt("commonmark")
TOKENS_BLOCO = {
    "paragraph_open", "paragraph_close", "inline",
    "bullet_list_open", "bullet_list_close", "ordered_list_open", "ordered_list_close",
    "list_item_open", "list_item_close",
}  # fmt: skip
TOKENS_INLINE = {
    "text", "text_special", "softbreak", "hardbreak", "strong_open", "strong_close", "em_open", "em_close",
    "link_open", "link_close",  # o destino passa por _erros_links
}  # fmt: skip
NOMES_TOKEN = {
    "heading_open": "título (#)",
    "link_open": "link",
    "image": "imagem",
    "html_block": "HTML",
    "html_inline": "HTML",
}


def _blocos(texto):
    """[(id, titulo, corpo)] na ordem do texto, mais o que vier antes da 1ª seção."""
    partes = SECAO.split(texto.lstrip("\ufeff").replace("\r\n", "\n"))
    antes, resto = partes[0], partes[1:]
    blocos = []
    for i in range(0, len(resto), 2):
        titulo, _, corpo = resto[i + 1].strip("\n").partition("\n")
        blocos.append((resto[i], titulo.strip(), corpo.strip()))
    return antes, blocos


def secoes(texto):
    """{id: (titulo, corpo)}. Seção repetida: vale a última (validar recusa)."""
    return {id_: (titulo, corpo) for id_, titulo, corpo in _blocos(texto)[1]}


def variaveis_usadas(texto):
    return set(VAR.findall(texto)) & NOMES


def _proibidos(markdown, permitidos):
    """Nomes dos recursos fora de `permitidos` encontrados no Markdown."""
    achados = []
    for tok in _md_validacao.parse(FORMULA.sub("x", markdown)):
        for t in [tok, *(tok.children or [])]:
            if t.type not in permitidos | {"inline"}:
                nome = NOMES_TOKEN.get(t.type, t.type.removesuffix("_open"))
                if nome not in achados:
                    achados.append(nome)
    return achados


def validar(texto, fasciculo):
    """Levanta ValidationError com todos os problemas do template."""
    erros = []
    antes, blocos = _blocos(texto)
    if antes.strip():
        erros.append("Há texto antes da primeira seção (## id).")
    if CONTROLE.search(texto):
        erros.append("Há caracteres de controle ou de direção de texto (bidi).")
    if REF_LINK.search(texto):
        erros.append("Há definição de referência de link ([x]: ...).")

    ids = [b[0] for b in blocos]
    for id_ in sorted(i for i, n in Counter(ids).items() if n > 1):  # Counter: linear (o preview chama a cada digitação)
        erros.append(f"Seção repetida: {id_}.")

    if fasciculo not in SECOES:
        raise ValueError(f"fascículo desconhecido: {fasciculo}")
    faltando = [s for s in SECOES[fasciculo] if s not in ids]
    estranhas = [i for i in ids if i not in SECOES[fasciculo]]
    if faltando:
        erros.append(f"Seções obrigatórias faltando: {', '.join(faltando)}.")
    if estranhas:
        erros.append(f"Seções não previstas no {fasciculo}: {', '.join(estranhas)}.")

    for id_, titulo, corpo in blocos:
        if not titulo:
            erros.append(f"Seção {id_}: falta o título (1ª linha).")
        elif ruins := _proibidos(titulo, {"paragraph_open", "paragraph_close", "text", "text_special"}):
            erros.append(f"Seção {id_}: o título é texto puro; tem {', '.join(ruins)}.")
        if corpo or id_ not in SECOES_OPCIONAIS:
            erros += _erros_corpo(corpo, f"Seção {id_}: ")

    erros += _erros_variaveis(texto)
    if erros:
        raise ValidationError(erros)


def _erros_corpo(corpo, prefixo=""):
    if not corpo:
        return [f"{prefixo}corpo vazio."]
    if ruins := _proibidos(corpo, TOKENS_BLOCO | TOKENS_INLINE):
        return [f"{prefixo}recurso não permitido: {', '.join(ruins)}."]
    return _erros_links(corpo, prefixo)


def _erros_links(corpo, prefixo):
    ruins = [
        t.attrGet("href") or "(vazio)"
        for tok in _md_validacao.parse(corpo)
        for t in tok.children or []
        if t.type == "link_open" and not _href_ok(t.attrGet("href") or "")
    ]
    if ruins:
        return [f"{prefixo}link só com https://… ou {PENDENTE}; tem {', '.join(dict.fromkeys(ruins))}."]
    return []


def _erros_variaveis(texto):
    sobras = CHAVES.findall(VAR.sub(lambda m: "" if m[1] in NOMES else m[0], FORMULA.sub("", texto)))
    if sobras:
        return [f"Variáveis fora da lista ou chaves soltas: {', '.join(dict.fromkeys(sobras))}."]
    return []


def validar_corpo(corpo):
    """Corpo de uma seção sozinho (cópia da revista, D-115): as regras do `validar`, sem título.
    Uma linha `## id` no corpo partiria a seção; o Markdown já a recusa como título (#)."""
    erros = []
    if CONTROLE.search(corpo):
        erros.append("Há caracteres de controle ou de direção de texto (bidi).")
    if REF_LINK.search(corpo):
        erros.append("Há definição de referência de link ([x]: ...).")
    erros += _erros_corpo(corpo.strip(), "Corpo: ") + _erros_variaveis(corpo)
    if erros:
        raise ValidationError(erros)


def _valor(nome, valores):
    valor = valores.get(nome)
    if valor is None or not str(valor).strip():  # sem valor: destaque no preview e "Validado" bloqueado (D-100)
        return f'<span class="variavel-vazia">{{{{{nome}}}}}</span>'
    return escape(str(valor))


def renderizar(corpo, valores):
    """Markdown restrito -> HTML. Os valores entram escapados, depois do markdown-it,
    então não viram formatação nem são escapados duas vezes. Memo (D-322): a saída depende só do corpo e
    dos valores (como texto) das variáveis que ele usa, e as listas renderizam o mesmo texto em dezenas de revistas."""
    usados = tuple(sorted({(n, None if valores.get(n) is None else str(valores[n])) for n in VAR.findall(corpo)}))
    return _renderizar(corpo, usados)


@functools.lru_cache(maxsize=4096)  # ponytail: ~1 MB de HTML no pior caso; medir se os textos crescerem muito
def _renderizar(corpo, usados):
    valores = dict(usados)
    nomes, nonce = [], secrets.token_hex(8)
    marcador = re.compile(INI + nonce + r"(\d+)" + FIM)

    def marcar(m):
        nomes.append(m[1])
        return f"{INI}{nonce}{len(nomes) - 1}{FIM}"

    marcado = VAR.sub(marcar, corpo.replace(INI, "").replace(FIM, ""))
    return marcador.sub(lambda m: _valor(nomes[int(m[1])], valores), _md.render(marcado))


def renderizar_texto_puro(texto, valores):
    """Título: texto escapado com as variáveis trocadas, sem Markdown."""
    return VAR.sub(lambda m: _valor(m[1], valores), escape(texto))


def _lista(m):
    itens = re.findall(r"<li>(.*?)</li>", m[2], re.S)
    return "".join(f"{f'{i}.' if m[1] == 'ol' else '-'} {item.strip()}\n" for i, item in enumerate(itens, 1))


def html_para_texto(html):
    """HTML renderizado -> texto para o impresso (S13): volta a marcação do Markdown restrito
    (**negrito**, *itálico*, "1." e "-" nas listas, [link](https://…), $fórmula$), para que mudar só a formatação ou o
    endereço apareça no diff e o texto copiado a mantenha; fim de parágrafo e <br> viram quebra."""
    html = re.sub(r'<math alttext="([^"]*)".*?</math>', r"$\1$", html or "", flags=re.S)  # fórmula: o LaTeX
    html = re.sub(r"<strong>(.*?)</strong>", r"**\1**", html, flags=re.S)
    html = re.sub(r"<em>(.*?)</em>", r"*\1*", html, flags=re.S)
    html = re.sub(r'<a href="([^"]*)"[^>]*>(.*?)</a>', r"[\2](\1)", html, flags=re.S)
    html = re.sub(r"<(ol|ul)[^>]*>(.*?)</\1>", _lista, html, flags=re.S)
    html = re.sub(r"</p>|<br\s*/?>", "\n", html)
    return re.sub(r"\n{3,}", "\n\n", unescape(strip_tags(html))).strip()


def partes(velho, novo):
    """[(igual|del|ins, texto)] por palavra; cada palavra leva o espaço que a segue. A comparação ignora
    esse espaço (a última palavra não tem), e o trecho igual sai com o espaço do texto novo (no fim do trecho, do lado que tiver)."""
    a, b = re.findall(r"\S+\s*", velho), re.findall(r"\S+\s*", novo)
    saida = []
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, [p.strip() for p in a], [p.strip() for p in b], autojunk=False).get_opcodes():
        if op == "equal":
            saida.append(("igual", "".join(b[j0 : j1 - 1]) + max(a[i1 - 1], b[j1 - 1], key=len)))  # o espaço de quem tem
            continue
        if i1 > i0:
            saida.append(("del", "".join(a[i0:i1])))
        if j1 > j0:
            saida.append(("ins", "".join(b[j0:j1])))
    return saida
