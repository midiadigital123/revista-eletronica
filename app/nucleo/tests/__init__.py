import re
from html import unescape

from django.conf import settings
from django.test import Client, SimpleTestCase
from django.test.utils import ContextList

# D-298: com a chave ligada, toda cascata de LP de 2026 nasceria com o seed dos Word (pendências e hashes
# diferentes, imagens gravadas no media/). Desligada aqui; test_cascata_infografico religa.
# ponytail: setting mudado no import do pacote de testes; com mais chaves assim, um TEST_RUNNER próprio
settings.INFOGRAFICOS_DO_SEED = False

CARREGANDO = re.compile(r"<div [^>]*data-carregando[^>]*hx-get=\"([^\"]+)\"[^>]*>.*?</div>", re.S)


class ClienteNavegador(Client):
    """Faz com o carregamento adiado (D-322, `_componentes/carregando.html`) o que o navegador faz: a página com o
    "Calculando…" busca o fragmento pelo HTMX ao abrir. Devolve a resposta do fragmento (contexto e templates das
    linhas) com o HTML da página inteira, o aviso trocado pelo fragmento. Pedido HTMX e página sem o aviso: como o
    Client. A casca sozinha se testa com `django.test.Client` (test_lote.CascaTest)."""

    def get(self, path, data=None, follow=False, secure=False, *, headers=None, **extra):
        pagina = super().get(path, data, follow, secure, headers=headers, **extra)
        if pagina.status_code != 200 or "HX-Request" in (headers or {}) or "HTTP_HX_REQUEST" in extra:
            return pagina
        if not pagina.get("Content-Type", "").startswith("text/html"):
            return pagina
        html = pagina.content.decode()
        m = CARREGANDO.search(html)
        if not m:
            return pagina
        parte = super().get(unescape(m[1]), secure=secure, headers={**(headers or {}), "HX-Request": "true"}, **extra)
        if parte.status_code == 200:
            parte.content = (html[: m.start()] + parte.content.decode() + html[m.end() :]).encode()
            # A casca primeiro: as mensagens saem nela (o fragmento as vê vazias); as linhas só existem no fragmento.
            parte.context = ContextList(_contextos(pagina.context) + _contextos(parte.context))
            parte.templates = pagina.templates + parte.templates
        return parte


def _contextos(c):
    return list(c) if isinstance(c, ContextList) else [] if c is None else [c]


SimpleTestCase.client_class = ClienteNavegador  # toda TestCase vê as telas como o navegador mostra
