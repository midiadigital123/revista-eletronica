"""Exporta os dados do `nucleo` e a mídia para um .zip, sem os usuários (D-320).

    python manage.py exportar_banco backup.zip [--substituir]
"""

from django.core.management.base import BaseCommand, CommandError

from nucleo.servicos import portabilidade


class Command(BaseCommand):
    help = "Grava um .zip com os dados (sem usuários) e a pasta media/, para `preencher_banco` em outra máquina."

    def add_arguments(self, parser):
        parser.add_argument("arquivo", help="destino, ex.: backup.zip")
        parser.add_argument("--substituir", action="store_true", help="sobrescreve o arquivo se já existir")

    def handle(self, *args, arquivo, substituir, **opcoes):
        try:
            linhas, midia = portabilidade.exportar(arquivo, substituir)
        except portabilidade.Recusado as e:
            raise CommandError(str(e)) from e
        self.stdout.write(f"{arquivo}: {linhas} registros e {midia} arquivos de media.")
