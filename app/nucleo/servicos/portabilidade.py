"""Levar os dados de uma máquina para outra (D-320): `exportar` ↔ `preencher` ↔ `limpar`.

"Dados" = todas as tabelas do app `nucleo` (inclusive o histórico) mais `MEDIA_ROOT`, onde ficam as imagens e PDFs
que o banco só referencia por caminho. Usuários, grupos e senhas (`auth_*`) nunca entram nem saem: as FKs de usuário
viajam como `username` (`--natural-foreign`), então os ids podem ser outros na máquina de destino.
"""

import json
import shutil
import tempfile
import zipfile
from io import StringIO
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.color import no_style
from django.core.serializers.base import DeserializationError
from django.db import connection, transaction
from django.db.migrations.loader import MigrationLoader

DADOS, META, MEDIA = "dados.json", "meta.json", "media"
# Os 3 PDFs da matriz Comunitária (docs/s17-carga-2026.md §3), na ordem da carga.
PDFS_MATRIZ = ("SAEGO_2025_RE_Alfa_2EF_5EF Web.pdf", "SAEGO_2025_RE_LP Web.pdf", "SAEGO_2025_RE_MT Web.pdf")
MATRIZ_NOME = "Comunitária"


class Recusado(Exception):
    """A operação não foi feita; a mensagem diz o que corrigir."""


def _modelos():
    return apps.get_app_config("nucleo").get_models(include_auto_created=True)


def _migracao_atual():
    return MigrationLoader(connection).graph.leaf_nodes("nucleo")[0][1]


def _vazio():
    return not any(m._default_manager.exists() for m in _modelos())


def _arquivos_media():
    raiz = Path(settings.MEDIA_ROOT)
    return [p for p in sorted(raiz.rglob("*")) if p.is_file()] if raiz.is_dir() else []


def exportar(destino, substituir=False):
    """Grava em `destino` (.zip) os dados do `nucleo` e a mídia. Devolve (linhas, arquivos de mídia)."""
    destino = Path(destino)
    if destino.exists() and not substituir:
        raise Recusado(f"{destino} já existe; use --substituir.")
    dados = StringIO()
    call_command("dumpdata", "nucleo", natural_foreign=True, exclude=["nucleo.Bloqueio"], stdout=dados)
    linhas = len(json.loads(dados.getvalue()))
    arquivos = _arquivos_media()
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(DADOS, dados.getvalue())
        z.writestr(META, json.dumps({"migracao": _migracao_atual()}))
        for p in arquivos:
            z.write(p, f"{MEDIA}/{p.relative_to(settings.MEDIA_ROOT).as_posix()}")
    return linhas, len(arquivos)


def preencher(origem):
    """Carrega o zip de `exportar` num banco vazio. Devolve (linhas, arquivos de mídia)."""
    origem = Path(origem)
    if not origem.is_file():
        raise Recusado(f"{origem} não existe.")
    if not _vazio():
        raise Recusado("o banco já tem dados; rode `limpar_banco --confirmar` antes.")
    try:
        z = zipfile.ZipFile(origem)
    except zipfile.BadZipFile as e:
        raise Recusado(f"{origem} não é um zip.") from e
    with z, tempfile.TemporaryDirectory() as tmp:
        if not {DADOS, META} <= set(z.namelist()):
            raise Recusado(f"{origem} não é uma exportação (faltam {DADOS} e {META}).")
        esperada = json.loads(z.read(META))["migracao"]
        if esperada != _migracao_atual():
            raise Recusado(f"o arquivo é da migração {esperada} e este banco está em {_migracao_atual()}; rode `migrate`.")
        z.extract(DADOS, tmp)
        try:
            call_command("loaddata", str(Path(tmp) / DADOS), verbosity=0)  # atômico
        except DeserializationError as e:
            if isinstance(e.__context__, get_user_model().DoesNotExist):
                raise Recusado(f"usuário do arquivo não existe aqui ({e}); crie com `criar_usuarios`.") from e
            raise
        linhas = len(json.loads(z.read(DADOS)))
        raiz = Path(settings.MEDIA_ROOT).resolve()
        n = 0
        for nome in z.namelist():
            alvo = (raiz / nome.removeprefix(f"{MEDIA}/")).resolve()
            if not nome.startswith(f"{MEDIA}/") or nome.endswith("/") or raiz not in alvo.parents:
                continue  # só arquivos de dentro de media/ (e nunca fora de MEDIA_ROOT)
            alvo.parent.mkdir(parents=True, exist_ok=True)
            with z.open(nome) as de, open(alvo, "wb") as para:
                shutil.copyfileobj(de, para)
            n += 1
    return linhas, n


def preencher_seeds(ano, usuario, pdfs=None, stdout=None):
    """Carga a partir do repositório (docs/s17-carga-2026.md §2–4 e infográficos). Devolve o que ficou de fora."""
    if not _vazio():
        raise Recusado("o banco já tem dados; rode `limpar_banco --confirmar` antes.")
    if not get_user_model().objects.filter(username=usuario).exists():
        raise Recusado(f"usuário {usuario!r} não existe; crie com `criar_usuarios`.")
    pdfs = Path(pdfs) if pdfs else None
    faltam = [n for n in PDFS_MATRIZ if pdfs and not (pdfs / n).is_file()]
    if faltam:
        raise Recusado(f"faltam em {pdfs}: {', '.join(faltam)}")
    call_command("carregar_cadastros", ano=ano, stdout=stdout)
    for nome in PDFS_MATRIZ if pdfs else ():
        call_command("importar_matriz", str(pdfs / nome), ano=ano, nome=MATRIZ_NOME, stdout=stdout)
    call_command("carregar_templates", ano=ano, stdout=stdout)
    call_command("carregar_infograficos", ano=ano, usuario=usuario, stdout=stdout)
    return [] if pdfs else ["matriz (passe --pdfs PASTA)"]


def limpar():
    """Esvazia o `nucleo` (reinicia os ids) e a mídia. Os usuários não são tocados."""
    tabelas = [m._meta.db_table for m in _modelos()]
    with transaction.atomic(), connection.cursor() as c:
        # Eventos de FK adiada pendentes (transação do chamador) travam o TRUNCATE: confere-os antes.
        c.execute("SET CONSTRAINTS ALL IMMEDIATE")
        # TRUNCATE não dispara os triggers de linha (template_versao só INSERT, D-207).
        for sql in connection.ops.sql_flush(no_style(), tabelas, reset_sequences=True):
            c.execute(sql)
        c.execute("SET CONSTRAINTS ALL DEFERRED")  # volta ao padrão das FKs do Django
    raiz = Path(settings.MEDIA_ROOT)
    for p in raiz.iterdir() if raiz.is_dir() else ():
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    return len(tabelas)
