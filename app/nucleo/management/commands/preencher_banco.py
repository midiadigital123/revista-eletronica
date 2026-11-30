"""Preenche o banco vazio, sem tocar nos usuários (D-320): de um .zip do `exportar_banco` ou dos seeds.

    python manage.py preencher_banco backup.zip
    python manage.py preencher_banco --seeds --ano 2026 --usuario fulano [--pdfs "docs/fontes/2025/PDFs Matriz Comunitária"]
"""

from django.core.management.base import BaseCommand, CommandError

from nucleo.servicos import portabilidade


class Command(BaseCommand):
    help = "Preenche o banco vazio a partir de um .zip (exportar_banco) ou dos seeds do repositório (--seeds)."

    def add_arguments(self, parser):
        parser.add_argument("arquivo", nargs="?", help="o .zip gerado por exportar_banco")
        parser.add_argument("--seeds", action="store_true", help="carga dos seeds (cadastros, matriz, templates, infográficos)")
        parser.add_argument("--ano", type=int, help="com --seeds")
        parser.add_argument("--usuario", help="com --seeds: username do autor no histórico (precisa existir)")
        parser.add_argument("--pdfs", help="com --seeds: pasta com os 3 PDFs SAEGO da matriz; sem ela, a matriz fica de fora")

    def handle(self, *args, arquivo, seeds, ano, usuario, pdfs, **opcoes):
        if seeds == bool(arquivo):
            raise CommandError("passe o .zip OU --seeds (não os dois).")
        if seeds and not (ano and usuario):
            raise CommandError("--seeds exige --ano e --usuario.")
        try:
            if seeds:
                fora = portabilidade.preencher_seeds(ano, usuario, pdfs, stdout=self.stdout)
                self.stdout.write(f"seeds carregados. Ficou de fora: {', '.join(fora) or '-'}.")
            else:
                linhas, midia = portabilidade.preencher(arquivo)
                self.stdout.write(f"{linhas} registros e {midia} arquivos de media carregados.")
        except portabilidade.Recusado as e:
            raise CommandError(str(e)) from e
