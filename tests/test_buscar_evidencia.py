# -*- coding: utf-8 -*-
"""Tests de buscar_evidencia.py — stdlib, CERO red.

Varios casos son errores REALES cometidos en una investigación de agosto de 2026:
un IC invertido que se coló desde un texto completo, y un cruce de subgrupos.
Están acá literalmente para que no vuelvan a pasar.

    python3 -m unittest discover tests
"""
import importlib.util
import os
import re
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("be", os.path.join(RAIZ, "buscar_evidencia.py"))
be = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(be)


class TestValidarMedida(unittest.TestCase):
    """El fallo más grave: cifras imposibles que se publican."""

    def test_ic_invertido_error_real_qazi(self):
        # Extraído de un texto completo en la sesión real: d = 0.33 (95% CI [0.89, 0.56])
        al = be.validar_medida("d", "0.33", "0.89", "0.56")
        self.assertTrue(any(a.startswith("✗") and "invertido" in a for a in al), al)

    def test_estimador_fuera_de_su_ic_cruce_de_subgrupos(self):
        # Cruce clásico: el punto viene de un subgrupo y el IC de otro.
        al = be.validar_medida("SMD", "0.63", "0.71", "0.95")
        self.assertTrue(any(a.startswith("✗") and "FUERA" in a for a in al), al)

    def test_cociente_no_puede_ser_negativo(self):
        al = be.validar_medida("RR", "-1.20", "0.98", "1.47")
        self.assertTrue(any("cociente" in a for a in al), al)

    def test_i2_fuera_de_rango_se_detecta_en_texto_libre(self):
        _, malas = be.validar_texto_libre("SMD 0.30 (95% CI 0.10 to 0.50); I2 = 140%")
        self.assertEqual(malas, 1)

    def test_caso_sano_no_genera_alertas(self):
        self.assertEqual(be.validar_medida("SMD", "0.78", "0.56", "0.99"), [])

    def test_sin_ic_avisa_pero_no_invalida(self):
        al = be.validar_medida("SMD", "0.40", None, None)
        self.assertTrue(al and all(a.startswith("⚠") for a in al), al)

    def test_codigo_de_salida_del_validador(self):
        _, malas = be.validar_texto_libre("d = 0.33 (95% CI [0.89, 0.56])")
        self.assertGreaterEqual(malas, 1)
        _, ok = be.validar_texto_libre("SMD 0.78 (95% CI 0.56 to 0.99)")
        self.assertEqual(ok, 0)


class TestExtraccion(unittest.TestCase):
    ABSTRACT = (
        "Spaced online education was superior to massed online education for postintervention "
        "knowledge (n=9, 39%; standardized mean difference [SMD] 0.32, 95% CI 0.13-0.51, I2=66%, "
        "moderate certainty). Spaced online education was superior for clinical behavior change "
        "(SMD 0.67, 95% CI 0.43-0.91, I2=5%). Spaced digital simulation was superior for surgical "
        "skills (SMD 1.15, 95% CI 0.34-1.96, I2=74%, low certainty)."
    )

    def test_extrae_las_tres_medidas_con_contexto(self):
        ms = be.extraer_resultados_principales(self.ABSTRACT)
        self.assertEqual(len(ms), 3)
        self.assertTrue(all(m["contexto"] for m in ms), "cada medida debe traer su contexto")
        # el contexto es lo que permite asignar cada cifra a su desenlace
        self.assertIn("knowledge", ms[0]["contexto"])
        self.assertIn("behavior", ms[1]["contexto"])
        self.assertIn("surgical", ms[2]["contexto"])

    def test_i2_multiples_se_listan_todos(self):
        ins = be.extraer_insumos_grade(self.ABSTRACT)
        self.assertEqual(len(ins["i2_todos"]), 3)
        self.assertEqual([v for v, _ in ins["i2_todos"]], ["66%", "5%", "74%"])

    def test_no_confunde_la_conjuncion_inglesa_or(self):
        txt = "interventions (n=17, 74%) or spaced digital simulation (n=6, 26%) were assessed."
        self.assertEqual(be.extraer_resultados_principales(txt), [])

    def test_separador_decimal_de_lancet(self):
        ms = be.extraer_resultados_principales("risk ratio [RR] 0·94 (95% CI 0·86-1·02)")
        self.assertEqual(len(ms), 1)
        self.assertEqual(ms[0]["valor"], "0·94")

    def test_una_sola_regex_para_las_dos_hojas(self):
        # extraer_insumos_grade debe consumir el mismo extractor, no tener el suyo.
        ins = be.extraer_insumos_grade(self.ABSTRACT)
        self.assertEqual(ins["efecto"], ins["medidas"][0]["texto"])


class TestContratoArticulo(unittest.TestCase):
    """imprimir_consola accede a varias claves sin .get: si falta una, se cae la salida."""

    def test_art_rellena_todas_las_claves(self):
        a = be._art("ERIC", titulo="T")
        for k in be.CLAVES_ART:
            self.assertIn(k, a)
        self.assertEqual(a["autores"], [])
        self.assertEqual(a["fuente"], "ERIC")

    def test_primer_autor_se_deriva(self):
        a = be._art("OpenAlex", autores=["García M", "Pérez J"])
        self.assertEqual(a["primer_autor"], "García M")

    def test_preprint_sin_pmid_ni_revista_no_rompe(self):
        # Europe PMC devuelve None en pmid y journalTitle para preprints
        a = be._art("Europe PMC (preprint)", pmid=None, revista=None, titulo="X")
        self.assertEqual(a["pmid"], "")
        self.assertEqual(a["revista"], "")

    def test_claves_extra_sobreviven(self):
        a = be._art("ERIC", titulo="T", eric_id="EJ123")
        self.assertEqual(a["eric_id"], "EJ123")


class TestDeduplicar(unittest.TestCase):
    def test_mismo_doi_desde_dos_bases_se_fusiona(self):
        a = be._art("PubMed", doi="10.1/x", titulo="Retrieval practice", pmid="1")
        b = be._art("Europe PMC", doi="10.1/X", titulo="Retrieval practice", pmcid="PMC9")
        unicos, n = be.deduplicar([a, b])
        self.assertEqual(len(unicos), 1)
        self.assertEqual(n, 1)
        self.assertIn("Europe PMC", unicos[0]["tambien_en"])
        self.assertEqual(unicos[0]["pmcid"], "PMC9", "debe heredar el hueco que llena el duplicado")

    def test_sin_doi_dedup_por_titulo(self):
        a = be._art("ERIC", titulo="A meta-analysis of practice testing")
        b = be._art("OpenAlex", titulo="A meta-analysis of practice testing.")
        unicos, n = be.deduplicar([a, b])
        self.assertEqual(len(unicos), 1)

    def test_articulos_distintos_no_se_fusionan(self):
        a = be._art("PubMed", doi="10.1/a", titulo="Uno")
        b = be._art("PubMed", doi="10.1/b", titulo="Dos")
        unicos, n = be.deduplicar([a, b])
        self.assertEqual((len(unicos), n), (2, 0))


class TestTraductores(unittest.TestCase):
    BLOQUES = [{"terminos": ['"retrieval practice"[tiab]', '"testing effect"[tiab]']},
               {"terminos": ['"Learning"[Mesh]', 'retention*[tiab]']}]

    def test_eric_sin_corchetes_de_pubmed(self):
        cadena, notas = be.traducir_eric(self.BLOQUES)
        self.assertNotIn("[tiab]", cadena)
        self.assertNotIn("[Mesh]", cadena)
        self.assertIn('title:"retrieval practice"', cadena)
        self.assertIn("subject:", cadena)          # el MeSH va al Thesaurus de ERIC
        self.assertTrue(any("Thesaurus" in n for n in notas))

    def test_europepmc_conserva_mesh(self):
        cadena, _ = be.traducir_europepmc(self.BLOQUES)
        self.assertIn('MESH:"Learning"', cadena)
        self.assertIn('TITLE_ABS:"retrieval practice"', cadena)

    def test_openalex_avisa_que_no_tiene_tesauro(self):
        cadena, notas = be.traducir_openalex(self.BLOQUES)
        self.assertNotIn("MESH", cadena)
        self.assertTrue(any("ruidoso" in n for n in notas))

    def test_terminos_acepta_las_dos_formas(self):
        crudo = be._terminos([['"a"[tiab]', '"b"[tiab]']])
        ficha = be._terminos([{"terminos": ['"a"[tiab]', '"b"[tiab]']}])
        self.assertEqual([t["core"] for t in crudo[0]], [t["core"] for t in ficha[0]])


class TestNormalizarPMC(unittest.TestCase):
    CANON = "https://pmc.ncbi.nlm.nih.gov/articles/PMC8056687/"

    def test_forma_legacy_sin_prefijo(self):
        self.assertEqual(
            be.normalizar_pmc("https://www.ncbi.nlm.nih.gov/pmc/articles/8056687"), self.CANON)

    def test_ruta_pdf_se_convierte_en_html(self):
        # la ruta /pdf/ devuelve reCAPTCHA: nunca debe sobrevivir
        self.assertEqual(
            be.normalizar_pmc("https://pmc.ncbi.nlm.nih.gov/articles/PMC8056687/pdf/x.pdf"),
            self.CANON)

    def test_europepmc(self):
        self.assertEqual(
            be.normalizar_pmc("https://europepmc.org/pmc/articles/PMC8056687"), self.CANON)

    def test_url_ajena_no_se_toca(self):
        u = "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0120644"
        self.assertEqual(be.normalizar_pmc(u), u)

    def test_dominios_bloqueados_van_al_final(self):
        self.assertEqual(be._clase_oa("https://link.springer.com/content/pdf/x.pdf")[1], "bloqueado")
        self.assertEqual(be._clase_oa("https://pmc.ncbi.nlm.nih.gov/articles/PMC1/")[1], "pmc")
        self.assertLess(be._clase_oa("https://pmc.ncbi.nlm.nih.gov/articles/PMC1/")[0],
                        be._clase_oa("https://link.springer.com/x")[0])


class TestPMCAws(unittest.TestCase):
    """La copia abierta de PMC en AWS evita el reCAPTCHA y trae figuras + suplementos."""

    def test_json_desde_url_pmc(self):
        self.assertEqual(
            be.pmc_aws_json("https://pmc.ncbi.nlm.nih.gov/articles/PMC9432231/"),
            "https://pmc-oa-opendata.s3.amazonaws.com/PMC9432231.1/PMC9432231.1.json")

    def test_sin_pmcid_devuelve_vacio(self):
        self.assertEqual(be.pmc_aws_json("https://doi.org/10.1111/obr.12239"), "")
        self.assertEqual(be.pmc_aws_json(None), "")

    def test_plan_pone_aws_antes_que_html(self):
        art = be._art("pubmed", titulo="x", pmc_url="https://pmc.ncbi.nlm.nih.gov/articles/PMC8461258/")
        plan = be.plan_fulltext(art)
        self.assertIn("pmc-oa-opendata", plan)
        self.assertLess(plan.index("pmc-oa-opendata"), plan.index("PMC · HTML"))
        self.assertIn("suplementos", plan)


class TestCLI(unittest.TestCase):
    def test_fulltext_no_revienta(self):
        # Regresión: --fulltext estaba documentado pero no existía en argparse.
        p = be.construir_parser()
        self.assertTrue(p.parse_args(["--fulltext"]).fulltext)
        self.assertFalse(p.parse_args(["--sin-fulltext"]).fulltext)
        self.assertFalse(p.parse_args(["--no-fulltext"]).fulltext)
        self.assertTrue(p.parse_args([]).fulltext)

    def test_alias_de_fuentes(self):
        self.assertEqual(be.normalizar_fuentes("ambas"), ["pubmed", "epistemonikos"])
        self.assertEqual(be.normalizar_fuentes("todas"),
                         ["pubmed", "europepmc", "eric", "openalex"])
        self.assertEqual(be.normalizar_fuentes("eric,europepmc"), ["eric", "europepmc"])
        self.assertEqual(be.normalizar_fuentes("pubmed,pubmed"), ["pubmed"])


class TestSincroniaDocs(unittest.TestCase):
    """Habría atrapado el `--fulltext` fantasma: documentado pero inexistente."""

    def _banderas_del_parser(self):
        p = be.construir_parser()
        out = set()
        for a in p._actions:
            out.update(a.option_strings)
        return out

    def test_toda_bandera_documentada_existe(self):
        reales = self._banderas_del_parser()
        for archivo in ("SKILL.md", "agents/busqueda-evidencia.md"):
            with open(os.path.join(RAIZ, archivo), encoding="utf-8") as fh:
                texto = fh.read()
            citadas = set(re.findall(r"`(--[a-z][a-z-]+)", texto))
            faltan = {c for c in citadas if c not in reales}
            self.assertFalse(faltan, "%s documenta banderas inexistentes: %s" % (archivo, faltan))

    def test_ambos_docs_traen_la_regla_de_cobertura(self):
        for archivo in ("SKILL.md", "agents/busqueda-evidencia.md"):
            with open(os.path.join(RAIZ, archivo), encoding="utf-8") as fh:
                t = fh.read()
            self.assertIn("solo en PubMed", t, "%s debe traer la regla de cobertura" % archivo)
            self.assertIn("eric", t.lower())

    def test_ambos_docs_exigen_lectura_integra(self):
        for archivo in ("SKILL.md", "agents/busqueda-evidencia.md"):
            with open(os.path.join(RAIZ, archivo), encoding="utf-8") as fh:
                t = fh.read()
            self.assertIn("LECTURA ÍNTEGRA", t, archivo)
            self.assertIn("pmc-oa-opendata", t, archivo)
            self.assertIn("suplementario", t, archivo)

    def test_docs_de_conocimiento_existen(self):
        for n in ("05_comparabilidad_estimadores.md", "06_sintesis_sin_metaanalisis.md"):
            self.assertTrue(os.path.exists(os.path.join(RAIZ, "conocimiento", n)), n)


if __name__ == "__main__":
    unittest.main(verbosity=2)
