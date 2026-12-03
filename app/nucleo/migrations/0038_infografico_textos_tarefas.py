# D-323: um clique do F2, um campo do infográfico; títulos dos passos fixos no código.
# Regra congelada: não importa nucleo.texto nem nucleo.servicos.
#   1. por infográfico, com a seção efetiva do F2 da revista (cópia da revista, ou a versão atual do template):
#      - texto_descritor: se ainda não começa com o dlg-descritor efetivo (comparando só as palavras), recebe "dlg-descritor\n\ncampo" (o leitor vê
#        o mesmo modal de antes; nos seeds o campo já tinha o texto inteiro e fica como está, sem a repetição);
#      - texto_tarefas recebe o dlg-tarefas; texto_fechamento_tarefas, o tarefas-fechamento-<tipo>. Só campo vazio.
#      Também em revista arquivada: a foto de arquivamento guarda o que ela mostrava.
#   2. cada Template F2 ganha uma TemplateVersao nova (só INSERT, D-207) sem as 4 seções e com o título fixo nos
#      passo-*; o corpo editado na tela fica;
#   3. as cópias (RevistaSecao) das 4 seções são apagadas: cópia órfã continuaria na revista (resolver.secoes_efetivas).
# Sem registro do simple-history (como a 0023 e a 0035). Sem volta: o texto antigo fica na versão anterior.
import re

from django.db import migrations, models

SECAO = re.compile(r"^## +(\S+) *$", re.M)  # nucleo.texto.SECAO
SAEM = ("dlg-descritor", "dlg-tarefas", "tarefas-fechamento-alfa", "tarefas-fechamento-outras")
TITULOS = {
    "passo-descritor": "Descritor",
    "passo-habilidades": "Descrição das habilidades na BNCC",
    "passo-progressao": "Progressão da habilidade na BNCC",
    "passo-tarefas": "Tarefas por nível de complexidade",
}


def secoes(texto):
    """(o que vem antes da 1ª seção, {id: (título, corpo)}), como nucleo.texto._blocos."""
    partes = SECAO.split(texto.lstrip("\ufeff").replace("\r\n", "\n"))
    saida = {}
    for i in range(1, len(partes), 2):
        titulo, _, corpo = partes[i + 1].strip("\n").partition("\n")
        saida[partes[i]] = (titulo.strip(), corpo.strip())
    return partes[0], saida


def montar(antes, blocos):
    """Inversa de `secoes` no formato dos seeds (corpo vazio = só o título)."""
    return antes + "\n".join(f"## {i}\n{t}\n" + (f"\n{c}\n" if c else "") for i, (t, c) in blocos.items())


def _norm(texto):
    """Só as palavras: a ficha grava \r\n e o template sai normalizado; espaço diferente não é texto novo."""
    return " ".join(texto.split())


def sem_dialogos(texto):
    """Texto do template F2 sem as 4 seções e com os títulos fixos nos passo-* (o seed sai daqui)."""
    antes, blocos = secoes(texto)
    return montar(antes, {i: (TITULOS.get(i, t), c) for i, (t, c) in blocos.items() if i not in SAEM})


def frente(apps, schema_editor):
    Template = apps.get_model("nucleo", "Template")
    TemplateVersao = apps.get_model("nucleo", "TemplateVersao")
    RevistaFasciculo = apps.get_model("nucleo", "RevistaFasciculo")
    RevistaSecao = apps.get_model("nucleo", "RevistaSecao")
    RevistaInfografico = apps.get_model("nucleo", "RevistaInfografico")

    def atual(template_id):
        return TemplateVersao.objects.filter(template_id=template_id).order_by("-numero").first()

    # 1. Textos para o infográfico (antes de a versão nova tirar as seções).
    for inf in RevistaInfografico.objects.all():
        rf = RevistaFasciculo.objects.filter(revista_id=inf.revista_id, fasciculo="F2").first()
        versao = atual(rf.template_id) if rf and rf.template_id else None
        if versao is None:
            continue
        efetivas = {i: c for i, (_, c) in secoes(versao.texto)[1].items()}
        efetivas.update({c.secao: c.texto.strip() for c in RevistaSecao.objects.filter(revista_fasciculo=rf)})
        dlg, campo = efetivas.get("dlg-descritor", ""), inf.texto_descritor.strip()
        if dlg and not _norm(campo).startswith(_norm(dlg)):
            inf.texto_descritor = f"{dlg}\n\n{campo}" if campo else dlg
            if campo:  # conferir à mão: o modal ❶ continua o de antes, agora todo no campo
                print(f"\n  0038: infográfico {inf.pk} (revista {inf.revista_id}) recebeu o dlg-descritor antes do texto")
        if not inf.texto_tarefas.strip():
            inf.texto_tarefas = efetivas.get("dlg-tarefas", "")
        if not inf.texto_fechamento_tarefas.strip():
            inf.texto_fechamento_tarefas = efetivas.get(f"tarefas-fechamento-{inf.tipo}", "")
        inf.save(update_fields=["texto_descritor", "texto_tarefas", "texto_fechamento_tarefas"])

    # 2. Versão nova dos templates F2.
    for template in Template.objects.filter(fasciculo="F2"):
        ultima = atual(template.pk)
        if ultima is None:
            continue
        novo = sem_dialogos(ultima.texto)
        if secoes(novo) != secoes(ultima.texto):  # idempotente; só a forma (espaços) não conta
            TemplateVersao.objects.create(template=template, numero=ultima.numero + 1, texto=novo)

    # 3. Cópias das seções que saíram.
    RevistaSecao.objects.filter(revista_fasciculo__fasciculo="F2", secao__in=SAEM).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("nucleo", "0037_url_template_mt"),
    ]

    operations = [
        migrations.AddField(
            model_name="historicalrevistainfografico",
            name="texto_fechamento_tarefas",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="historicalrevistainfografico",
            name="texto_tarefas",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="revistainfografico",
            name="texto_fechamento_tarefas",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="revistainfografico",
            name="texto_tarefas",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.RunPython(frente, migrations.RunPython.noop),
    ]
