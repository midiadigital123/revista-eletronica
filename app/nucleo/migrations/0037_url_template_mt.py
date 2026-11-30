# D-319: a Pedagógica mandou (30/11) a URL do template do infográfico de Matemática. Como a 0036 fez com LP, o link
# "Acesse aqui o template do Infográfico" do "Agora é com você" (D-307) sai de `#pendente` para ela, agora em MT.
# Regra congelada: não importa nucleo.texto.
#   1. cada Template F2 de MT cuja versão atual ainda tem `](#pendente)` ganha uma TemplateVersao nova (só INSERT,
#      D-207), com a URL no lugar; edição feita na tela fica (o que não está pendente não muda);
#   2. cada cópia (RevistaSecao) do F2 de MT que ainda tem `](#pendente)` recebe a URL.
# Sem registro do simple-history (como a 0031, a 0034, a 0035 e a 0036). Sem volta: o texto antigo fica na versão anterior.
from django.db import migrations

URL = "https://recursos-moodle.caeddigital.net/projetos/revista-digital/2026-1/assets/doc/Avaliacao_e_Curriculo_2026_Template_MT.pdf"
ANTIGO, NOVO = "](#pendente)", f"]({URL})"


def frente(apps, schema_editor):
    Template = apps.get_model("nucleo", "Template")
    TemplateVersao = apps.get_model("nucleo", "TemplateVersao")
    RevistaSecao = apps.get_model("nucleo", "RevistaSecao")

    for template in Template.objects.filter(fasciculo="F2", componente__codigo="MT"):
        ultima = TemplateVersao.objects.filter(template=template).order_by("-numero").first()
        if ultima and ANTIGO in ultima.texto:  # idempotente: depois da troca não sobra `#pendente`
            TemplateVersao.objects.create(
                template=template, numero=ultima.numero + 1, texto=ultima.texto.replace(ANTIGO, NOVO)
            )

    for copia in RevistaSecao.objects.filter(
        revista_fasciculo__fasciculo="F2", template__componente__codigo="MT", texto__contains=ANTIGO
    ):
        copia.texto = copia.texto.replace(ANTIGO, NOVO)
        copia.save(update_fields=["texto"])


class Migration(migrations.Migration):
    dependencies = [("nucleo", "0036_url_template_lp")]

    operations = [migrations.RunPython(frente, migrations.RunPython.noop)]
