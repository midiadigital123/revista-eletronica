import xml.etree.ElementTree as ET

from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape, json_script
from django.utils.safestring import SafeData

from nucleo.models.revista import TITULOS_PASSO
from nucleo.servicos import f2

ETAPAS = ("1EF", "2EF", "3EF", "4EF", "5EF", "6EF", "7EF", "8EF", "9EF", "1EM", "2EM", "3EM")
MARCAS = "IIAACAAAAAAR"


def contexto_cheio():
    """Contexto do f2.svg com os 4 passos ligados, montado à mão (o gerador é da tarefa 3)."""
    pos = {nome: {"x": x, "y": y} for nome, (x, y, _, _) in f2.CAIXA.items()}
    tabela, y = [], f2.TABELA_Y
    for etapa, marca, altura in zip(ETAPAS, MARCAS, f2.ALTURAS_LINHAS):
        tabela.append({"etapa": etapa, "marca": marca, "cor": f2.CORES_MARCA[marca],
                       "y": round(y, 1), "altura": altura, "meio": altura / 2})
        y += altura
    return {
        "componente": "Língua Portuguesa",
        "habilidade": "Interpretar texto com auxílio de material gráfico diverso.",
        "pos": pos,
        "linhas": [{"pontos": "111.9 445 111.9 216.8 262.8 216.8", "fim": {"x": 262.8, "y": 216.8}}],
        "tabela": tabela,
        "celulas": [{"codigo": "EF15LP18", "texto": "Relacionar texto com ilustrações.",
                     "y": f2.TABELA_Y, "altura": 45.3, "clamp": 3}],
        "pontos": [{"etapa": etapa, "marca": marca, "cor": f2.CORES_MARCA[marca],
                    "x": round(f2.PROGRESSAO_X + i * f2.PROGRESSAO_PASSO, 1)}
                   for i, (etapa, marca) in enumerate(zip(ETAPAS, MARCAS))],
        "itens": [{"posicao": i, "descritor": "D05", "rotulo": "2º ano do Ensino Fundamental"}
                  for i in range(1, 5)],
        "fim_tabela": 427.6, "legenda_y": 450.6, "cartao_y": 503.9, "altura_svg": 853.7,
    }


class SvgTest(SimpleTestCase):
    def test_svg_valido_e_sem_curvas(self):
        svg = render_to_string("revista/f2.svg", contexto_cheio())

        raiz = ET.fromstring(svg)
        ids = {el.get("id") for el in raiz.iter()}
        for bloco in ("cabecalho", "descritor", "habilidades", "progressao", "tarefas"):
            self.assertIn(f"f2-{bloco}", ids)
        for passo in ("descritor", "habilidades", "progressao", "tarefas", "tarefa-1", "tarefa-2", "tarefa-3", "tarefa-4"):
            self.assertIn(f"f2-btn-action-{passo}", ids)
        self.assertLess(len(svg.encode()), 150_000)  # o original tem 837 KB de texto em curva
        self.assertLess(svg.count("<path"), 20)  # sem glifos: só as formas do desenho
        self.assertIn("Língua Portuguesa".upper(), svg)
        self.assertIn('translate(19.3,0)', svg)  # número com ponto, não com a vírgula do pt-br


ESCAPE = '<b>&"</script>'


def secoes():
    """Seções efetivas por id, como o resolvido as entrega (título escapado, corpo renderizado)."""
    def s(id_, titulo, corpo):
        return {"id": id_, "titulo": titulo, "corpo": corpo}

    return {
        "abertura": s("abertura", "Avaliação e currículo", "<p>Primeiro parágrafo.</p>\n<p>Segundo.</p>"),
        "passo-descritor": s("passo-descritor", "Descritor", "<p>O descritor.</p>"),
        "passo-habilidades": s("passo-habilidades", "Habilidades", "<p>As habilidades.</p>"),
        "passo-progressao": s("passo-progressao", "Progressão", "<p>A progressão.</p>"),
        "passo-tarefas": s("passo-tarefas", "Tarefas", "<p>As tarefas.</p>"),
    }


def infografico(passos=f2.PASSOS, tipo="alfa", etapas=None):
    """Uma entrada de resolvido["f2"]["infograficos"] (formato da tarefa 4)."""
    if etapas is None:
        etapas = [{"etapa": e, "rotulo": e, "marca": m, "codigo": f"EF{i:02}", "texto": f"Texto {e}."}
                  for i, (e, m) in enumerate(zip(ETAPAS, MARCAS))]
    return {
        "tipo": tipo, "titulo": tipo, "passos": list(passos),
        "habilidade": "Interpretar texto com auxílio de material gráfico diverso.",
        "textos": {"descritor": "<p>Texto ❶.</p>", "progressao": "<p>Texto ❸.</p>", "habilidades": "<p>Texto ❷.</p>",
                   "tarefas": "<p>Texto ❹.</p>", "fechamento_tarefas": "<p>Fechamento.</p>"},
        "etapas": etapas,
        "itens": [{"posicao": p, "etapa": e, "rotulo": f"{e} rótulo", "descritor": "D05", "imagem": f"item{p}.png",
                   "imagem_sha256": "0" * 64, "texto_alternativo": f"Item {p}", "analise": f"<p>Análise {p}.</p>"}
                  for p, e in ((4, "3EM"), (2, "5EF"), (1, "2EF"), (3, "9EF"))],
    }


def gerar(info=None, secs=None):
    return f2.gerar(info or infografico(), secs or secoes(), "arquivos/", "Língua Portuguesa")


def celulas(r):
    """(altura, texto) de cada célula de habilidade da tabela, de cima para baixo."""
    return [(fo.get("height"), "".join(fo.itertext())) for fo in ET.fromstring(r["svg"]).iter("{http://www.w3.org/2000/svg}foreignObject")
            if fo.get("width") == "351"]


def ids(svg):
    return {el.get("id") for el in ET.fromstring(svg).iter()} - {None}


class GerarTest(SimpleTestCase):
    def test_foto_anterior_a_d323_mostra_o_que_mostrava(self):
        info = infografico()
        for chave in ("tarefas", "fechamento_tarefas"):
            del info["textos"][chave]
        secs = {**secoes(), "dlg-descritor": {"id": "dlg-descritor", "titulo": "D", "corpo": "<p>Genérico.</p>"},
                "dlg-tarefas": {"id": "dlg-tarefas", "titulo": "T", "corpo": "<p>Aqui.</p>"},
                "tarefas-fechamento-alfa": {"id": "tarefas-fechamento-alfa", "titulo": "F", "corpo": "<p>Fim.</p>"}}
        modais = {m["id"]: str(m["corpo"]) for m in gerar(info, secs)["modais"]}
        self.assertEqual(modais["dlg-descritor"], "<p>Genérico.</p><p>Texto ❶.</p>")
        self.assertEqual(modais["dlg-tarefas"], "<p>Aqui.</p>")
        self.assertEqual(f2.textos(info, secs)["fechamento_tarefas"], "<p>Fim.</p>")
        info["passos"].remove("tarefas")
        self.assertEqual(f2.textos(info, secs)["fechamento_tarefas"], "")

    def test_um_clique_um_campo_e_titulos_fixos(self):  # D-323
        r = gerar()
        modais = {m["id"]: m for m in r["modais"]}
        self.assertEqual(str(modais["dlg-descritor"]["corpo"]), "<p>Texto ❶.</p>")  # sem texto do template somado
        self.assertEqual(str(modais["dlg-habilidades"]["corpo"]), "<p>Texto ❷.</p>")
        self.assertEqual(str(modais["dlg-progressao"]["corpo"]), "<p>Texto ❸.</p>")
        self.assertEqual(str(modais["dlg-tarefas"]["corpo"]), "<p>Texto ❹.</p>")
        for p in f2.PASSOS:
            self.assertEqual(str(modais[f"dlg-{p}"]["titulo"]), TITULOS_PASSO[p])
        self.assertEqual([(s["title"], s["text"]) for s in r["tour"]["steps"]], [
            ("Descritor", "O descritor."), ("Descrição das habilidades na BNCC", "As habilidades."),
            ("Progressão da habilidade na BNCC", "A progressão."), ("Tarefas por nível de complexidade", "As tarefas."),
        ])

    def test_passo_desligado_some_do_svg_do_tour_e_dos_modais(self):
        r = gerar(infografico(passos=("descritor", "habilidades", "tarefas")))
        self.assertNotIn("f2-progressao", ids(r["svg"]))
        self.assertNotIn("dlg-progressao", [m["id"] for m in r["modais"]])
        self.assertNotIn("dlg-progressao", r["tour"]["modais"])
        self.assertNotIn("f2-progressao", [s["target"] for s in r["tour"]["steps"]])

        r = gerar(infografico(passos=("descritor", "progressao", "tarefas")))
        self.assertNotIn("f2-habilidades", ids(r["svg"]))
        self.assertIn('id="f2-progressao" transform="translate(661,69)"', r["svg"])
        self.assertIn('points="640.6 74.5 550.6 74.5 550.6 250.8 405.7 250.8"', r["svg"])

    def test_cartao_do_referencial_em_lp_e_mt_so_com_habilidades(self):  # D-315
        mt = infografico() | {"por_nivel": True}
        for i in mt["itens"]:
            i["habilidade"] = "Habilidade."
        for r in (gerar(), gerar(mt)):
            raiz = ET.fromstring(r["svg"])
            bloco = next(g for g in raiz.iter("{http://www.w3.org/2000/svg}g") if g.get("id") == "f2-habilidades")
            textos = ["".join(t.itertext()) for t in bloco.iter("{http://www.w3.org/2000/svg}text")]
            self.assertIn("Consulte também o Referencial", textos)
            self.assertIn("Curricular da Rede.", textos)
        self.assertNotIn("Consulte também", gerar(infografico(passos=("descritor", "progressao", "tarefas")))["svg"])

    def test_todos_desligados_so_descritor(self):
        r = gerar(infografico(passos=("descritor",)))
        self.assertLessEqual({"f2-cabecalho", "f2-descritor"}, ids(r["svg"]))
        self.assertFalse({"f2-habilidades", "f2-progressao", "f2-tarefas"} & ids(r["svg"]))
        self.assertNotIn("<polyline", r["svg"])
        self.assertEqual([s["target"] for s in r["tour"]["steps"]], ["f2-descritor"])
        self.assertEqual([m["id"] for m in r["modais"]], ["dlg-descritor"])
        self.assertEqual(r["tour"]["modais"], ["dlg-descritor"])

    def test_escape(self):
        info = infografico()
        info["habilidade"] = ESCAPE
        info["etapas"][0]["codigo"] = ESCAPE
        info["itens"][0]["descritor"] = ESCAPE
        info["itens"][0]["texto_alternativo"] = ESCAPE
        r = gerar(info)

        textos = ["".join(el.itertext()) for el in ET.fromstring(r["svg"]).iter()]
        self.assertTrue(any(t == ESCAPE for t in textos))  # a habilidade, literal
        self.assertTrue(any(f"({ESCAPE})" in t for t in textos))  # o código BNCC
        self.assertNotIn("</script>", r["svg"])
        self.assertEqual(json_script(r["tour"]).count("</script>"), 1)  # só o fechamento da tag
        self.assertIn(escape(ESCAPE), r["modais"][-1]["titulo"])
        self.assertIn(f'alt="{escape(ESCAPE)}"', r["modais"][-1]["corpo"])

    def test_celula_mesclada_e_marca_vazia(self):
        etapas = [  # 1EF não gravada (vazia no topo); 3EF e 5EF juntam com a de cima (D-301)
            {"etapa": "2EF", "rotulo": "", "marca": "", "codigo": "EF15LP18", "texto": "Relacionar."},
            {"etapa": "3EF", "rotulo": "", "marca": "I", "codigo": "", "texto": "", "junta_habilidade": True},
            {"etapa": "4EF", "rotulo": "", "marca": "A", "codigo": "", "texto": "Só texto."},
            {"etapa": "5EF", "rotulo": "", "marca": "", "codigo": "", "texto": "", "junta_habilidade": True},
        ]
        r = gerar(infografico(etapas=etapas))

        self.assertEqual(celulas(r)[:3], [("22.7", ""), ("45.3", "(EF15LP18) Relacionar."), ("45.4", "Só texto.")])
        self.assertEqual(len(celulas(r)), 3 + 7)  # 6EF a 3EM: vazias sem juntar, uma célula cada
        self.assertEqual(r["svg"].count(f'fill="{f2.COR_SEM_MARCA}"'), 2 * 10)  # tabela e progressão
        self.assertEqual(r["svg"].count(f'fill="{f2.CORES_MARCA["I"]}"'), 2)
        self.assertEqual(r["svg"].count(f'fill="{f2.CORES_MARCA["A"]}"'), 2)

    def test_vazio_sem_juntar_nao_herda_a_habilidade_de_cima(self):
        """O caso que motivou a D-301: 9EF a 3EM sem habilidade não mostram a do 8EF."""
        etapas = [{"etapa": "8EF", "rotulo": "", "marca": "A", "codigo": "C8", "texto": "Habilidade 8º ano."},
                  *({"etapa": e, "rotulo": "", "marca": "R", "codigo": "", "texto": ""} for e in ("9EF", "1EM", "2EM", "3EM"))]
        cel = celulas(gerar(infografico(etapas=etapas)))
        self.assertIn(("25.6", "(C8) Habilidade 8º ano."), cel)  # só a linha do 8EF
        self.assertEqual([t for _, t in cel[-4:]], [""] * 4)

    def test_marca_junta_vira_uma_letra_no_meio_do_grupo(self):
        etapas = [{"etapa": "1EM", "rotulo": "", "marca": "A", "codigo": "", "texto": ""},
                  *({"etapa": e, "rotulo": "", "marca": "A", "codigo": "", "texto": "", "junta_marca": True} for e in ("2EM", "3EM"))]
        svg = gerar(infografico(etapas=etapas))["svg"]
        marcas = [t for t in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}text") if t.get("x") == "85.5"]  # coluna da marca na tabela
        self.assertEqual([t.text for t in marcas].count("A"), 1)
        letra = next(t for t in marcas if t.text == "A")
        self.assertEqual(letra.get("y"), str(round((39.7 + 39.6 + 39.7) / 2, 1)))  # 3 linhas do EM
        self.assertEqual(svg.count('<line class="f2-st4"'), 12 - 2)  # sem o fio branco entre as juntas

    def test_texto_longo_cresce_a_linha_e_empurra_a_progressao(self):
        longo = "Ler e compreender, em colaboração com os colegas e com a ajuda do professor, " * 4  # ~4 linhas
        curto, info = gerar(), infografico()
        info["etapas"][0]["texto"] = longo  # só a 1EF muda; as outras 11 ficam com texto curto
        r = gerar(info)

        raiz = ET.fromstring(r["svg"])
        celula = next(fo for fo in raiz.iter("{http://www.w3.org/2000/svg}foreignObject") if fo.get("width") == "351")
        altura = float(celula.get("height"))
        self.assertGreaterEqual(altura, 4 * 12)  # 4 linhas de texto cabem
        cresceu = round(altura - f2.ALTURAS_LINHAS[0], 1)
        self.assertIn(f'id="f2-progressao" transform="translate(661,{round(649 + cresceu, 1):g})"', r["svg"])
        self.assertIn(f'y1="{round(427.6 + cresceu, 1):g}"', r["svg"])  # fio final da tabela
        altura_svg = float(raiz.get("viewBox").split()[3])
        self.assertAlmostEqual(altura_svg, 853.7 + cresceu, places=1)
        self.assertIn('viewBox="0 0 1190.6 853.7"', curto["svg"])  # texto curto: desenho sem mudança

    def test_mt_por_nivel_troca_descritor_e_etapa_por_barras_e_habilidade(self):  # D-305
        info = infografico() | {"por_nivel": True}
        for i in info["itens"]:
            i["habilidade"] = f"Habilidade do nível {i['posicao']}."
        r, lp = gerar(info), gerar()
        raiz = ET.fromstring(r["svg"])
        textos = [fo for fo in raiz.iter("{http://www.w3.org/2000/svg}foreignObject") if fo.get("width") == "207"]
        self.assertEqual(["".join(fo.itertext()) for fo in textos], [f"Habilidade do nível {n}." for n in range(1, 5)])
        self.assertNotIn("D05", r["svg"])
        self.assertNotIn("rótulo", r["svg"])
        self.assertIn(".f2-niv{", r["svg"])
        self.assertNotIn("f2-niv", lp["svg"])
        # nível 1 acende 1 barra; nível 4, as 4 (as apagadas são cinza, fill inline)
        self.assertEqual(r["svg"].count('fill="#ececec"'), 3 + 2 + 1 + 0)
        titulos = {m["id"]: str(m["titulo"]) for m in r["modais"]}
        self.assertEqual(titulos["dlg-tarefa-1"], "Nível 1")
        self.assertEqual(titulos["dlg-tarefa-4"], "Nível 4")
        self.assertIn('viewBox="0 0 1190.6 853.7"', r["svg"])  # texto curto: altura do desenho
        self.assertEqual(ids(r["svg"]), ids(lp["svg"]))  # o tour acha os mesmos alvos

    def test_mt_texto_longo_cresce_a_linha(self):
        info = infografico() | {"por_nivel": True}
        for i in info["itens"]:
            i["habilidade"] = "Curto."
        info["itens"][2]["habilidade"] = "Determinar a área de figuras formadas pela composição " * 3  # posição 1
        r = gerar(info)
        raiz = ET.fromstring(r["svg"])
        textos = [fo for fo in raiz.iter("{http://www.w3.org/2000/svg}foreignObject") if fo.get("width") == "207"]
        extra = float(textos[0].get("height")) - f2.TEXTO_TAREFA_ALTURA
        self.assertGreater(extra, 0)
        self.assertEqual(textos[1].get("height"), f"{f2.TEXTO_TAREFA_ALTURA:g}")
        self.assertIn(f'transform="translate(0,{round(f2.PASSO_TAREFA + extra, 1):g})"', r["svg"])  # 2ª linha desce

    def test_sem_secoes_e_sem_etapas(self):
        info = infografico()
        info["etapas"] = []
        r = f2.gerar(info, {}, "arquivos/", "Língua Portuguesa")
        self.assertEqual(r["tour"]["intro"], {"title": "", "text": ""})
        self.assertEqual(r["svg"].count(f'fill="{f2.COR_SEM_MARCA}"'), 2 * 12)  # tabela e progressão

    def test_item_sem_imagem_sai_sem_img(self):
        info = infografico()
        info["itens"][2]["imagem"] = ""  # posição 1
        info["itens"][1]["imagem"] = "infograficos/item2.png"  # posição 2: o caminho do storage
        modais = {m["id"]: m for m in gerar(info)["modais"]}
        self.assertNotIn("<img", modais["dlg-tarefa-1"]["corpo"])
        self.assertIsInstance(modais["dlg-tarefa-1"]["corpo"], SafeData)
        self.assertIn("Análise 1.", modais["dlg-tarefa-1"]["corpo"])
        # O src é <base_imagens><nome do arquivo>: sem "infograficos/" duplicado (D-244).
        self.assertIn('<img src="arquivos/item2.png" alt="Item 2">', modais["dlg-tarefa-2"]["corpo"])
        self.assertEqual(modais["dlg-tarefa-2"]["titulo"], "D05 – 5EF rótulo")

    def test_ids_do_tour_existem_no_svg(self):
        r = gerar()
        no_svg = ids(r["svg"])
        self.assertEqual([s["target"] for s in r["tour"]["steps"]], [f"f2-{p}" for p in f2.PASSOS])
        for s in r["tour"]["steps"]:
            self.assertIn(s["target"], no_svg)
        self.assertEqual(r["tour"]["modais"], [m["id"] for m in r["modais"]])
        self.assertEqual(len(r["modais"]), 8)
        for m in r["modais"]:
            self.assertIn(m["id"].replace("dlg-", "f2-btn-action-"), no_svg)
        # Só o título: os parágrafos da abertura já estão na página (D-258).
        self.assertEqual(r["tour"]["intro"], {"title": "Avaliação e currículo", "text": ""})
        self.assertEqual(r["tour"]["label"], f2.ROTULO_TOUR)

    def test_alfa_e_outras_mesmo_desenho(self):
        outras = infografico(tipo="outras")
        for item in outras["itens"]:
            item["rotulo"] = "outro rótulo"

        def caixas(info):
            return [(el.get("id"), el.get("transform")) for el in ET.fromstring(gerar(info)["svg"]).iter() if el.get("id")]

        self.assertEqual(caixas(infografico()), caixas(outras))
