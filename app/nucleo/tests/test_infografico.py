import hashlib
from importlib import import_module

from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from nucleo.infografico import form_do_campo, grade_referencial
from nucleo.models import (
    Ano,
    Componente,
    Parceiro,
    ParceiroAno,
    Projeto,
    Revista,
    RevistaInfografico,
    RevistaInfograficoEtapa,
    RevistaInfograficoItem,
)
from nucleo.tests.test_arquivos import PNG
from nucleo.tests.test_resolver import MediaTemporaria

JPG = b"\xff\xd8\xff" + b"\x00" * 32
GIF = b"GIF89a" + b"\x00" * 32


class FormDoCampoTest(MediaTemporaria, TestCase):
    @classmethod
    def setUpTestData(cls):
        ano = Ano.objects.create(ano=2026)
        lp = Componente.objects.create(ano=ano, codigo="LP", nome="Língua Portuguesa")
        mt = Componente.objects.create(ano=ano, codigo="MT", nome="Matemática")
        pa = ParceiroAno.objects.create(parceiro=Parceiro.objects.create(nome="GO"), ano=ano)
        projeto = Projeto.objects.create(parceiro_ano=pa, ano=ano, nome="GO - PROJETO")
        cls.revista = Revista.objects.create(projeto=projeto, componente=lp, ano=ano)
        outra = Revista.objects.create(projeto=projeto, componente=mt, ano=ano)
        cls.inf = RevistaInfografico.objects.create(revista=cls.revista, componente=lp, ano=ano, tipo="outras")
        cls.inf_outra = RevistaInfografico.objects.create(revista=outra, componente=mt, ano=ano, tipo="outras")

    def campo(self, resto):
        return f"inf-{self.inf.pk}-{resto}"

    def gravar(self, resto, valor="", arquivo=None):
        """Valida e grava como a view (Tarefa 3) fará."""
        form, gravar, _ = form_do_campo(self.revista, self.campo(resto), valor, arquivo)
        self.assertTrue(form.is_valid(), form.errors)
        gravar(form.cleaned_data)

    def erros(self, resto, valor="", arquivo=None):
        form, _, _ = form_do_campo(self.revista, self.campo(resto), valor, arquivo)
        self.assertFalse(form.is_valid())
        return form.errors

    def test_campos_do_infografico(self):
        campos = ("habilidade", "texto_descritor", "texto_habilidades", "texto_progressao", "texto_tarefas",
                  "texto_fechamento_tarefas")  # os 2 últimos: D-323
        for c in campos:
            self.gravar(c, f"Valor de {c}")
        self.inf.refresh_from_db()
        self.assertEqual([getattr(self.inf, c) for c in campos], [f"Valor de {c}" for c in campos])
        self.assertEqual(self.inf.history.count(), 1 + len(campos))  # .save(): o histórico registra
        for c in ("texto_tarefas", "texto_fechamento_tarefas"):  # a inversa: esvaziar no mesmo campo
            self.gravar(c, "")
        self.inf.refresh_from_db()
        self.assertEqual((self.inf.texto_tarefas, self.inf.texto_fechamento_tarefas), ("", ""))

    def test_etapa_cria_a_linha_e_grava(self):
        self.gravar("etapa-5EF-marca", "I")
        self.gravar("etapa-5EF-codigo", "EF15LP18")
        self.gravar("etapa-5EF-texto", "Relacionar.")
        linha = RevistaInfograficoEtapa.objects.get(infografico=self.inf)
        self.assertEqual(
            (linha.etapa, linha.ano_id, linha.marca, linha.codigo, linha.texto),
            ("5EF", self.inf.ano_id, "I", "EF15LP18", "Relacionar."),
        )
        self.gravar("etapa-5EF-marca", "")  # vazio = sem marca
        linha.refresh_from_db()
        self.assertEqual((linha.marca, linha.codigo), ("", "EF15LP18"))

    def test_junta_com_a_de_cima(self):  # D-301: checkbox do autosave, "on" ou vazio
        self.gravar("etapa-2EM-junta_marca", "on")
        self.gravar("etapa-2EM-junta_habilidade", "on")
        linha = RevistaInfograficoEtapa.objects.get(infografico=self.inf, etapa="2EM")
        self.assertEqual((linha.junta_marca, linha.junta_habilidade), (True, True))
        self.gravar("etapa-2EM-junta_marca", "")
        linha.refresh_from_db()
        self.assertEqual((linha.junta_marca, linha.junta_habilidade), (False, True))

    def test_grade_referencial_spans(self):  # D-303: a mesma regra do referencial.js
        from types import SimpleNamespace as L
        etapas = {e: L(junta_marca=m, junta_habilidade=h) for e, m, h in
                  (("1EF", True, True), ("2EF", True, False), ("3EF", True, True), ("1EM", False, True))}
        grade = {l["etapa"]: l for l in grade_referencial(etapas)}
        self.assertEqual([grade[e]["span_marca"] for e in ("1EF", "2EF", "3EF", "4EF")], [3, 0, 0, 1])  # 1EF não junta
        self.assertEqual([grade[e]["span_habilidade"] for e in ("1EF", "2EF", "3EF", "9EF", "1EM")], [1, 2, 0, 2, 0])
        self.assertEqual((grade["1EF"]["acima"], grade["2EF"]["acima"]), ("", "1EF"))

    def test_migracao_liga_junta_onde_o_vazio_estendia(self):
        juntas = import_module("nucleo.migrations.0029_infografico_junta").juntas
        linhas = {"1EF": ("", ""), "2EF": ("C2", "T"), "3EF": ("", ""), "5EF": ("", "Só texto.")}
        self.assertEqual(juntas(linhas), ["3EF", "4EF", "6EF", "7EF", "8EF", "9EF", "1EM", "2EM", "3EM"])
        self.assertEqual(juntas({}), [])

    def test_item_cria_a_linha_e_grava(self):
        self.gravar("item-3-etapa", "9EF")
        self.gravar("item-3-descritor", "D05")
        self.gravar("item-3-texto_alternativo", "Um gráfico.")
        self.gravar("item-3-analise", "A análise.")
        item = RevistaInfograficoItem.objects.get(infografico=self.inf)
        self.assertEqual(
            (item.posicao, item.ano_id, item.etapa, item.descritor, item.texto_alternativo, item.analise),
            (3, self.inf.ano_id, "9EF", "D05", "Um gráfico.", "A análise."),
        )

    def test_item_grava_a_habilidade(self):  # D-305: texto das tarefas por nível (MT)
        self.gravar("item-2-habilidade", "Determinar a área de um terreno retangular.")
        item = RevistaInfograficoItem.objects.get(infografico=self.inf, posicao=2)
        self.assertEqual(item.habilidade, "Determinar a área de um terreno retangular.")

    def test_passo_desliga_e_religa_so_ele(self):
        RevistaInfografico.objects.filter(pk=self.inf.pk).update(passos_desligados=["tarefas"])
        self.gravar("passo-habilidades", "")
        self.inf.refresh_from_db()
        self.assertEqual(sorted(self.inf.passos_desligados), ["habilidades", "tarefas"])
        self.gravar("passo-habilidades", "on")
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.passos_desligados, ["tarefas"])

    def test_campo_desconhecido_ou_de_outra_revista(self):
        for campo in (
            f"inf-{self.inf_outra.pk}-habilidade",
            f"inf-{self.inf_outra.pk}-texto_tarefas",  # outra revista
            f"inf-{self.inf.pk + self.inf_outra.pk}-texto_fechamento_tarefas",  # infográfico inexistente
            self.campo("etapa-0EF-codigo"),
            self.campo("etapa-5EF-outro"),
            self.campo("item-5-analise"),
            self.campo("item-1-imagem_sha256"),
            self.campo("passo-descritor"),
            self.campo("passos_desligados"),
            "habilidade",
        ):
            self.assertIsNone(form_do_campo(self.revista, campo, "x"), campo)

    def test_infografico_arquivado(self):
        RevistaInfografico.objects.filter(pk=self.inf.pk).update(arquivado_em=timezone.now())
        self.assertIsNone(form_do_campo(self.revista, self.campo("habilidade"), "x"))

    def test_limites_e_escolhas_viram_erro_de_form(self):
        self.gravar("habilidade", "x" * 500)
        self.assertIn("habilidade", self.erros("habilidade", "x" * 501))
        self.assertIn("marca", self.erros("etapa-5EF-marca", "X"))
        self.assertIn("codigo", self.erros("etapa-5EF-codigo", "x" * 51))
        self.assertIn("etapa", self.erros("item-1-etapa", "X"))
        self.assertIn("descritor", self.erros("item-1-descritor", "x" * 21))
        self.assertIn("habilidade", self.erros("item-1-habilidade", "x" * 501))
        self.assertIn("texto_alternativo", self.erros("item-1-texto_alternativo", "x" * 1001))
        self.assertFalse(RevistaInfograficoEtapa.objects.exists() or RevistaInfograficoItem.objects.exists())

    def test_imagem_png_grava_imagem_e_sha256(self):
        self.gravar("item-2-imagem", arquivo=SimpleUploadedFile("x.gif", PNG))  # tipo pelos bytes
        item = RevistaInfograficoItem.objects.get(infografico=self.inf, posicao=2)
        self.assertRegex(item.imagem, r"^infograficos/[0-9a-f]{32}\.png$")
        self.assertEqual(item.imagem_sha256, hashlib.sha256(PNG).hexdigest())
        self.assertTrue(default_storage.exists(item.imagem))

    def test_imagem_gif_recusada(self):
        self.assertIn("arquivo", self.erros("item-2-imagem", arquivo=SimpleUploadedFile("x.png", GIF)))
        self.assertFalse(RevistaInfograficoItem.objects.exists())

    def test_simular_imagem_so_grava_o_sha256(self):
        form, _, simular = form_do_campo(self.revista, self.campo("item-2-imagem"), "", SimpleUploadedFile("x.png", PNG))
        self.assertTrue(form.is_valid())
        simular(form.cleaned_data)
        item = RevistaInfograficoItem.objects.get(infografico=self.inf, posicao=2)
        self.assertEqual(item.imagem_sha256, hashlib.sha256(PNG).hexdigest())
        self.assertFalse(default_storage.exists("infograficos"))

    def test_trocar_imagem_apaga_a_antiga_no_commit(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.gravar("item-1-imagem", arquivo=SimpleUploadedFile("a.png", PNG))
        antigo = RevistaInfograficoItem.objects.get(infografico=self.inf).imagem
        with self.captureOnCommitCallbacks(execute=True):
            self.gravar("item-1-imagem", arquivo=SimpleUploadedFile("b.jpg", JPG))
        novo = RevistaInfograficoItem.objects.get(infografico=self.inf).imagem
        self.assertRegex(novo, r"\.jpg$")
        self.assertFalse(default_storage.exists(antigo))
        self.assertTrue(default_storage.exists(novo))
