# D-317: textos de MT no F2, depois dos Word da Pedagógica de 30/11. Regra congelada: não importa nucleo.texto.
#   - "fechamento-outras" ("Agora é com você" de MT Outras Etapas) recebe o texto do Word, igual ao do Alfa, com o
#     parágrafo do 3º ano (pendência de confirmação no state.md);
#   - "tarefas-fechamento-alfa" e "-outras" de MT ficam vazias: MT não tem esse texto, e o campo fica no template
#     para preencher se mudarem de ideia (nucleo.texto.SECOES_OPCIONAIS).
#   1. cada Template F2 de MT cuja versão atual tem uma dessas seções igual ao texto antigo do seed ganha uma
#      TemplateVersao nova (só INSERT, D-207) com as seções trocadas; edição feita na tela fica;
#   2. cada cópia (RevistaSecao, só o corpo) dessas seções no F2 de MT que ainda é o texto antigo recebe o novo; as de
#      tarefas, que ficam vazias, são apagadas (a revista passa a seguir o template). Cópia editada fica.
# Sem registro do simple-history (como a 0031 e a 0034). Sem volta: o texto antigo fica na versão anterior.
import re

from django.db import migrations

BLOCO = re.compile(r"^## ([\w-]+)\n(.*?)(?=^## |\Z)", re.S | re.M)

FECHAMENTO_ANTIGO = """A seguir, apresentamos o template do Infográfico, que poderá ser utilizado para analisar outras habilidades da Matriz de Referência e estabelecer relações com o referencial curricular do estado. O objetivo é aprofundar a compreensão sobre as relações entre **currículo e avaliação externa**, evidenciando como as habilidades previstas no currículo são mobilizadas e avaliadas nos instrumentos apresentados nesta seção."""

FECHAMENTO_NOVO = """A seguir, apresentamos o template do Infográfico, que poderá ser utilizado para analisar outras habilidades da Matriz de Referência e estabelecer relações com o Referencial Curricular da Rede. O objetivo é aprofundar a compreensão sobre as relações entre **currículo e avaliação externa**, evidenciando como as habilidades previstas no currículo são mobilizadas e avaliadas nos instrumentos apresentados nesta seção.

[**Acesse aqui** o template do Infográfico.](#pendente)

A partir da noção sobre a complexidade pedagógica das tarefas é possível pensar estratégias para a consolidação dessa habilidade. Podemos dizer que os estudantes com menor desempenho são aqueles que conseguem realizar apenas as tarefas muito fáceis, enquanto aqueles com maior desempenho conseguem realizar desde as tarefas muito fáceis até as muito difíceis.

Para auxiliar nesse processo de mitigação das defasagens, apresentamos, a seguir, uma sugestão de prática voltada para os estudantes do 3º ano, com diferentes perfis de aprendizagem. Nessa proposta estão indicados os níveis de complexidade das atividades, de forma que vocês, professores, possam não só utilizá-las em suas salas de aula, mas possam, também, se inspirar para elaborar seus planejamentos."""

TAREFAS_ANTIGO = """Essa trajetória evidencia que o desenvolvimento da habilidade não se limita à ampliação da diversidade de textos e suportes, mas envolve o aprofundamento das operações de leitura necessárias à construção dos sentidos. Ao longo da escolarização, os estudantes avançam da identificação de relações mais diretas entre imagens e informações verbais para a interpretação de sentidos implícitos, críticas, intenções e efeitos produzidos pela articulação entre diferentes linguagens. Essa progressão é fundamental para orientar o planejamento pedagógico, pois permite compreender que a formação de leitores proficientes exige experiências de leitura cada vez mais desafiadoras, que favoreçam a mobilização integrada de conhecimentos linguísticos, visuais e contextuais. Desse modo, o trabalho sistemático com textos multissemióticos contribui para a formação de leitores capazes de interpretar, analisar e construir sentidos de maneira crítica e autônoma em diferentes situações comunicativas."""

# seção: (título, corpo antigo, corpo novo); corpo novo vazio = seção só com o título
SUBSTITUICOES = {
    "fechamento-outras": ("Agora é com você", FECHAMENTO_ANTIGO, FECHAMENTO_NOVO),
    "tarefas-fechamento-alfa": ("Fechamento das tarefas", TAREFAS_ANTIGO, ""),
    "tarefas-fechamento-outras": ("Fechamento das tarefas", TAREFAS_ANTIGO, ""),
}


def trocar(texto):
    """Texto do template com as seções trocadas, ou None se nenhuma está igual ao texto antigo."""
    mudou = []

    def sub(m):
        id_ = m.group(1)
        if id_ not in SUBSTITUICOES:
            return m.group(0)
        titulo, antigo, novo = SUBSTITUICOES[id_]
        if m.group(2).strip() != f"{titulo}\n\n{antigo}":
            return m.group(0)
        mudou.append(id_)
        return f"## {id_}\n{titulo}\n\n{novo}".rstrip() + ("\n\n" if m.end() < len(texto) else "\n")

    saida = BLOCO.sub(sub, texto)
    return saida if mudou else None


def frente(apps, schema_editor):
    Template = apps.get_model("nucleo", "Template")
    TemplateVersao = apps.get_model("nucleo", "TemplateVersao")
    RevistaSecao = apps.get_model("nucleo", "RevistaSecao")

    for template in Template.objects.filter(fasciculo="F2", componente__codigo="MT"):
        ultima = TemplateVersao.objects.filter(template=template).order_by("-numero").first()
        novo = trocar(ultima.texto) if ultima else None
        if novo is not None:  # idempotente: depois da troca as seções não são mais as antigas
            TemplateVersao.objects.create(template=template, numero=ultima.numero + 1, texto=novo)

    for secao, (_, antigo, novo) in SUBSTITUICOES.items():
        copias = RevistaSecao.objects.filter(
            revista_fasciculo__fasciculo="F2", template__componente__codigo="MT", secao=secao
        )
        for copia in copias:
            if copia.texto.strip() != antigo:
                continue  # editada na revista: fica
            if novo:
                copia.texto = novo
                copia.save(update_fields=["texto"])
            else:
                copia.delete()


class Migration(migrations.Migration):
    dependencies = [("nucleo", "0034_fechamento_por_tipo")]

    operations = [migrations.RunPython(frente, migrations.RunPython.noop)]
