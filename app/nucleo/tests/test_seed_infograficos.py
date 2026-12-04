"""O seed dos infográficos (D-298; MT Alfa, D-311), gerado dos Word por `scripts/docx_infografico.py`, passa pela
mesma validação da ficha da revista: falha se alguém editar o JSON à mão e quebrar um campo."""

import shutil
import tempfile
from pathlib import Path

from django.test import TestCase, override_settings

from nucleo.servicos import seed_infografico


class SeedInfograficosTest(TestCase):
    def test_seeds_de_2026_validos(self):
        seeds = seed_infografico.seeds(2026)
        self.assertEqual(set(seeds), {("LP", "alfa"), ("LP", "outras"), ("MT", "alfa"), ("MT", "outras")})
        for chave, seed in seeds.items():
            with self.subTest(seed=chave):
                self.assertEqual(seed_infografico.validar(seed), [])

    def test_seed_quebrado_tem_erros(self):
        seed = seed_infografico.seeds(2026)[("LP", "alfa")]
        quebrado = {**seed, "texto_descritor": "# título", "itens": seed["itens"][:3]}
        erros = seed_infografico.validar(quebrado)
        self.assertTrue(any("texto_descritor: recurso não permitido" in e for e in erros), erros)
        self.assertIn("os itens precisam ser as posições 1 a 4", erros)

    def test_seed_mt_outras(self):
        """D-317: o "-" da progressão do Word (1EF–3EF) vira etapa sem marca; 4EF–9EF têm código BNCC."""
        seed = seed_infografico.seeds(2026)[("MT", "outras")]
        self.assertEqual([seed["etapas"][e]["marca"] for e in ("1EF", "2EF", "3EF", "4EF", "9EF", "3EM")],
                         ["", "", "", "I", "C", "R"])  # fmt: skip
        self.assertTrue(all(seed["etapas"][e]["codigo"] for e in ("4EF", "5EF", "6EF", "7EF", "8EF", "9EF")))
        self.assertEqual(seed["etapas"]["3EF"]["codigo"], "")
        # Toda equação do Word vira LaTeX entre cifrões: a do item 4 é objeto de equação (OMML, fração no tamanho do
        # Word, \dfrac); as dos itens 2 e 3 são texto em negrito.
        analises = [i["analise"] for i in seed["itens"]]
        self.assertIn(r"a equação $6 \cdot x = 180 \cdot 15$. Resolvendo", analises[1])
        self.assertIn(r"a equação $40 \cdot x = 12 \cdot 60$. Calculando", analises[2])
        self.assertIn(r"identificar que $\dfrac{600}{x} = \dfrac{2}{3} \cdot \dfrac{4}{5}$. Calculando", analises[3])
        self.assertTrue(all(i["habilidade"] and (seed["_pasta"] / i["imagem"]).is_file() for i in seed["itens"]))

    def test_seed_mt_alfa(self):
        seed = seed_infografico.seeds(2026)[("MT", "alfa")]
        self.assertEqual(len(seed["etapas"]), 12)
        self.assertEqual(seed["etapas"]["3EM"], {"marca": "R", "codigo": "", "texto": "", "junta_marca": False,
                                                 "junta_habilidade": False})  # fmt: skip
        self.assertTrue(all(i["habilidade"] and (seed["_pasta"] / i["imagem"]).is_file() for i in seed["itens"]))
        sem = {**seed, "itens": [{**seed["itens"][0], "habilidade": ""}, *seed["itens"][1:]]}
        self.assertIn("item 1: habilidade: vazia (obrigatória nas tarefas por nível, D-305)", seed_infografico.validar(sem))

    def test_ano_sem_seed_usa_o_anterior_mais_recente(self):  # D-326 (M-4)
        raiz = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, raiz)
        for ano in (2024, 2026):
            (raiz / "templates_seed" / str(ano) / "infograficos").mkdir(parents=True)
        (raiz / "templates_seed" / "2025").mkdir()  # pasta do ano sem infográficos não conta
        with override_settings(BASE_DIR=raiz):
            ano_da = lambda ano: seed_infografico.pasta(ano).parent.name  # noqa: E731
            self.assertEqual([ano_da(a) for a in (2024, 2025, 2026, 2027)], ["2024", "2024", "2026", "2026"])
            self.assertEqual(ano_da(2023), "2023")  # nenhum anterior: a do próprio ano, que não existe
            self.assertEqual(seed_infografico.seeds(2023), {})
