"""exportar_banco / limpar_banco / preencher_banco (D-320): o ciclo inteiro e as recusas. Usuários nunca são tocados."""

import shutil
import tempfile
import zipfile
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import CommandError, call_command
from django.test import TestCase

from nucleo.models import Ano, Parceiro, Template
from nucleo.servicos import portabilidade
from nucleo.tests.test_resolver import MediaTemporaria, Mundo

User = get_user_model()


def contagens():
    return {m._meta.db_table: m._default_manager.count() for m in portabilidade._modelos()}


class PortabilidadeTest(MediaTemporaria, TestCase):
    @classmethod
    def setUpTestData(cls):
        Mundo.montar(cls)  # usuário "admin", ano 2026, matriz, templates, GO e PE com revistas
        Parceiro.history.update(history_user=cls.usuario)  # o dump precisa levar a FK de usuário

    def setUp(self):
        super().setUp()
        pasta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, pasta)
        self.zip = Path(pasta) / "backup.zip"
        self.media = Path(settings.MEDIA_ROOT)

    def rodar(self, comando, *args, **kw):
        saida = StringIO()
        call_command(comando, *args, stdout=saida, **kw)
        return saida.getvalue()

    def exportar(self):
        self.rodar("exportar_banco", str(self.zip))

    def esvaziar(self):
        self.rodar("limpar_banco", confirmar=True)

    def test_ciclo_inteiro_com_usuario_de_outro_id(self):
        (self.media / "capas").mkdir()
        (self.media / "capas" / "a.png").write_bytes(b"png")
        antes = contagens()
        self.assertGreater(antes["parceiro"], 0)
        self.exportar()

        self.esvaziar()  # vazio: nucleo sem linha, media sem arquivo, usuário e grupos de pé
        self.assertEqual(set(contagens().values()), {0})
        self.assertEqual(list(self.media.iterdir()), [])
        self.assertTrue(User.objects.filter(username="admin").exists())
        self.assertTrue(Group.objects.exists())

        User.objects.filter(username="admin").delete()  # outra máquina: mesmo username, outro id
        novo = User.objects.create(username="admin")
        saida = self.rodar("preencher_banco", str(self.zip))
        self.assertIn("1 arquivos de media", saida)

        self.assertEqual(contagens(), antes)
        self.assertEqual((self.media / "capas" / "a.png").read_bytes(), b"png")
        self.assertEqual(Parceiro.history.filter(history_user=novo).count(), Parceiro.history.count())
        Parceiro.objects.create(nome="Depois")  # a sequência foi reajustada: sem colisão de pk

    def test_limpar_sem_confirmar_nao_apaga(self):
        with self.assertRaisesMessage(CommandError, "--confirmar"):
            self.rodar("limpar_banco")
        self.assertTrue(Parceiro.objects.exists())

    def test_exportar_nao_sobrescreve_sem_substituir(self):
        self.exportar()
        with self.assertRaisesMessage(CommandError, "--substituir"):
            self.exportar()
        self.rodar("exportar_banco", str(self.zip), substituir=True)

    def test_preencher_recusas(self):
        with self.assertRaisesMessage(CommandError, "não existe"):
            self.rodar("preencher_banco", str(self.zip))
        self.zip.write_text("não é zip")
        with self.assertRaisesMessage(CommandError, "banco já tem dados"):
            self.rodar("preencher_banco", str(self.zip))
        self.esvaziar()
        with self.assertRaisesMessage(CommandError, "não é um zip"):
            self.rodar("preencher_banco", str(self.zip))
        with zipfile.ZipFile(self.zip, "w") as z:
            z.writestr("x.txt", "")
        with self.assertRaisesMessage(CommandError, "não é uma exportação"):
            self.rodar("preencher_banco", str(self.zip))
        with self.assertRaisesMessage(CommandError, "passe o .zip OU --seeds"):
            self.rodar("preencher_banco")

    def test_preencher_recusa_migracao_diferente(self):
        self.exportar()
        self.esvaziar()
        with zipfile.ZipFile(self.zip) as z:
            itens = {n: z.read(n) for n in z.namelist()}
        itens[portabilidade.META] = b'{"migracao": "0001_antiga"}'
        with zipfile.ZipFile(self.zip, "w") as z:
            for nome, dados in itens.items():
                z.writestr(nome, dados)
        with self.assertRaisesMessage(CommandError, "0001_antiga"):
            self.rodar("preencher_banco", str(self.zip))
        self.assertEqual(Parceiro.objects.count(), 0)

    def test_preencher_recusa_usuario_ausente_sem_gravar_nada(self):
        self.exportar()
        self.esvaziar()
        User.objects.filter(username="admin").delete()
        with self.assertRaisesMessage(CommandError, "criar_usuarios"):
            self.rodar("preencher_banco", str(self.zip))
        self.assertEqual(set(contagens().values()), {0})

    def test_zip_nao_escreve_fora_da_media(self):
        self.exportar()
        self.esvaziar()
        with zipfile.ZipFile(self.zip, "a") as z:
            z.writestr("media/../fora.txt", "x")
        self.rodar("preencher_banco", str(self.zip))
        self.assertFalse((self.media.parent / "fora.txt").exists())

    def test_seeds(self):
        with self.assertRaisesMessage(CommandError, "banco já tem dados"):
            self.rodar("preencher_banco", seeds=True, ano=2026, usuario="admin")
        self.esvaziar()
        with self.assertRaisesMessage(CommandError, "fulano"):
            self.rodar("preencher_banco", seeds=True, ano=2026, usuario="fulano")
        with self.assertRaisesMessage(CommandError, "faltam em"):
            self.rodar("preencher_banco", seeds=True, ano=2026, usuario="admin", pdfs=str(self.media))
        with self.assertRaisesMessage(CommandError, "--ano e --usuario"):
            self.rodar("preencher_banco", seeds=True)
        saida = self.rodar("preencher_banco", seeds=True, ano=2026, usuario="admin")
        self.assertIn("matriz (passe --pdfs PASTA)", saida)
        self.assertTrue(Ano.objects.filter(ano=2026).exists())
        self.assertEqual(Template.objects.filter(ano__ano=2026).count(), 4)
