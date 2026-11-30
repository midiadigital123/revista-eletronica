"""Apaga todos os dados do `nucleo` e a mídia, menos os usuários (D-320).

    python manage.py limpar_banco --confirmar
"""

from django.core.management.base import BaseCommand, CommandError

from nucleo.servicos import portabilidade


class Command(BaseCommand):
    help = "Esvazia o banco (tabelas do nucleo + media/), sem tocar nos usuários. Exige --confirmar."

    def add_arguments(self, parser):
        parser.add_argument("--confirmar", action="store_true", help="sem isto, nada é apagado")

    def handle(self, *args, confirmar, **opcoes):
        if not confirmar:
            raise CommandError("isto apaga TODOS os dados do nucleo e a pasta media/ (usuários ficam). Rode de novo com --confirmar.")
        n = portabilidade.limpar()
        self.stdout.write(f"{n} tabelas esvaziadas e media/ limpa; usuários intactos.")
