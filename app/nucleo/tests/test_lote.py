"""D-322: as listas (Painel, Projetos, Impresso) resolvem as revistas num `resolver.lote()`, que lê os
descritores de cada MEC uma vez, e o markdown é memoizado. O resultado tem de ser o mesmo de sem eles."""

from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from nucleo import texto
from nucleo.models import Revista
from nucleo.servicos import resolver
from nucleo.tests.test_admin_projeto import Base
from nucleo.tests.test_resolver import Mundo, usuario


def selects_de_descritor(consultas):
    return sum('FROM "descritor"' in c["sql"] for c in consultas.captured_queries)


class LoteTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        Mundo.montar(cls)  # GO e PE com cortes diferentes sobre a mesma matriz

    def revistas(self):
        return [resolver.carregar(pk) for pk in Revista.objects.order_by("pk").values_list("pk", flat=True)]

    def test_mesmo_resultado_e_cada_mec_lida_uma_vez(self):
        with CaptureQueriesContext(connection) as sem:
            fora = [resolver.resolver(r) for r in self.revistas()]
        with CaptureQueriesContext(connection) as com, resolver.lote():
            dentro = [resolver.resolver(r) for r in self.revistas()]
        self.assertGreater(len(fora), 2)
        self.assertEqual(dentro, fora)
        self.assertEqual(selects_de_descritor(sem), len(fora))
        self.assertLess(selects_de_descritor(com), selects_de_descritor(sem))

    def test_fora_do_bloco_nada_fica_guardado(self):
        with resolver.lote():
            resolver.resolver(self.revistas()[0])
        self.assertIsNone(resolver._LOTE.get())
        with CaptureQueriesContext(connection) as c:
            resolver.resolver(self.revistas()[0])
        self.assertEqual(selects_de_descritor(c), 1)


class RenderizarMemoTest(TestCase):
    def test_respeita_o_valor_de_cada_variavel(self):
        corpo = "Olá, **{{x}}** e {{y}}."
        original = texto._renderizar.__wrapped__
        for valores in ({"x": "A", "y": "<b>"}, {"x": "B", "y": "<b>"}, {"x": None, "y": 3}, {}):
            usados = tuple(sorted((n, None if valores.get(n) is None else str(valores[n])) for n in ("x", "y")))
            self.assertEqual(texto.renderizar(corpo, valores), original(corpo, usados))
        self.assertIn("<strong>A</strong>", texto.renderizar(corpo, {"x": "A"}))
        self.assertIn("<strong>B</strong>", texto.renderizar(corpo, {"x": "B"}))
        self.assertIn("&lt;b&gt;", texto.renderizar(corpo, {"y": "<b>"}))
        self.assertIn("variavel-vazia", texto.renderizar(corpo, {"x": "  "}))


class CascaTest(Base):
    """D-322: o GET normal de Painel, Projetos e Impresso devolve só a casca (sem resolver revista) com o cartão
    "Calculando…"; o HTMX busca as linhas. `Client` puro: o ClienteNavegador emendaria o fragmento."""

    client_class = Client
    HTMX = {"HTTP_HX_REQUEST": "true"}

    def telas(self):
        return {
            "painel": (reverse("painel", args=[2026]), {}),
            "projetos": (reverse("ui_projeto_lista", args=[2026]), {}),
            "impresso": (reverse("ui_impresso", args=[2026]), {"parte": "lista"}),
        }

    def test_casca_rapida_e_fragmento_com_as_linhas(self):
        for nome, (url, extra) in self.telas().items():
            with self.subTest(nome), CaptureQueriesContext(connection) as c:
                casca = self.client.get(url)
            self.assertContains(casca, "data-carregando")
            self.assertContains(casca, "Calculando a situação das revistas")
            self.assertEqual(selects_de_descritor(c), 0, nome)  # nenhuma revista resolvida
            self.assertLess(len(c), 20, nome)
            self.assertIn("HX-Request", casca["Vary"], nome)
            parte = self.client.get(url, extra, **self.HTMX)
            self.assertNotContains(parte, "data-carregando")
            self.assertContains(parte, str(self.go["LP"]))

    def test_sem_permissao_casca_e_fragmento(self):
        self.client.force_login(usuario("nada"))
        for nome in ("painel", "impresso"):
            url, extra = self.telas()[nome]
            with self.subTest(nome):
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.get(url, extra, **self.HTMX).status_code, 403)
        self.client.logout()
        url, extra = self.telas()["projetos"]
        self.assertEqual(self.client.get(url).status_code, 302)  # só login: anônimo vai ao login
        self.assertEqual(self.client.get(url, extra, **self.HTMX).status_code, 302)
