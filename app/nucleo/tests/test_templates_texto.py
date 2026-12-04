"""Regra dos templates de texto comum ao admin e à tela B: seções do F2, rótulos, impacto e as migrações 0023, 0025,
0028, 0031, 0034 e 0035."""

import importlib
import re

from django.apps import apps
from django.conf import settings
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from nucleo import texto
from nucleo.management.commands.carregar_templates import AVISO
from nucleo.models import Revista, RevistaFasciculo, RevistaInfografico, RevistaSecao, Template, TemplateVersao
from nucleo.servicos.resolver import versao_atual
from nucleo.templates_texto import impacto, rotulo
from nucleo.tests.test_resolver import F2_LP, Mundo

SEED = settings.BASE_DIR / "templates_seed" / "2026"


class SecoesF2Test(SimpleTestCase):
    def test_rotulos_do_f2(self):
        self.assertEqual(rotulo("passo-tarefas"), "Texto do tour: 4 Tarefas")
        self.assertEqual(rotulo("passo-descritor"), "Texto do tour: 1 Descritor")
        self.assertEqual(rotulo("fechamento-alfa"), "Agora é com você (Alfa)")
        self.assertEqual(rotulo("fechamento"), "Fechamento")
        self.assertEqual(texto.SECOES_F2, ("abertura", "passo-descritor", "passo-habilidades", "passo-progressao",
                                           "passo-tarefas", "fechamento-alfa", "fechamento-outras"))


class ImpactoTest(TestCase):
    def test_impacto_nao_tem_mais_ids_faltando(self):
        Mundo.montar(self)
        linhas = impacto(self.templates["LP", "F2"], "## abertura\nA\n\nx\n")
        self.assertTrue(linhas)
        self.assertTrue(all("ids_faltando" not in x for x in linhas))


class Migracao0023Test(TestCase):
    """Molde: test_migracao_cria_os_infograficos... (test_cascata.py). Importa a função da migração."""

    def setUp(self):
        Mundo.montar(self)
        self.mod = importlib.import_module("nucleo.migrations.0023_template_f2_secoes")
        self.rev = self.go["LP"]
        self.rf = RevistaFasciculo.objects.get(revista=self.rev, fasciculo="F2")
        self.tpl = self.templates["LP", "F2"]
        self.v1 = versao_atual(self.tpl.pk)
        for secao, corpo in (("abertura", "A"), ("passo2", "P2"), ("dlg-p2", "Progressão"), ("dlg-p3", "Habilidades")):
            RevistaSecao.objects.create(
                revista_fasciculo=self.rf, template=self.tpl, secao=secao, texto=corpo, template_versao=self.v1
            )

    def migrar(self):
        self.mod.criar(apps, None)

    def secoes(self):
        return set(RevistaSecao.objects.filter(revista_fasciculo=self.rf).values_list("secao", flat=True))

    def test_template_ganha_a_versao_seguinte_com_as_9_secoes(self):
        self.migrar()
        for cc in ("LP", "MT"):
            versoes = TemplateVersao.objects.filter(template=self.templates[cc, "F2"]).order_by("numero")
            self.assertEqual([v.numero for v in versoes], [1, 2])
            self.assertEqual(list(texto.secoes(versoes[1].texto)), list(self.mod.SECOES_F2))  # as 9 da época
            m31 = importlib.import_module("nucleo.migrations.0031_tarefas_fechamento_por_tipo")
            m34 = importlib.import_module("nucleo.migrations.0034_fechamento_por_tipo")
            m38 = importlib.import_module("nucleo.migrations.0038_infografico_textos_tarefas")
            depois = m38.sem_dialogos(m34.por_tipo(m31.por_tipo(versoes[1].texto, cc == "LP"), cc == "MT"))
            texto.validar(depois, "F2")  # válido depois da 0031, da 0034 e da 0038 (D-306, D-312, D-323)
        self.assertEqual(TemplateVersao.objects.get(template=self.tpl, numero=1).texto, F2_LP)

    def test_f1_e_outro_componente_ficam(self):
        outro = Template.objects.create(ano=self.ano, componente=self.mt, fasciculo="F2", nome="Outro")
        v1_outro = TemplateVersao.objects.create(template=outro, numero=1, texto=F2_LP)
        rf_outro = RevistaFasciculo.objects.get(revista=self.pe["MT"], fasciculo="F2")
        rf_outro.template = outro
        rf_outro.save()
        for secao in ("passo2", "dlg-p3"):
            RevistaSecao.objects.create(
                revista_fasciculo=rf_outro, template=outro, secao=secao, texto="Cópia.", template_versao=v1_outro
            )
        self.mt.codigo = "XX"
        self.mt.save()
        self.migrar()
        self.assertEqual(TemplateVersao.objects.filter(template=outro).count(), 1)
        self.assertEqual(TemplateVersao.objects.filter(template=self.templates["LP", "F1"]).count(), 1)
        copias = RevistaSecao.objects.filter(revista_fasciculo=rf_outro, template=outro)
        self.assertEqual(set(copias.values_list("secao", flat=True)), {"passo2", "dlg-p3"})
        info = RevistaInfografico.objects.filter(revista=self.pe["MT"]).first()
        self.assertEqual((info.texto_progressao, info.texto_habilidades), ("", ""))

    def test_copias_dlg_p2_e_p3_viram_textos_do_infografico_outras(self):
        self.migrar()
        info = RevistaInfografico.objects.get(revista=self.rev, tipo="outras")
        self.assertEqual((info.texto_progressao, info.texto_habilidades), ("Progressão", "Habilidades"))

    def test_so_preenche_campo_vazio(self):
        RevistaInfografico.objects.filter(revista=self.rev, tipo="outras").update(texto_habilidades="Já escrito")
        self.migrar()
        info = RevistaInfografico.objects.get(revista=self.rev, tipo="outras")
        self.assertEqual((info.texto_progressao, info.texto_habilidades), ("Progressão", "Já escrito"))

    def test_revista_so_com_alfa_recebe_no_alfa(self):
        RevistaInfografico.objects.filter(revista=self.rev, tipo="outras").delete()
        alfa = RevistaInfografico.objects.create(revista=self.rev, tipo="alfa", componente=self.lp, ano=self.ano)
        self.migrar()
        alfa.refresh_from_db()
        self.assertEqual((alfa.texto_progressao, alfa.texto_habilidades), ("Progressão", "Habilidades"))

    def test_texto_congelado_e_o_do_seed(self):
        seed = AVISO.sub("", (SEED / "f2-lp.hbs").read_text(encoding="utf-8-sig"))
        m25 = importlib.import_module("nucleo.migrations.0025_tarefas_fechamento_sem_lp")
        m31 = importlib.import_module("nucleo.migrations.0031_tarefas_fechamento_por_tipo")
        m34 = importlib.import_module("nucleo.migrations.0034_fechamento_por_tipo")
        m36 = importlib.import_module("nucleo.migrations.0036_url_template_lp")
        m38 = importlib.import_module("nucleo.migrations.0038_infografico_textos_tarefas")
        frio = m34.por_tipo(m31.por_tipo(self.mod.TEXTO_F2.replace(m25.RETIRAR, ""), lp=True), mt=False)
        self.assertEqual(
            # a 0025 tirou um parágrafo do seed; a 0031 dividiu o tarefas-fechamento e trouxe os textos de 27/11;
            # a 0034 dividiu o fechamento (no LP, as duas iguais); a 0036 pôs a URL do template no lugar do #pendente;
            # a 0038 tirou os diálogos e o fechamento das tarefas e fixou os títulos dos passos (D-323)
            m38.sem_dialogos(frio.replace(m36.ANTIGO, m36.NOVO)), seed,
            "A migração 0023 é histórica: não a altere. Se o seed do F2 mudou de propósito, ajuste este teste.",
        )

    def test_apaga_as_copias_fora_das_8_secoes_e_mantem_a_abertura(self):
        self.migrar()
        self.assertEqual(self.secoes(), {"abertura"})

    def test_idempotente(self):
        self.migrar()
        self.migrar()
        self.assertEqual(versao_atual(self.tpl.pk).numero, 2)


class Migracao0025Test(TestCase):
    """Molde: Migracao0023Test. Importa a função da migração."""

    def setUp(self):
        self.m23 = importlib.import_module("nucleo.migrations.0023_template_f2_secoes")
        self.mod = importlib.import_module("nucleo.migrations.0025_tarefas_fechamento_sem_lp")
        Mundo.montar(self, f2_lp=self.m23.TEXTO_F2)
        self.tpl = self.templates["LP", "F2"]
        self.v1 = versao_atual(self.tpl.pk)
        self.corpo = texto.secoes(self.m23.TEXTO_F2)["tarefas-fechamento"][1]

    def copia(self, revista, corpo):
        rf = RevistaFasciculo.objects.get(revista=revista, fasciculo="F2")
        return RevistaSecao.objects.create(
            revista_fasciculo=rf, template=self.tpl, secao="tarefas-fechamento", texto=corpo, template_versao=self.v1
        )

    def migrar(self):
        self.mod.frente(apps, None)

    def test_template_ganha_versao_sem_o_paragrafo_e_a_anterior_fica(self):
        self.migrar()
        self.migrar()  # idempotente
        v2 = versao_atual(self.tpl.pk)
        self.assertEqual(v2.numero, 2)
        self.assertNotIn(self.mod.PARAGRAFO, v2.texto)
        self.assertEqual(v2.texto, self.m23.TEXTO_F2.replace(self.mod.RETIRAR, ""))
        self.assertIn("Fechamento das tarefas\n\nEssa trajetória", v2.texto)
        self.assertEqual(TemplateVersao.objects.get(pk=self.v1.pk).texto, self.m23.TEXTO_F2)
        self.assertEqual(TemplateVersao.objects.filter(template=self.templates["LP", "F1"]).count(), 1)
        self.assertEqual(TemplateVersao.objects.filter(template=self.templates["MT", "F2"]).count(), 1)  # sem o parágrafo

    def test_copia_com_o_paragrafo_perde_o_paragrafo(self):
        c = self.copia(self.go["LP"], self.corpo)
        self.migrar()
        c.refresh_from_db()
        self.assertEqual(c.texto, self.corpo.replace(self.mod.RETIRAR, ""))
        self.assertTrue(c.texto.startswith("Essa trajetória"))
        self.assertEqual(c.template_versao_id, versao_atual(self.tpl.pk).pk)  # já tem a mudança: não fica desatualizada

    def test_copia_de_versao_mais_antiga_continua_desatualizada(self):
        TemplateVersao.objects.create(template=self.tpl, numero=2, texto=self.m23.TEXTO_F2 + "\n")  # outra mudança depois da cópia
        c = self.copia(self.go["LP"], self.corpo)
        self.migrar()
        c.refresh_from_db()
        self.assertNotIn(self.mod.PARAGRAFO, c.texto)
        self.assertEqual(c.template_versao_id, self.v1.pk)  # falta a mudança da versão 2: o aviso continua

    def test_copia_editada_fica(self):
        editado = self.corpo.replace("tirinha", "tira", 1)
        c = self.copia(self.go["LP"], editado)
        self.migrar()
        c.refresh_from_db()
        self.assertEqual(c.texto, editado)

    def test_revista_arquivada_fica(self):
        c = self.copia(self.pe["LP"], self.corpo)
        Revista.objects.filter(pk=self.pe["LP"].pk).update(arquivada_em="2026-10-29T12:00:00Z")
        self.migrar()
        c.refresh_from_db()
        self.assertEqual(c.texto, self.corpo)


class Migracao0028Test(TestCase):
    """D-296: o F1 perde a seção fechamento no template e nas cópias. Importa a função da migração."""

    COM = "## introducao\nTítulo\n\nIntro.\n\n## fechamento\nUtilização\n\nFim.\n\n- um\n"

    def setUp(self):
        self.mod = importlib.import_module("nucleo.migrations.0028_f1_sem_fechamento")
        Mundo.montar(self)
        self.tpl = self.templates["LP", "F1"]
        self.v = TemplateVersao.objects.create(template=self.tpl, numero=2, texto=self.COM)

    def copia(self, revista, secao):
        rf = RevistaFasciculo.objects.get(revista=revista, fasciculo="F1")
        return RevistaSecao.objects.create(
            revista_fasciculo=rf, template=self.tpl, secao=secao, texto="Meu.", template_versao=self.v
        )

    def test_template_ganha_versao_sem_o_fechamento_e_a_anterior_fica(self):
        self.mod.frente(apps, None)
        self.mod.frente(apps, None)  # idempotente
        v3 = versao_atual(self.tpl.pk)
        self.assertEqual((v3.numero, v3.texto), (3, "## introducao\nTítulo\n\nIntro.\n"))
        texto.validar(v3.texto, "F1")  # levanta se a versão nova for inválida
        self.assertEqual(TemplateVersao.objects.get(pk=self.v.pk).texto, self.COM)
        self.assertEqual(versao_atual(self.templates["MT", "F2"].pk).numero, 1)  # o F2 não muda

    def test_fechamento_no_meio_sai_e_o_resto_fica(self):
        meio = "## fechamento\nF\n\nFim.\n\n## introducao\nT\n\nIntro.\n"
        self.assertEqual(self.mod.sem_fechamento(meio), "## introducao\nT\n\nIntro.\n")

    def test_apaga_so_a_copia_do_fechamento_do_f1(self):
        self.copia(self.go["LP"], "fechamento")
        intro = self.copia(self.go["LP"], "introducao")
        rf2 = RevistaFasciculo.objects.get(revista=self.go["LP"], fasciculo="F2")
        f2 = RevistaSecao.objects.create(
            revista_fasciculo=rf2, template=self.templates["LP", "F2"], secao="fechamento", texto="F2.",
            template_versao=versao_atual(self.templates["LP", "F2"].pk),
        )
        self.mod.frente(apps, None)
        self.assertEqual(
            set(RevistaSecao.objects.values_list("pk", flat=True)), {intro.pk, f2.pk}
        )


class Migracao0031Test(TestCase):
    """D-306: tarefas-fechamento vira -alfa e -outras; LP recebe os textos novos. Importa a função da migração."""

    ANTES = (
        "## abertura\nA\n\nOlá.\n\n## tarefas-fechamento\nFechamento das tarefas\n\nEditado na tela.\n\n"
        "## fechamento\nAgora é com você\n\nFim antigo.\n"
    )

    def setUp(self):
        self.mod = importlib.import_module("nucleo.migrations.0031_tarefas_fechamento_por_tipo")
        Mundo.montar(self)
        self.vs = {
            cc: TemplateVersao.objects.create(template=self.templates[cc, "F2"], numero=2, texto=self.ANTES)
            for cc in ("LP", "MT")
        }

    def migrar(self):
        self.mod.frente(apps, None)

    def test_mt_divide_com_o_mesmo_texto_e_mantem_o_resto(self):
        self.migrar()
        self.migrar()  # idempotente
        v = versao_atual(self.templates["MT", "F2"].pk)
        self.assertEqual(v.numero, 3)
        self.assertEqual(
            v.texto,
            "## abertura\nA\n\nOlá.\n\n"
            "## tarefas-fechamento-alfa\nFechamento das tarefas\n\nEditado na tela.\n\n"
            "## tarefas-fechamento-outras\nFechamento das tarefas\n\nEditado na tela.\n\n"
            "## fechamento\nAgora é com você\n\nFim antigo.\n",
        )
        self.assertEqual(TemplateVersao.objects.get(pk=self.vs["MT"].pk).texto, self.ANTES)  # a anterior fica

    def test_lp_recebe_os_textos_novos_e_valida(self):
        self.migrar()
        s = texto.secoes(versao_atual(self.templates["LP", "F2"].pk).texto)
        self.assertEqual(s["abertura"], ("A", "Olá."))
        self.assertTrue(s["tarefas-fechamento-alfa"][1].startswith("Ao analisar todos os itens"))
        self.assertTrue(s["tarefas-fechamento-outras"][1].startswith("Ao analisar conjuntamente"))
        self.assertIn("[**Acesse aqui** o template do Infográfico.](#pendente)", s["fechamento"][1])
        for _, corpo in s.values():
            texto.validar_corpo(corpo)  # levanta se o corpo novo sair do formato

    def test_seed_lp_inteiro_sai_valido(self):
        seed = AVISO.sub("", (SEED / "f2-lp.hbs").read_text(encoding="utf-8-sig"))
        texto.validar(seed, "F2")

    def test_copia_vira_as_duas_novas_com_o_mesmo_texto(self):
        rf = RevistaFasciculo.objects.get(revista=self.go["LP"], fasciculo="F2")
        RevistaSecao.objects.create(
            revista_fasciculo=rf, template=self.templates["LP", "F2"], secao="tarefas-fechamento", texto="Meu.",
            template_versao=self.vs["LP"],
        )
        self.migrar()
        self.assertEqual(
            sorted(RevistaSecao.objects.filter(revista_fasciculo=rf).values_list("secao", "texto")),
            [("tarefas-fechamento-alfa", "Meu."), ("tarefas-fechamento-outras", "Meu.")],
        )


class Migracao0037Test(TestCase):
    """D-319: a URL do template do infográfico de MT troca o `#pendente` só em MT. Importa a migração."""

    def setUp(self):
        self.mod = importlib.import_module("nucleo.migrations.0037_url_template_mt")
        Mundo.montar(self)
        self.antes = (
            "## abertura\nA\n\nOlá.\n\n"
            "## fechamento-alfa\nAgora é com você\n\n[**Acesse aqui** o template.](#pendente)\n\n"
            "## fechamento-outras\nAgora é com você\n\n[**Acesse aqui** o template.](#pendente) Fim.\n"
        )
        for cc in ("LP", "MT"):
            TemplateVersao.objects.create(template=self.templates[cc, "F2"], numero=2, texto=self.antes)

    def migrar(self):
        self.mod.frente(apps, None)

    def test_mt_troca_os_dois_links_e_e_idempotente(self):
        self.migrar()
        self.migrar()
        v = versao_atual(self.templates["MT", "F2"].pk)
        self.assertEqual(v.numero, 3)
        self.assertEqual(v.texto.count(self.mod.URL), 2)
        self.assertNotIn("#pendente", v.texto)
        for _, corpo in texto.secoes(v.texto).values():
            texto.validar_corpo(corpo)

    def test_lp_nao_muda(self):
        self.migrar()
        self.assertEqual(versao_atual(self.templates["LP", "F2"].pk).numero, 2)

    def test_template_sem_pendente_fica(self):
        TemplateVersao.objects.create(template=self.templates["MT", "F2"], numero=3, texto="## abertura\nA\n\nEditada.\n")
        self.migrar()
        self.assertEqual(versao_atual(self.templates["MT", "F2"].pk).numero, 3)

    def test_copias_da_revista(self):
        rf = RevistaFasciculo.objects.get(revista=self.go["MT"], fasciculo="F2")
        tpl, v = self.templates["MT", "F2"], versao_atual(self.templates["MT", "F2"].pk)

        def copia(secao, corpo):
            return RevistaSecao.objects.create(revista_fasciculo=rf, template=tpl, secao=secao, texto=corpo, template_versao=v)

        pendente, editada = copia("fechamento-alfa", "[Acesse](#pendente)"), copia("fechamento-outras", "Meu.")
        self.migrar()
        pendente.refresh_from_db()
        editada.refresh_from_db()
        self.assertEqual(pendente.texto, f"[Acesse]({self.mod.URL})")
        self.assertEqual(editada.texto, "Meu.")

    def test_seeds(self):
        lp = AVISO.sub("", (SEED / "f2-lp.hbs").read_text(encoding="utf-8-sig"))
        mt = AVISO.sub("", (SEED / "f2-mt.hbs").read_text(encoding="utf-8-sig"))
        self.assertEqual(mt.count(self.mod.URL), 2)
        self.assertNotIn("#pendente", mt)
        self.assertNotIn("Template_MT.pdf", lp)  # cada componente com o seu PDF
        self.assertNotIn("#pendente", lp)
        texto.validar(mt, "F2")


class Migracao0036Test(TestCase):
    """D-318: a URL do template do infográfico de LP troca o `#pendente` só em LP. Importa a migração."""

    def setUp(self):
        self.mod = importlib.import_module("nucleo.migrations.0036_url_template_lp")
        Mundo.montar(self)
        self.antes = (
            "## abertura\nA\n\nOlá.\n\n"
            "## fechamento-alfa\nAgora é com você\n\n[**Acesse aqui** o template.](#pendente)\n\n"
            "## fechamento-outras\nAgora é com você\n\n[**Acesse aqui** o template.](#pendente) Fim.\n"
        )
        for cc in ("LP", "MT"):
            TemplateVersao.objects.create(template=self.templates[cc, "F2"], numero=2, texto=self.antes)

    def migrar(self):
        self.mod.frente(apps, None)

    def test_lp_troca_os_dois_links_e_e_idempotente(self):
        self.migrar()
        self.migrar()
        v = versao_atual(self.templates["LP", "F2"].pk)
        self.assertEqual(v.numero, 3)
        self.assertEqual(v.texto.count(self.mod.URL), 2)
        self.assertNotIn("#pendente", v.texto)
        for _, corpo in texto.secoes(v.texto).values():
            texto.validar_corpo(corpo)

    def test_mt_continua_pendente(self):
        self.migrar()
        self.assertEqual(versao_atual(self.templates["MT", "F2"].pk).numero, 2)

    def test_template_sem_pendente_fica(self):
        TemplateVersao.objects.create(template=self.templates["LP", "F2"], numero=3, texto="## abertura\nA\n\nEditada.\n")
        self.migrar()
        self.assertEqual(versao_atual(self.templates["LP", "F2"].pk).numero, 3)

    def test_copias_da_revista(self):
        rf = RevistaFasciculo.objects.get(revista=self.go["LP"], fasciculo="F2")
        tpl, v = self.templates["LP", "F2"], versao_atual(self.templates["LP", "F2"].pk)

        def copia(secao, corpo):
            return RevistaSecao.objects.create(revista_fasciculo=rf, template=tpl, secao=secao, texto=corpo, template_versao=v)

        pendente, editada = copia("fechamento-alfa", "[Acesse](#pendente)"), copia("fechamento-outras", "Meu.")
        self.migrar()
        pendente.refresh_from_db()
        editada.refresh_from_db()
        self.assertEqual(pendente.texto, f"[Acesse]({self.mod.URL})")
        self.assertEqual(editada.texto, "Meu.")

    def test_seeds(self):
        lp = AVISO.sub("", (SEED / "f2-lp.hbs").read_text(encoding="utf-8-sig"))
        mt = AVISO.sub("", (SEED / "f2-mt.hbs").read_text(encoding="utf-8-sig"))
        self.assertEqual(lp.count(self.mod.URL), 2)
        self.assertNotIn("#pendente", lp)
        self.assertNotIn("#pendente", mt)  # a URL de MT chegou depois, na 0037 (D-319)
        texto.validar(lp, "F2")


class Migracao0035Test(TestCase):
    """D-317: o MT recebe o "Agora é com você" de Outras do Word de 30/11 e fica com as 2 seções de "Fechamento das
    tarefas" vazias. Importa a migração."""

    def setUp(self):
        self.mod = importlib.import_module("nucleo.migrations.0035_textos_f2_mt")
        Mundo.montar(self)
        m = self.mod
        self.antes = (
            "## abertura\nA\n\nOlá.\n\n"
            f"## tarefas-fechamento-alfa\nFechamento das tarefas\n\n{m.TAREFAS_ANTIGO}\n\n"
            f"## tarefas-fechamento-outras\nFechamento das tarefas\n\n{m.TAREFAS_ANTIGO}\n\n"
            "## fechamento-alfa\nAgora é com você\n\nAlfa.\n\n"
            f"## fechamento-outras\nAgora é com você\n\n{m.FECHAMENTO_ANTIGO}\n"
        )
        for cc in ("LP", "MT"):
            TemplateVersao.objects.create(template=self.templates[cc, "F2"], numero=2, texto=self.antes)

    def migrar(self):
        self.mod.frente(apps, None)

    def secoes_mt(self):
        return texto.secoes(versao_atual(self.templates["MT", "F2"].pk).texto)

    def test_mt_troca_as_secoes_e_e_idempotente(self):
        self.migrar()
        self.migrar()
        self.assertEqual(versao_atual(self.templates["MT", "F2"].pk).numero, 3)
        s = self.secoes_mt()
        self.assertEqual(s["abertura"], ("A", "Olá."))
        self.assertEqual(s["fechamento-alfa"], ("Agora é com você", "Alfa."))
        self.assertIn("Referencial Curricular da Rede", s["fechamento-outras"][1])
        self.assertIn("[**Acesse aqui** o template do Infográfico.](#pendente)", s["fechamento-outras"][1])
        self.assertEqual(s["tarefas-fechamento-alfa"], ("Fechamento das tarefas", ""))
        self.assertEqual(s["tarefas-fechamento-outras"], ("Fechamento das tarefas", ""))
        for _, corpo in s.values():
            if corpo:
                texto.validar_corpo(corpo)

    def test_lp_nao_muda(self):
        self.migrar()
        self.assertEqual(versao_atual(self.templates["LP", "F2"].pk).numero, 2)

    def test_secao_editada_na_tela_fica(self):
        TemplateVersao.objects.create(
            template=self.templates["MT", "F2"], numero=3, texto=self.antes.replace("Essa trajetória", "Editada", 1)
        )
        self.migrar()
        s = self.secoes_mt()
        self.assertTrue(s["tarefas-fechamento-alfa"][1].startswith("Editada"))  # a editada fica
        self.assertEqual(s["tarefas-fechamento-outras"][1], "")  # a que era o seed esvazia

    def test_copias_da_revista(self):
        rf = RevistaFasciculo.objects.get(revista=self.go["MT"], fasciculo="F2")
        tpl, v = self.templates["MT", "F2"], versao_atual(self.templates["MT", "F2"].pk)

        def copia(secao, corpo):
            return RevistaSecao.objects.create(revista_fasciculo=rf, template=tpl, secao=secao, texto=corpo, template_versao=v)

        copia("fechamento-outras", self.mod.FECHAMENTO_ANTIGO)
        copia("tarefas-fechamento-alfa", self.mod.TAREFAS_ANTIGO)
        copia("tarefas-fechamento-outras", "Meu.")
        copia("abertura", "Meu.")
        self.migrar()
        copias = dict(RevistaSecao.objects.filter(revista_fasciculo=rf).values_list("secao", "texto"))
        # a de tarefas igual ao antigo foi apagada; as editadas ficam
        self.assertEqual(copias, {"fechamento-outras": self.mod.FECHAMENTO_NOVO, "tarefas-fechamento-outras": "Meu.",
                                  "abertura": "Meu."})  # fmt: skip

    def test_seed_de_mt(self):
        seed = AVISO.sub("", (SEED / "f2-mt.hbs").read_text(encoding="utf-8-sig"))
        s = texto.secoes(seed)
        m37 = importlib.import_module("nucleo.migrations.0037_url_template_mt")  # a 0037 pôs a URL de MT no link
        self.assertEqual(s["fechamento-outras"][1], self.mod.FECHAMENTO_NOVO.replace(m37.ANTIGO, m37.NOVO))
        self.assertNotIn("tarefas-fechamento-alfa", s)  # D-323: o fechamento das tarefas é campo do infográfico
        texto.validar(seed, "F2")
        sem_abertura = re.sub(r"(## abertura\n[^\n]*\n)\n.*?(?=^## )", r"\1\n", seed, count=1, flags=re.S | re.M)
        with self.assertRaisesMessage(ValidationError, "Seção abertura: corpo vazio."):
            texto.validar(sem_abertura, "F2")  # as demais seções continuam obrigatórias


class Migracao0034Test(TestCase):
    """D-312: fechamento vira -alfa e -outras; o MT Alfa recebe o texto do Word. Importa a função da migração."""

    ANTES = "## abertura\nA\n\nOlá.\n\n## fechamento\nAgora é com você\n\nEditado na tela.\n"

    def setUp(self):
        self.mod = importlib.import_module("nucleo.migrations.0034_fechamento_por_tipo")
        Mundo.montar(self)
        self.vs = {
            cc: TemplateVersao.objects.create(template=self.templates[cc, "F2"], numero=2, texto=self.ANTES)
            for cc in ("LP", "MT")
        }

    def migrar(self):
        self.mod.frente(apps, None)

    def test_lp_divide_com_o_mesmo_texto(self):
        self.migrar()
        self.migrar()  # idempotente
        v = versao_atual(self.templates["LP", "F2"].pk)
        self.assertEqual(v.numero, 3)
        self.assertEqual(
            v.texto,
            "## abertura\nA\n\nOlá.\n\n"
            "## fechamento-alfa\nAgora é com você\n\nEditado na tela.\n\n"
            "## fechamento-outras\nAgora é com você\n\nEditado na tela.\n",
        )
        self.assertEqual(TemplateVersao.objects.get(pk=self.vs["LP"].pk).texto, self.ANTES)  # a anterior fica

    def test_mt_alfa_recebe_o_word_e_outras_fica(self):
        self.migrar()
        s = texto.secoes(versao_atual(self.templates["MT", "F2"].pk).texto)
        self.assertIn("estudantes do 3º ano", s["fechamento-alfa"][1])
        self.assertIn("[**Acesse aqui** o template do Infográfico.](#pendente)", s["fechamento-alfa"][1])
        self.assertEqual(s["fechamento-outras"], ("Agora é com você", "Editado na tela."))
        for _, corpo in s.values():
            texto.validar_corpo(corpo)

    def test_seeds_sao_os_da_migracao(self):
        for cc in ("lp", "mt"):
            seed = AVISO.sub("", (SEED / f"f2-{cc}.hbs").read_text(encoding="utf-8-sig"))
            texto.validar(seed, "F2")
            self.assertNotIn("## fechamento\n", seed)
        mt = texto.secoes(AVISO.sub("", (SEED / "f2-mt.hbs").read_text(encoding="utf-8-sig")))
        m37 = importlib.import_module("nucleo.migrations.0037_url_template_mt")  # a 0037 pôs a URL de MT no link
        frio = self.mod.FECHAMENTO_MT_ALFA.partition("\n\n")[2].strip()
        self.assertEqual(mt["fechamento-alfa"][1], frio.replace(m37.ANTIGO, m37.NOVO))

    def test_copia_do_f2_vira_as_duas_e_a_do_f1_fica(self):
        rf2 = RevistaFasciculo.objects.get(revista=self.go["LP"], fasciculo="F2")
        rf1 = RevistaFasciculo.objects.get(revista=self.go["LP"], fasciculo="F1")
        for rf, cc in ((rf2, "F2"), (rf1, "F1")):
            RevistaSecao.objects.create(revista_fasciculo=rf, template=self.templates["LP", cc], secao="fechamento",
                                        texto="Meu.", template_versao=versao_atual(self.templates["LP", cc].pk))  # fmt: skip
        self.migrar()
        self.assertEqual(
            sorted(RevistaSecao.objects.filter(revista_fasciculo=rf2).values_list("secao", "texto")),
            [("fechamento-alfa", "Meu."), ("fechamento-outras", "Meu.")],
        )
        self.assertEqual(list(RevistaSecao.objects.filter(revista_fasciculo=rf1).values_list("secao", flat=True)),
                         ["fechamento"])  # fmt: skip


class Migracao0038Test(TestCase):
    """D-323: um clique, um campo. Os diálogos e o fechamento das tarefas saem do template e vão para o infográfico;
    os passo-* ficam com o título fixo. Importa a função da migração."""

    ANTES = (
        "<!-- revisar -->\n## abertura\nA\n\nOlá.\n\n## passo-descritor\nDescritor antigo\n\nBalão.\n\n"
        "## dlg-descritor\nDescritor\n\nGenérico.\n\n## dlg-tarefas\nTarefas\n\nAqui, os itens.\n\n"
        "## tarefas-fechamento-alfa\nFechamento das tarefas\n\nDo Alfa.\n\n"
        "## tarefas-fechamento-outras\nFechamento das tarefas\n\nDas outras.\n\n"
        "## fechamento-outras\nAgora é com você\n\nFim.\n"
    )

    def setUp(self):
        self.mod = importlib.import_module("nucleo.migrations.0038_infografico_textos_tarefas")
        Mundo.montar(self)
        self.tpl = self.templates["LP", "F2"]
        self.v = TemplateVersao.objects.create(template=self.tpl, numero=2, texto=self.ANTES)
        self.rf = RevistaFasciculo.objects.get(revista=self.go["LP"], fasciculo="F2")
        self.inf = RevistaInfografico.objects.get(revista=self.go["LP"], tipo="outras")

    def migrar(self):
        self.mod.frente(apps, None)

    def test_template_perde_as_4_secoes_e_ganha_os_titulos_fixos(self):
        self.migrar()
        self.migrar()  # idempotente
        v = versao_atual(self.tpl.pk)
        self.assertEqual(v.numero, 3)
        self.assertEqual(
            v.texto,
            "<!-- revisar -->\n## abertura\nA\n\nOlá.\n\n## passo-descritor\nDescritor\n\nBalão.\n\n"
            "## fechamento-outras\nAgora é com você\n\nFim.\n",
        )
        self.assertEqual(TemplateVersao.objects.get(pk=self.v.pk).texto, self.ANTES)  # a anterior fica

    def test_campo_sem_o_dialogo_recebe_o_dialogo_antes(self):
        RevistaInfografico.objects.filter(pk=self.inf.pk).update(texto_descritor="Específico.")
        self.migrar()
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.texto_descritor, "Genérico.\n\nEspecífico.")

    def test_campo_que_ja_comeca_com_o_dialogo_fica(self):
        RevistaInfografico.objects.filter(pk=self.inf.pk).update(texto_descritor="Genérico.\n\nEspecífico.")
        self.migrar()
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.texto_descritor, "Genérico.\n\nEspecífico.")

    def test_campo_com_crlf_que_ja_comeca_com_o_dialogo_fica(self):
        # A ficha grava \r\n; o template sai normalizado. Sem normalizar os dois lados, o ❶ duplicava (revisão final).
        TemplateVersao.objects.create(
            template=self.tpl, numero=3, texto=self.ANTES.replace("Genérico.", "Genérico.\n\nSegundo.")
        )
        campo = "Genérico.\r\n\r\nSegundo.\r\n\r\nEspecífico."
        RevistaInfografico.objects.filter(pk=self.inf.pk).update(texto_descritor=campo)
        self.migrar()
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.texto_descritor, campo)

    def test_campo_com_espacos_diferentes_do_template_fica(self):
        campo = "Genérico. \n\n\nEspecífico."  # o template diz "Genérico."; espaço sobrando não é texto novo
        RevistaInfografico.objects.filter(pk=self.inf.pk).update(texto_descritor=campo)
        self.migrar()
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.texto_descritor, campo)

    def test_campo_vazio_recebe_so_o_dialogo(self):
        RevistaInfografico.objects.filter(pk=self.inf.pk).update(texto_descritor="")
        self.migrar()
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.texto_descritor, "Genérico.")

    def test_tarefas_e_fechamento_do_tipo_vao_para_o_infografico(self):
        self.migrar()
        self.inf.refresh_from_db()
        self.assertEqual((self.inf.texto_tarefas, self.inf.texto_fechamento_tarefas), ("Aqui, os itens.", "Das outras."))

    def test_copia_da_revista_vale_e_e_apagada(self):
        for secao, corpo in (("dlg-tarefas", "Itens desta revista."), ("abertura", "Minha abertura.")):
            RevistaSecao.objects.create(
                revista_fasciculo=self.rf, template=self.tpl, secao=secao, texto=corpo, template_versao=self.v
            )
        self.migrar()
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.texto_tarefas, "Itens desta revista.")
        self.assertEqual(list(RevistaSecao.objects.filter(revista_fasciculo=self.rf).values_list("secao", flat=True)), ["abertura"])

    def test_campo_ja_preenchido_fica(self):
        RevistaInfografico.objects.filter(pk=self.inf.pk).update(texto_tarefas="Já escrito")
        self.migrar()
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.texto_tarefas, "Já escrito")
