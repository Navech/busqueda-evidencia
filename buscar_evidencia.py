#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente de Búsqueda Eficiente de Evidencia (v2) — motor de búsqueda real.

Aplica los tips de búsqueda eficiente (MBE 2026) y busca en fuentes REALES, de modo
que ninguna referencia es inventada (todas traen PMID y/o DOI verificables):
  - PubMed (NCBI E-utilities, anónimo)
  - Epistemonikos (API si hay token; si no, enlace de búsqueda de un clic)

Sirve para CUALQUIER pregunta clínica (no solo el caso del taller) mediante una
"ficha PICOT" en JSON, y tiene modos para la práctica clínica.

EJEMPLOS
--------
Caso del taller (por defecto):
  python3 buscar_evidencia.py --rs -n 10
  python3 buscar_evidencia.py --punto-de-cuidado          # rápido: guías + RS, top 5
  python3 buscar_evidencia.py --ambito terapia -n 8

Construir vocabulario de cualquier tema:
  python3 buscar_evidencia.py --sugerir-mesh "heart attack"

Cualquier pregunta (modo general, bloques en el momento):
  python3 buscar_evidencia.py \
    --bloque '"Atrial Fibrillation"[Mesh] OR "atrial fibrillation"[tiab]' \
    --bloque 'dabigatran[tiab] OR apixaban[tiab] OR "direct oral anticoagulant*"[tiab]' \
    --ambito terapia --rs -n 5

Verificar una referencia que dio una IA (Sí / Parcial / No):
  python3 buscar_evidencia.py --verificar "10.1002/14651858.CD012594.pub2"

Segunda fuente y biblioteca personal:
  python3 buscar_evidencia.py --fuente ambas --rs
  python3 buscar_evidencia.py --guardar mi_caso          # guarda la ficha en mis_picots/

Solo librería estándar de Python (no requiere 'pip install').
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
# NCBI/Unpaywall piden un nombre de herramienta + email de contacto (no es una API key).
# Configúralos por entorno: export NCBI_EMAIL="tu-correo@ejemplo.com" (y opcional NCBI_TOOL).
TOOL = os.environ.get("NCBI_TOOL", "busqueda_evidencia_mbe")
EMAIL = os.environ.get("NCBI_EMAIL", "your-email@example.com")
PAUSA = 0.34  # ~3 req/s, límite de NCBI sin API key

AQUI = os.path.dirname(os.path.abspath(__file__))
PRESET_CASO = os.path.join(AQUI, "caso_errores_medicacion.json")
BIBLIOTECA = os.path.join(AQUI, "mis_picots")

# Filtros de Clinical Queries (Haynes, versión sensible/amplia) por tipo de pregunta.
AMBITOS = {
    "terapia": '((clinical[tiab] AND trial[tiab]) OR "clinical trials as topic"[MeSH Terms] '
               'OR "clinical trial"[Publication Type] OR random*[tiab] '
               'OR "random allocation"[MeSH Terms] OR "therapeutic use"[MeSH Subheading])',
    "diagnostico": '(sensitiv*[tiab] OR "sensitivity and specificity"[MeSH Terms] OR diagnos*[tiab] '
                   'OR "diagnosis"[MeSH Subheading] OR specificity[tiab])',
    "pronostico": '("incidence"[MeSH Terms] OR "mortality"[MeSH Terms] OR "follow-up studies"[MeSH Terms] '
                  'OR prognos*[tiab] OR predict*[tiab] OR course*[tiab])',
    "etiologia": '(risk*[tiab] OR "risk"[MeSH Terms] OR "cohort studies"[MeSH Terms] '
                 'OR "case-control studies"[MeSH Terms] OR "odds ratio"[tiab] OR "relative risk"[tiab])',
}
# La clase de formulación llama "Riesgo" al dominio de etiología → alias equivalente.
AMBITOS["riesgo"] = AMBITOS["etiologia"]

# Filtro del modo punto-de-cuidado: evidencia sintetizada (guías + revisiones sistemáticas).
FILTRO_PDC = ('(systematic[sb] OR "Practice Guideline"[Publication Type] '
              'OR "Guideline"[Publication Type] OR guideline*[Title])')


# --------------------------------------------------------------------------- #
# Llamadas HTTP
# --------------------------------------------------------------------------- #
def _eutils(endpoint, params):
    params = dict(params, tool=TOOL, email=EMAIL)
    url = "%s/%s?%s" % (EUTILS, endpoint, urllib.parse.urlencode(params))
    req = urllib.request.Request(url, headers={"User-Agent": TOOL})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read().decode("utf-8")
    time.sleep(PAUSA)
    return data


# --------------------------------------------------------------------------- #
# PubMed
# --------------------------------------------------------------------------- #
def esearch_full(term, retmax=10, sort="relevance"):
    """Como esearch, pero devuelve también warnings y la traducción de PubMed."""
    raw = _eutils("esearch.fcgi", {
        "db": "pubmed", "term": term, "retmode": "json", "retmax": retmax, "sort": sort})
    res = json.loads(raw)["esearchresult"]
    return {
        "count": int(res.get("count", 0)),
        "ids": res.get("idlist", []),
        "warnings": res.get("warninglist", {}) or {},
        "translation": res.get("querytranslation", ""),
    }


def esearch(term, retmax=10, sort="relevance"):
    r = esearch_full(term, retmax=retmax, sort=sort)
    return r["count"], r["ids"]


def alertar_terminos_descartados(warnings):
    """Si PubMed descartó términos (MeSH/frases inexistentes), avisa fuerte. Devuelve True si hubo."""
    descartados = []
    for clave in ("quotedphrasesnotfound", "phrasesnotfound"):
        descartados += warnings.get(clave, []) or []
    if descartados:
        print("\n⚠️  ATENCIÓN — PubMed DESCARTÓ términos (no existen / no se reconocen):")
        for t in descartados:
            print("     • %s" % t)
        print("   → Esos términos NO se buscaron. Revisa si un [Mesh] está mal escrito")
        print("     (p. ej. el MeSH correcto de sistemas de reporte es")
        print('     "Adverse Drug Reaction Reporting Systems"[Mesh]).')
    return bool(descartados)


def esummary(pmids):
    if not pmids:
        return []
    raw = _eutils("esummary.fcgi", {"db": "pubmed", "id": ",".join(pmids), "retmode": "json"})
    result = json.loads(raw).get("result", {})
    arts = []
    for pid in result.get("uids", []):
        a = result[pid]
        doi = ""
        for x in a.get("articleids", []):
            if x.get("idtype") == "doi":
                doi = x.get("value", "")
        autores = [au["name"] for au in a.get("authors", []) if au.get("authtype") == "Author"]
        arts.append({
            "fuente": "PubMed", "pmid": pid,
            "titulo": (a.get("title") or "").rstrip("."),
            "autores": autores,
            "primer_autor": a.get("sortfirstauthor", autores[0] if autores else ""),
            "anio": (a.get("pubdate", "") or "")[:4],
            "revista": a.get("source", ""),
            "doi": doi,
            "tipo": ", ".join(a.get("pubtype", [])),
            "url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % pid,
        })
    return arts


def efetch_abstract(pmids):
    """Devuelve el/los abstract(s) en texto plano (formato MEDLINE legible)."""
    ids = pmids if isinstance(pmids, str) else ",".join(pmids)
    return _eutils("efetch.fcgi", {
        "db": "pubmed", "id": ids, "rettype": "abstract", "retmode": "text"})


# --------------------------------------------------------------------------- #
# Texto completo gratis y LEGAL (Unpaywall)  ·  NO se usa Sci-Hub / Anna's Archive
# --------------------------------------------------------------------------- #
def unpaywall(doi):
    """
    Busca una versión de acceso abierto LEGAL de un DOI (manuscrito del autor,
    repositorio, OA híbrido, PubMed Central...). Devuelve dict o None.
    """
    if not doi:
        return None
    url = "https://api.unpaywall.org/v2/%s?email=%s" % (urllib.parse.quote(doi), EMAIL)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": TOOL})
        d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
        time.sleep(PAUSA)
    except Exception:
        return None
    loc = d.get("best_oa_location") or {}
    return {
        "is_oa": bool(d.get("is_oa")),
        "oa_status": d.get("oa_status") or "",
        "pdf_url": loc.get("url_for_pdf") or loc.get("url") or "",
    }


def enriquecer_fulltext(arts):
    """Añade a cada artículo con DOI los campos oa / pdf_url / oa_status (Unpaywall)."""
    for a in arts:
        if a.get("doi"):
            info = unpaywall(a["doi"])
            if info:
                a["oa"] = info["is_oa"]
                a["pdf_url"] = info["pdf_url"] if info["is_oa"] else ""
                a["oa_status"] = info["oa_status"]
    return arts


def mesh_lookup(termino, retmax=3):
    """Sugiere término(s) MeSH oficial(es) para una palabra en lenguaje natural."""
    raw = _eutils("esearch.fcgi", {"db": "mesh", "term": termino, "retmode": "json", "retmax": retmax})
    ids = json.loads(raw)["esearchresult"].get("idlist", [])
    if not ids:
        return []
    raw = _eutils("esummary.fcgi", {"db": "mesh", "id": ",".join(ids), "retmode": "json"})
    res = json.loads(raw).get("result", {})
    out = []
    for i in ids:
        a = res.get(i, {})
        terms = a.get("ds_meshterms", []) or []
        out.append({
            "principal": terms[0] if terms else a.get("ds_meshui", ""),
            "sinonimos": terms[1:],
            "nota": (a.get("ds_scopenote") or "").strip(),
        })
    return out


# --------------------------------------------------------------------------- #
# Epistemonikos (2ª fuente)
# --------------------------------------------------------------------------- #
def epistemonikos_query(bloques):
    """Texto de búsqueda simple para Epistemonikos: 1er término 'limpio' de P e I."""
    def limpio(b):
        for t in b:
            t = re.sub(r"\[[^\]]*\]", "", t).replace('"', "").replace("*", "").strip()
            if t and " OR " not in t:
                return t
        return ""
    partes = [limpio(b) for b in bloques[:2] if b]
    return " ".join(p for p in partes if p).strip() or "evidence"


def enlace_epistemonikos(q, idioma="es"):
    return "https://www.epistemonikos.org/%s/search?q=%s" % (idioma, urllib.parse.quote(q))


def buscar_epistemonikos(bloques, retmax=10):
    """
    Devuelve (resultados, enlace, usó_api).
    Usa la API si EPISTEMONIKOS_TOKEN está definido; si no, deja el enlace de búsqueda.
    """
    q = epistemonikos_query(bloques)
    enlace = enlace_epistemonikos(q)
    token = os.environ.get("EPISTEMONIKOS_TOKEN")
    if not token:
        return [], enlace, False
    try:
        url = "https://api.epistemonikos.org/v1/documents/search?" + urllib.parse.urlencode(
            {"q": q, "language": "en"})
        req = urllib.request.Request(url, headers={
            "Authorization": 'Token token="%s"' % token,
            "Accept": "application/json", "User-Agent": TOOL})
        data = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
        time.sleep(PAUSA)
        # Parseo defensivo: el esquema puede variar; intentamos campos comunes.
        docs = data.get("documents") or data.get("results") or data.get("data") or []
        out = []
        for d in docs[:retmax]:
            out.append({
                "fuente": "Epistemonikos",
                "titulo": (d.get("title") or d.get("title_en") or "").strip(),
                "anio": str(d.get("year") or d.get("publication_year") or ""),
                "revista": d.get("journal") or d.get("publication") or "",
                "doi": d.get("doi") or "",
                "tipo": d.get("classification") or d.get("document_type") or "",
                "url": d.get("url") or (("https://www.epistemonikos.org/en/documents/%s" % d["id"])
                                        if d.get("id") else enlace),
                "autores": [], "primer_autor": "", "pmid": "",
            })
        return out, enlace, True
    except Exception:
        return [], enlace, False


# --------------------------------------------------------------------------- #
# Construcción de la estrategia (los "tips")
# --------------------------------------------------------------------------- #
def build_query(bloques, rs=False, ambito=None, pdc=False, desde=None, hasta=None):
    partes = []
    for b in bloques:
        terminos = [t.strip() for t in b if t and t.strip()]
        if terminos:
            partes.append("(" + " OR ".join(terminos) + ")")
    query = " AND ".join(partes)
    if pdc:                       # punto-de-cuidado: implica evidencia sintetizada
        query += " AND " + FILTRO_PDC
    elif rs:
        query += " AND systematic[sb]"
    if ambito in AMBITOS:
        query += " AND " + AMBITOS[ambito]
    if desde or hasta:
        query += ' AND ("%s"[dp] : "%s"[dp])' % (desde or "1900", hasta or "3000")
    return query


def estrategia_legible(bloques, nombres=None):
    L = []
    for i, b in enumerate(bloques):
        nombre = nombres[i] if nombres and i < len(nombres) else "Concepto %d" % (i + 1)
        L.append("  [%d] %s" % (i + 1, nombre))
        L.append("      " + "\n      OR ".join(t for t in b if t.strip()))
    return "\n".join(L)


# --------------------------------------------------------------------------- #
# Traductor de sintaxis entre bases de datos
#   Cada base habla su propio idioma (lección de la clase: "adecuar a la sintaxis
#   de cada base de datos"). Convierte los mismos bloques de conceptos.
# --------------------------------------------------------------------------- #
_FIELD_RE = re.compile(r'^(.*?)\s*\[(Mesh|tiab|ti|ab|Title/Abstract|Publication Type|pt|dp)\]\s*$', re.I)


def _parse_termino(t):
    t = t.strip()
    m = _FIELD_RE.match(t)
    core, tag = (m.group(1).strip(), m.group(2).lower()) if m else (t, None)
    quoted = core.startswith('"') and core.endswith('"')
    bare = core[1:-1] if quoted else core
    return {"raw": t, "core": core, "bare": bare, "tag": tag,
            "is_mesh": tag == "mesh", "quoted": quoted, "multiword": " " in bare}


def _cochrane_text(p):
    """Convierte un término a texto Cochrane; usa NEXT si hay comodín dentro de una frase."""
    if p["multiword"] and "*" in p["bare"]:
        return "(" + " NEXT ".join(p["bare"].split()) + ")"
    return '"%s"' % p["bare"] if p["multiword"] else p["bare"]


SINTAXIS = ("pubmed", "cochrane", "scopus", "lilacs", "epistemonikos")


def traducir_sintaxis(bloques, destino):
    """Devuelve (cadena_traducida, notas[])."""
    P = [[_parse_termino(t) for t in b if t and t.strip()] for b in bloques]
    notas = []

    if destino == "pubmed":
        return " AND ".join("(" + " OR ".join(p["raw"] for p in b) + ")" for b in P), notas

    if destino == "epistemonikos":
        notas.append("Epistemonikos no usa [Mesh]/[tiab]: se quitaron las etiquetas. "
                     "Limita a la base con el filtro de la izquierda.")
        return " AND ".join("(" + " OR ".join(p["core"] for p in b) + ")" for b in P), notas

    if destino == "scopus":
        notas.append("Scopus no tiene MeSH: los [Mesh] van como texto en TITLE-ABS-KEY. "
                     "Soporta ? (una letra) y proximidad W/n, PRE/n.")
        return " AND ".join("TITLE-ABS-KEY(" + " OR ".join(p["core"] for p in b) + ")" for b in P), notas

    if destino == "lilacs":
        notas.append("LILACS/BVS usa DeCS (MeSH trilingüe): mh: para descriptor, tw: para texto. "
                     "Limita a la base LILACS en el panel izquierdo.")
        partes = []
        for b in P:
            terms = ['mh:%s' % p["core"] if p["is_mesh"] else 'tw:%s' % p["core"] for p in b]
            partes.append("(" + " OR ".join(terms) + ")")
        return " AND ".join(partes), notas

    if destino == "cochrane":
        notas.append("Cochrane: el texto va con :ti,ab,kw. Los comodines NO funcionan dentro de "
                     'comillas → se convirtieron a NEXT. Toda la base es RS/ensayos (filtra a '
                     '"Cochrane Reviews" en los resultados).')
        partes, mesh_notes = [], []
        for i, b in enumerate(P, 1):
            text = [p for p in b if not p["is_mesh"]]
            mesh = [p for p in b if p["is_mesh"]]
            if text:
                partes.append("(" + " OR ".join(_cochrane_text(p) for p in text) + "):ti,ab,kw")
            for p in mesh:
                mesh_notes.append('  Concepto %d → añade vía botón MeSH: [%s] explode all trees'
                                  % (i, p["bare"]))
        if mesh_notes:
            notas.append("Descriptores MeSH a agregar en el Gestor de búsqueda:\n" + "\n".join(mesh_notes))
        return " AND ".join(partes), notas

    return "", ["Destino de sintaxis no soportado."]


# --------------------------------------------------------------------------- #
# Fichas PICOT (interfaz universal + biblioteca personal)
# --------------------------------------------------------------------------- #
def cargar_ficha(ruta):
    with open(ruta, encoding="utf-8") as f:
        ficha = json.load(f)
    bloques = [b["terminos"] for b in ficha["bloques"]]
    nombres = [b["concepto"] for b in ficha["bloques"]]
    return ficha, bloques, nombres


def guardar_ficha(ficha, nombre):
    os.makedirs(BIBLIOTECA, exist_ok=True)
    nombre = re.sub(r"[^\w\-]+", "_", nombre).strip("_") or "ficha"
    ruta = os.path.join(BIBLIOTECA, nombre + ".json")
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(ficha, f, ensure_ascii=False, indent=2)
    return ruta


def ficha_desde_cli(bloques_cli, ambito):
    bloques = [[t.strip() for t in b.split(" OR ")] for b in bloques_cli]
    return {
        "nombre": "Búsqueda ad-hoc",
        "pregunta": "",
        "ambito": ambito or "",
        "picot": {},
        "bloques": [{"concepto": "Concepto %d" % (i + 1), "terminos": b}
                    for i, b in enumerate(bloques)],
        "filtros_sugeridos": {},
    }


# --------------------------------------------------------------------------- #
# Verificación de referencias (Paso 3 del taller)
# --------------------------------------------------------------------------- #
def _norm(s):
    return re.sub(r"[^a-z0-9 ]", "", (s or "").lower()).strip()


def verificar(referencia):
    ref = referencia.strip()
    es_doi = bool(re.match(r"^(https?://)?(dx\.)?doi\.org/", ref)) or \
             bool(re.match(r"^10\.\d{4,9}/\S+$", ref))
    if es_doi:
        doi = re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", ref).strip()
        _, ids = esearch('"%s"[AID] OR "%s"[doi]' % (doi, doi), retmax=3)
        arts = esummary(ids)
        if arts:
            return {"veredicto": "Sí", "motivo": "DOI encontrado en PubMed.",
                    "encontrado": arts[0], "consulta": doi}
        return {"veredicto": "No", "motivo": "El DOI no aparece en PubMed.",
                "encontrado": None, "consulta": doi}
    _, ids = esearch('%s[Title]' % ref, retmax=5)
    if not ids:
        _, ids = esearch(ref, retmax=5)
    arts = esummary(ids)
    objetivo = set(_norm(ref).split())
    mejor, score = None, 0.0
    for a in arts:
        t = set(_norm(a["titulo"]).split())
        if not t:
            continue
        s = len(objetivo & t) / max(1, len(objetivo))
        if s > score:
            mejor, score = a, s
    if mejor and score >= 0.85:
        return {"veredicto": "Sí", "motivo": "Título coincide en PubMed (%.0f%%)." % (score * 100),
                "encontrado": mejor, "consulta": ref}
    if mejor and score >= 0.5:
        return {"veredicto": "Parcial",
                "motivo": "Hay un artículo parecido (%.0f%% del título); revisa autor/año/revista." % (score * 100),
                "encontrado": mejor, "consulta": ref}
    return {"veredicto": "No", "motivo": "No se encontró un artículo con ese título en PubMed.",
            "encontrado": None, "consulta": ref}


# --------------------------------------------------------------------------- #
# GRADE-asist (hoja de trabajo; el JUICIO final lo hace el evaluador/agente)
# --------------------------------------------------------------------------- #
def extraer_insumos_grade(abstract):
    """Extracción best-effort de insumos de GRADE desde el texto del abstract."""
    txt = abstract or ""
    low = txt.lower()
    # Diseño y punto de partida
    if "meta-analysis" in low or "meta analysis" in low or "systematic review" in low:
        if "randomized" in low or "randomised" in low or " rct" in low or "controlled trial" in low:
            diseno, partida = "Revisión sistemática / metaanálisis de ECA", "ALTA"
        else:
            diseno, partida = "Revisión sistemática (incluye estudios observacionales)", "BAJA"
    elif "randomized" in low or "randomised" in low or "randomized controlled" in low:
        diseno, partida = "Ensayo clínico aleatorizado (ECA)", "ALTA"
    elif "cohort" in low:
        diseno, partida = "Estudio de cohorte (observacional)", "BAJA"
    elif "case-control" in low or "case control" in low:
        diseno, partida = "Estudio de casos y controles (observacional)", "BAJA"
    else:
        diseno, partida = "(no detectado — revisar en el texto)", "(según diseño)"
    # Heterogeneidad I2
    m = re.search(r"i\s*2?\s*[=:]?\s*(\d{1,3}(?:[.,]\d+)?)\s*%", low)
    i2 = m.group(1) + "%" if m else None
    # Nº de estudios incluidos (prioriza ECA; \b evita capturar dígitos a mitad de número
    # como "642" dentro de "2642 papers")
    m = re.search(r"\b(\d{1,4})\s+(?:rcts?|randomi[sz]ed controlled trials?)\b", low)
    if not m:
        m = re.search(r"\b(\d{1,4})\s+(?:studies|trials|articles)\s+(?:were\s+)?"
                      r"(?:included|met|identified|eligible)", low)
    if not m:
        m = re.search(r"\b(\d{1,4})\s+(?:studies|trials)\b", low)
    nstudies = m.group(1) if m else None
    # Medida de efecto + IC
    # Nota: algunas revistas (Lancet) usan "·" como separador decimal.
    m = re.search(r"(WMD|SMD|MD|RR|OR|HR|risk ratio|odds ratio|mean difference)\s*[:=]?\s*"
                  r"(-?\s?\d+(?:[.,·]\d+)?)\s*[;,(]?\s*"
                  r"(?:95%?\s*(?:ci|confidence interval)\s*[:=]?\s*"
                  r"(-?\s?\d+(?:[.,·]\d+)?)\s*(?:to|,|-|–|;)\s*(-?\s?\d+(?:[.,·]\d+)?))?",
                  txt, re.I)
    efecto = None
    if m:
        efecto = m.group(1) + " " + m.group(2).replace(" ", "")
        if m.group(3) and m.group(4):
            efecto += " (IC95%% %s a %s)" % (m.group(3).replace(" ", ""), m.group(4).replace(" ", ""))
    return {"diseno": diseno, "partida": partida, "i2": i2,
            "nstudies": nstudies, "efecto": efecto}


def hoja_grade(art, abstract, insumos, resultados=None):
    L = []
    L.append("\n" + "=" * 78)
    L.append("HOJA DE TRABAJO GRADE  (insumos automáticos + juicio del evaluador)")
    L.append("=" * 78)
    L.append("Artículo : %s (%s). %s." % (art.get("primer_autor") or "—", art.get("anio") or "s.f.",
                                          art.get("titulo", "")))
    L.append("Revista  : %s" % art.get("revista", ""))
    if art.get("url"):
        L.append("🔗 PubMed : %s" % art["url"])
    if art.get("doi"):
        L.append("🔗 DOI    : https://doi.org/%s" % art["doi"])
    if art.get("pdf_url"):
        L.append("📄 PDF    : %s" % art["pdf_url"])
    elif art.get("doi") and art.get("oa") is False:
        L.append("🔒 PDF    : sin acceso abierto — biblioteca / préstamo / autor")
    L.append("-" * 78)
    L.append("INSUMOS DETECTADOS (verifícalos en el texto completo):")
    L.append("  • Diseño            : %s" % insumos["diseno"])
    L.append("  • Punto de partida  : certeza %s" % insumos["partida"])
    L.append("  • Nº de estudios    : %s" % (insumos["nstudies"] or "(revisar en el texto)"))
    if resultados:
        L.append("  • Medidas de efecto (verifícalas; etiqueta cada una con su subgrupo/desenlace):")
        for r in resultados:
            L.append("      - %s" % r)
    else:
        L.append("  • Efecto + IC       : %s" % (insumos["efecto"] or "(revisar en el texto)"))
    L.append("  • Heterogeneidad I² : %s" % (insumos["i2"] or "(revisar en el texto)"))
    L.append("-" * 78)
    L.append("DOMINIOS QUE BAJAN LA CERTEZA (marca cada uno: no serio / serio / muy serio):")
    L.append("  1) Riesgo de sesgo      → requiere tabla RoB del texto completo")
    inc = "  2) Inconsistencia       → "
    if insumos["i2"]:
        try:
            val = float(insumos["i2"].replace("%", "").replace(",", "."))
            inc += "I²=%s → %s" % (insumos["i2"],
                                   "probable DESCENSO (heterogeneidad alta)" if val >= 50
                                   else "probablemente no serio")
        except ValueError:
            inc += "I²=%s" % insumos["i2"]
    else:
        inc += "revisar I² / solapamiento de IC"
    L.append(inc)
    L.append("  3) Evidencia indirecta  → ¿la población/intervención/desenlace coinciden con tu PICOT?")
    L.append("  4) Imprecisión          → ¿el IC cruza el umbral de decisión? ¿N suficiente?")
    L.append("  5) Sesgo de publicación → requiere funnel plot / búsqueda de no publicados")
    L.append("DOMINIOS QUE SUBEN LA CERTEZA (solo observacionales sin sesgos):")
    L.append("  • Efecto grande · gradiente dosis-respuesta · confusión que reduciría el efecto")
    L.append("-" * 78)
    L.append("CERTEZA FINAL (Alta ⊕⊕⊕⊕ / Moderada ⊕⊕⊕◯ / Baja ⊕⊕◯◯ / Muy baja ⊕◯◯◯):")
    L.append("  → La completa el evaluador tras leer el texto completo. Este script NO inventa el rating.")
    L.append("=" * 78 + "\n")
    return "\n".join(L)


# --------------------------------------------------------------------------- #
# Apreciación crítica de una RS (AMSTAR 2 + resultados + preguntas 3.1/3.3)
# El JUICIO (veredictos, confianza global) lo hace el evaluador/agente, NO el script.
# --------------------------------------------------------------------------- #
# Los 16 ítems de AMSTAR 2 (redacción breve, opciones y marca de dominio crítico ⭐).
AMSTAR2_ITEMS = [
    (1,  False, "¿Pregunta e inclusión incluyen los componentes PICO?", "Sí / No"),
    (2,  True,  "¿Métodos establecidos ANTES de la revisión (protocolo/registro PROSPERO)?",
                "Sí / Sí parcial / No"),
    (3,  False, "¿Explican la selección de los diseños de estudio a incluir?", "Sí / No"),
    (4,  True,  "¿Estrategia de búsqueda exhaustiva (≥2 bases, gris, registros)?",
                "Sí / Sí parcial / No"),
    (5,  False, "¿Selección de estudios por duplicado (o kappa ≥0.80)?", "Sí / No"),
    (6,  False, "¿Extracción de datos por duplicado (o kappa ≥0.80)?", "Sí / No"),
    (7,  True,  "¿Lista de estudios excluidos CON justificación de cada uno?",
                "Sí / Sí parcial / No"),
    (8,  False, "¿Describen los estudios incluidos con detalle suficiente?",
                "Sí / Sí parcial / No"),
    (9,  True,  "¿Técnica satisfactoria para evaluar el RoB de los estudios individuales?",
                "Sí / Sí parcial / No / Sólo EINA"),
    (10, False, "¿Reportan las fuentes de financiación de los estudios incluidos?", "Sí / No"),
    (11, True,  "Si hubo meta-análisis: ¿métodos de combinación estadística apropiados?",
                "Sí / No / No meta-análisis"),
    (12, True,  "Si hubo meta-análisis: ¿evalúan el impacto del RoB en los resultados combinados?",
                "Sí / No / No meta-análisis"),
    (13, True,  "¿Consideran el RoB al interpretar/discutir los resultados?", "Sí / No"),
    (14, False, "¿Explican y discuten la heterogeneidad observada?", "Sí / No"),
    (15, True,  "Si hubo síntesis cuantitativa: ¿investigan el sesgo de publicación y su impacto?",
                "Sí / No / No meta-análisis"),
    (16, False, "¿Reportan conflictos de interés y financiación de la revisión?", "Sí / No"),
]


def extraer_resultados_principales(abstract):
    """Extrae TODAS las medidas de efecto del abstract (RR/OR/HR/MD/SMD/WMD + IC95%).
    Best-effort por regex; el evaluador verifica en el texto. Devuelve lista de strings."""
    txt = abstract or ""
    # Pase 1: medida ETIQUETADA (RR/OR/HR/MD…), admitiendo la abreviatura entre corchetes/paréntesis
    # que algunas revistas intercalan (p. ej. "risk ratio [RR] 0·94 [95% CI 0·86-1·02]").
    pat = re.compile(
        r"\b(WMD|SMD|MD|aRR|aOR|RR|OR|HR|risk ratio|odds ratio|hazard ratio|"
        r"mean difference|relative risk)\b"
        r"(?:\s*[\[\(](?:a?RR|a?OR|HR|WMD|SMD|MD)[\]\)])?"
        r"\s*(?:of|was|were|=|:)?\s*"
        r"(-?\s?\d+(?:[.,·]\d+)?)\s*[;,(\[]?\s*"
        r"(?:95\s*%?\s*(?:ci|confidence interval)\s*[:=,]?\s*"
        r"(-?\s?\d+(?:[.,·]\d+)?)\s*(?:to|,|-|–|—|;)\s*(-?\s?\d+(?:[.,·]\d+)?))?",
        re.I)
    # Pase 2: estimador "pelado" (sin token) seguido inmediatamente de (95% CI a–b) — captura
    # subgrupos escritos como "(0·99 [95% CI 0·91-1·07])". Patrón muy específico → bajo falso positivo.
    pat2 = re.compile(
        r"(?<![\w·.,])(-?\d+(?:[.,·]\d+)?)\s*[\[\(]\s*95\s*%?\s*(?:ci|confidence interval)\s*[:=,]?\s*"
        r"(-?\s?\d+(?:[.,·]\d+)?)\s*(?:to|,|-|–|—|;)\s*(-?\s?\d+(?:[.,·]\d+)?)",
        re.I)

    def _n(x):
        return (x or "").replace(" ", "").replace("·", ".").replace(",", ".")
    vistos, salida = set(), []

    def _add(label, val, lo=None, hi=None):
        sig = (_n(val), _n(lo), _n(hi))  # dedup por las CIFRAS, no por la etiqueta
        if sig in vistos:
            return
        vistos.add(sig)
        s = ("%s %s" % (label, val.replace(" ", ""))) if label else val.replace(" ", "")
        if lo and hi:
            s += " (IC95%% %s a %s)" % (lo.replace(" ", ""), hi.replace(" ", ""))
        salida.append(s)

    for m in pat.finditer(txt):
        medida = m.group(1).upper().replace("RISK RATIO", "RR").replace("RELATIVE RISK", "RR")
        medida = medida.replace("ODDS RATIO", "OR").replace("HAZARD RATIO", "HR")
        medida = medida.replace("MEAN DIFFERENCE", "MD")
        _add(medida, m.group(2), m.group(3), m.group(4))
    for m in pat2.finditer(txt):
        _add(None, m.group(1), m.group(2), m.group(3))  # sin etiqueta; el evaluador la asigna
    return salida[:12]


def detectar_registro_protocolo(abstract):
    """Pista para el ítem 2/dominio crítico: ¿menciona protocolo registrado? (no afirma, señala)."""
    low = (abstract or "").lower()
    if "prospero" in low or re.search(r"crd\d{6,}", low):
        return "Menciona PROSPERO / nº CRD → posible protocolo registrado (verificar en el texto)."
    if "registered" in low and "protocol" in low:
        return "Menciona 'registered protocol' (verificar registro y fecha en el texto)."
    if "protocol" in low:
        return "Menciona 'protocol' (verificar si es previo y registrado)."
    return "No se detecta mención de protocolo/registro en el abstract (revisar texto completo)."


def hoja_apreciacion(art, abstract, insumos, resultados, registro):
    L = []
    L.append("\n" + "=" * 78)
    L.append("HOJA DE APRECIACIÓN CRÍTICA DE RS  (insumos automáticos + JUICIO del evaluador)")
    L.append("=" * 78)
    L.append("Artículo : %s (%s). %s." % (art.get("primer_autor") or "—", art.get("anio") or "s.f.",
                                          art.get("titulo", "")))
    L.append("Revista  : %s" % art.get("revista", ""))
    L.append("Tipo     : %s" % (art.get("tipo") or "—"))
    if art.get("url"):
        L.append("🔗 PubMed : %s" % art["url"])
    if art.get("doi"):
        L.append("🔗 DOI    : https://doi.org/%s" % art["doi"])
    if art.get("pdf_url"):
        L.append("📄 PDF    : %s" % art["pdf_url"])
    elif art.get("doi") and art.get("oa") is False:
        L.append("🔒 PDF    : sin acceso abierto — biblioteca / préstamo / autor")
    # --- 3.1 La pregunta del estudio ---
    L.append("-" * 78)
    L.append("3.1 · LA PREGUNTA DEL ESTUDIO (completa con el texto):")
    # El tipo de publicación de PubMed es más fiable que el texto para identificar la RS.
    tipo_pub = art.get("tipo") or ""
    if "Systematic Review" in tipo_pub or "Meta-Analysis" in tipo_pub:
        tipo_est = "Revisión sistemática" + (" / metaanálisis" if "Meta-Analysis" in tipo_pub else "")
        tipo_est += "  (detección por abstract: %s)" % insumos["diseno"]
    else:
        tipo_est = insumos["diseno"]
    L.append("  • Tipo de estudio        : %s" % tipo_est)
    L.append("  • Adecuación del diseño  : ¿responde bien la pregunta PICOT?")
    L.append("  • Población (P)          : ¿coincide con tu P? (indirectness si difiere)")
    L.append("  • Intervención y comp.   : ¿coinciden con tu I y C?")
    L.append("  • Desenlace(s) (O)       : ¿coinciden con tu O? ¿cómo los midieron?")
    # --- Resultados principales ---
    L.append("-" * 78)
    L.append("RESULTADOS PRINCIPALES (medidas de efecto detectadas — verifícalas en el texto):")
    L.append("  • Nº de estudios        : %s" % (insumos["nstudies"] or "(revisar en el texto)"))
    L.append("  • Heterogeneidad I²     : %s" % (insumos["i2"] or "(revisar en el texto)"))
    if resultados:
        for r in resultados:
            L.append("  • %s" % r)
    else:
        L.append("  • (no se detectaron medidas de efecto con IC — revisar en el texto)")
    L.append("  Recuerda: RR/OR/HR nulo=1 · MD/SMD nulo=0 · reporta el IC95% y si cruza el nulo.")
    # --- AMSTAR 2 ---
    L.append("-" * 78)
    L.append("AMSTAR 2 · CREDIBILIDAD (juzga cada ítem; ⭐ = DOMINIO CRÍTICO):")
    L.append("  Registro/protocolo (ítem 2): %s" % registro)
    for num, critico, pregunta, opciones in AMSTAR2_ITEMS:
        estrella = "⭐" if critico else "  "
        L.append("  %s %2d. %s" % (estrella, num, pregunta))
        L.append("          [%s] → ____" % opciones)
    L.append("  Dominios críticos = ítems 2, 4, 7, 9, 11, 13, 15.")
    L.append("  Requieren TEXTO COMPLETO: lista de excluidos (7), tabla RoB (9), funnel plot (15),")
    L.append("  registro del protocolo (2). No los juzgues sólo con el abstract.")
    # --- 3.3 Calidad y limitaciones ---
    L.append("-" * 78)
    L.append("3.3 · CALIDAD METODOLÓGICA Y LIMITACIONES:")
    L.append("  • Riesgo de sesgo        : ítems 9/12/13 — ¿evalúan y consideran el RoB?")
    L.append("  • Completitud búsqueda   : ítems 4 y 2 — ¿≥2 bases? ¿protocolo registrado?")
    inc = "  • Heterogeneidad         : ítems 11/14 — "
    if insumos["i2"]:
        try:
            val = float(insumos["i2"].replace("%", "").replace(",", "."))
            inc += "I²=%s → %s" % (insumos["i2"],
                                   "alta (¿combinables?)" if val >= 50 else "baja/moderada")
        except ValueError:
            inc += "I²=%s" % insumos["i2"]
    else:
        inc += "¿estudios suficientemente similares para combinarse?"
    L.append(inc)
    L.append("  • Limitaciones declaradas: ¿los autores las reconocen? ¿autocrítica suficiente?")
    L.append("  • Conflicto de interés   : ítems 16 (RS) y 10 (estudios) — ¿financiamiento? ¿influye?")
    # --- Confianza global ---
    L.append("-" * 78)
    L.append("CONFIANZA GLOBAL EN LA RS (regla AMSTAR 2 — cuenta primero los fallos CRÍTICOS):")
    L.append("  Alta            → 0–1 debilidad NO crítica")
    L.append("  Moderada        → >1 debilidad no crítica, sin fallos críticos")
    L.append("  Baja            → 1 fallo crítico")
    L.append("  Críticamente baja → ≥2 fallos críticos")
    L.append("  → El nivel final lo asigna el evaluador. Este script NO inventa el veredicto.")
    L.append("  Nota: credibilidad (AMSTAR 2) ≠ certeza del efecto (GRADE → usa --grade).")
    L.append("=" * 78 + "\n")
    return "\n".join(L)


# --------------------------------------------------------------------------- #
# Salida
# --------------------------------------------------------------------------- #
def cita_corta(a):
    return "%s (%s). %s. %s.%s" % (
        a.get("primer_autor") or "—", a.get("anio") or "s.f.",
        a.get("titulo", ""), a.get("revista", ""),
        " doi:%s" % a["doi"] if a.get("doi") else "")


def imprimir_consola(arts, total, conciso=False):
    print("\n" + "=" * 78)
    print("RESULTADOS  (mostrando %d de %d encontrados)" % (len(arts), total))
    print("=" * 78)
    for i, a in enumerate(arts, 1):
        autores = ", ".join(a["autores"][:3]) + (" et al." if len(a["autores"]) > 3 else "")
        etiqueta = "[%s] " % a["fuente"] if a.get("fuente") and a["fuente"] != "PubMed" else ""
        print("\n%2d. %s%s" % (i, etiqueta, a["titulo"]))
        sub = autores or a.get("primer_autor") or ""
        print("    %s%s%s (%s)" % (sub, " — " if sub else "", a.get("revista", ""), a.get("anio", "")))
        if not conciso and a.get("tipo"):
            print("    Tipo: %s" % a["tipo"])
        # --- Links SIEMPRE ---
        if a.get("url"):
            print("    🔗 %s" % a["url"])
        if a.get("doi"):
            print("    🔗 https://doi.org/%s" % a["doi"])
        # --- Texto completo legal ---
        if a.get("pdf_url"):
            print("    📄 PDF gratis (legal): %s" % a["pdf_url"])
        elif a.get("doi") and a.get("oa") is False:
            print("    🔒 Sin acceso abierto. Vías legales: biblioteca institucional · "
                  "préstamo interbibliotecario · pedir el PDF al autor.")
    print("\n" + "-" * 78)
    print("Todas estas referencias existen y son verificables (links reales).")
    print("-" * 78 + "\n")


def exportar(arts, total, query, ruta):
    ext = os.path.splitext(ruta)[1].lower()
    if ext == ".csv":
        import csv
        with open(ruta, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["#", "Fuente", "Cita corta", "Autores", "Año", "Revista", "PMID", "DOI",
                        "URL", "PDF_gratis", "Tipo"])
            for i, a in enumerate(arts, 1):
                w.writerow([i, a.get("fuente", ""), cita_corta(a), "; ".join(a.get("autores", [])),
                            a.get("anio", ""), a.get("revista", ""), a.get("pmid", ""),
                            a.get("doi", ""), a.get("url", ""), a.get("pdf_url", ""), a.get("tipo", "")])
    else:
        L = ["# Resultados de búsqueda de evidencia\n",
             "**Estrategia (lista para pegar en PubMed):**\n", "```\n%s\n```\n" % query,
             "**Total:** %d  ·  **Mostrados:** %d\n" % (total, len(arts)),
             "\n## Artículos (con enlaces)\n",
             "| # | Fuente | Cita corta (autor, año, revista) | PubMed | DOI | PDF gratis |",
             "|---|---|---|---|---|---|"]
        for i, a in enumerate(arts, 1):
            pub = "[PMID %s](%s)" % (a["pmid"], a["url"]) if a.get("pmid") else "[ver](%s)" % a.get("url", "")
            doi = "[%s](https://doi.org/%s)" % (a["doi"], a["doi"]) if a.get("doi") else "—"
            pdf = "[PDF](%s)" % a["pdf_url"] if a.get("pdf_url") else ("🔒 vía biblioteca" if a.get("doi") else "—")
            L.append("| %d | %s | %s (%s). %s. *%s*. | %s | %s | %s |" % (
                i, a.get("fuente", ""), a.get("primer_autor") or "—", a.get("anio") or "s.f.",
                a.get("titulo", "").replace("|", "/"), a.get("revista", ""), pub, doi, pdf))
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(L) + "\n")
    print("✓ Exportado a: %s" % ruta)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main():
    p = argparse.ArgumentParser(
        description="Agente de búsqueda eficiente de evidencia (referencias reales, no inventadas).",
        formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--picot", "--conceptos", dest="picot", metavar="ARCHIVO.json",
                   help="Ficha PICOT en JSON (por defecto: el caso de errores de medicación).")
    p.add_argument("--bloque", action="append", default=[], metavar='"t1 OR t2"',
                   help="Define un bloque de conceptos (repetir). Modo general.")
    p.add_argument("--ambito", choices=list(AMBITOS), help="Tipo de pregunta (filtro Clinical Queries).")
    p.add_argument("--rs", action="store_true", help="Solo revisiones sistemáticas.")
    p.add_argument("--punto-de-cuidado", dest="pdc", action="store_true",
                   help="Modo consulta: evidencia sintetizada (guías + RS), top 5, conciso.")
    p.add_argument("--fuente", choices=["pubmed", "epistemonikos", "ambas"], default="pubmed",
                   help="Fuente(s) a consultar (def. pubmed).")
    p.add_argument("--desde", metavar="AAAA"); p.add_argument("--hasta", metavar="AAAA")
    p.add_argument("-n", "--num", type=int, default=10, help="Número de resultados (def. 10).")
    p.add_argument("--orden", choices=["relevance", "date"], default="relevance")
    p.add_argument("--mostrar-estrategia", action="store_true", help="Mostrar la estrategia y salir.")
    p.add_argument("--sintaxis", choices=list(SINTAXIS),
                   help="Traducir la estrategia a la sintaxis de otra base y salir.")
    p.add_argument("--sugerir-mesh", metavar='"término"', help="Sugerir vocabulario MeSH y salir.")
    p.add_argument("--verificar", metavar='"DOI o título"', help="Verificar si una referencia existe.")
    p.add_argument("--abstract", metavar="PMID[,PMID]", help="Mostrar el/los abstract(s) y salir.")
    p.add_argument("--grade", metavar="PMID", help="Hoja de trabajo GRADE de un artículo y salir.")
    p.add_argument("--apreciacion", metavar="PMID|DOI",
                   help="Hoja de apreciación crítica de una RS (AMSTAR 2 + resultados + 3.1/3.3) y salir.")
    p.add_argument("--guardar", metavar="NOMBRE", help="Guardar la ficha PICOT en mis_picots/.")
    p.add_argument("--export", metavar="ARCHIVO.md|.csv", help="Exportar resultados (Markdown o CSV).")
    p.add_argument("--sin-fulltext", dest="fulltext", action="store_false",
                   help="No consultar Unpaywall (más rápido; igual muestra PubMed/DOI).")
    p.set_defaults(fulltext=True)
    args = p.parse_args()

    # ---- Abstract ----
    if args.abstract:
        print(efetch_abstract(args.abstract.replace(" ", "")))
        return

    # ---- GRADE-asist ----
    if args.grade:
        pmid = args.grade.strip()
        arts = esummary([pmid])
        if not arts:
            sys.exit("No se encontró el PMID %s en PubMed." % pmid)
        art = arts[0]
        if args.fulltext:
            enriquecer_fulltext(arts)
        ab = efetch_abstract(pmid)
        print(hoja_grade(art, ab, extraer_insumos_grade(ab), extraer_resultados_principales(ab)))
        print("ABSTRACT (para el juicio):\n" + ab)
        return

    # ---- Apreciación crítica de RS (AMSTAR 2 + resultados + 3.1/3.3) ----
    if args.apreciacion:
        ref = args.apreciacion.strip()
        # Acepta DOI: lo resuelve a PMID reutilizando verificar().
        if re.match(r"^(https?://)?(dx\.)?doi\.org/", ref) or re.match(r"^10\.\d{4,9}/\S+$", ref):
            v = verificar(ref)
            if not v.get("encontrado"):
                sys.exit("No se encontró ese DOI en PubMed: %s" % ref)
            pmid = v["encontrado"]["pmid"]
        else:
            pmid = ref
        arts = esummary([pmid])
        if not arts:
            sys.exit("No se encontró el PMID %s en PubMed." % pmid)
        art = arts[0]
        if args.fulltext:
            enriquecer_fulltext(arts)
        ab = efetch_abstract(pmid)
        insumos = extraer_insumos_grade(ab)
        print(hoja_apreciacion(art, ab, insumos,
                               extraer_resultados_principales(ab),
                               detectar_registro_protocolo(ab)))
        print("ABSTRACT (para el juicio):\n" + ab)
        return

    # ---- Sugeridor MeSH ----
    if args.sugerir_mesh:
        print('\nVocabulario MeSH sugerido para: "%s"' % args.sugerir_mesh)
        sug = mesh_lookup(args.sugerir_mesh)
        if not sug:
            print("  (sin coincidencias en MeSH; usa lenguaje libre [tiab])\n"); return
        for s in sug:
            print('\n  MeSH: "%s"[Mesh]' % s["principal"])
            if s["sinonimos"]:
                print("  Sinónimos (para [tiab]): " + ", ".join(s["sinonimos"][:10]))
            if s["nota"]:
                print("  Definición: %s" % s["nota"][:200])
        print()
        return

    # ---- Verificación ----
    if args.verificar:
        v = verificar(args.verificar)
        marca = {"Sí": "✓ SÍ EXISTE", "Parcial": "≈ PARCIAL", "No": "✗ NO EXISTE"}[v["veredicto"]]
        print("\n" + "=" * 70 + "\nVERIFICACIÓN DE REFERENCIA\n" + "=" * 70)
        print("Consulta : %s" % v["consulta"])
        print("Veredicto: %s" % marca)
        print("Motivo   : %s" % v["motivo"])
        if v["encontrado"]:
            a = v["encontrado"]
            print("\nEn PubMed se encontró:\n  %s\n  PMID: %s  |  %s" % (cita_corta(a), a["pmid"], a["url"]))
        print("=" * 70 + "\n")
        return

    # ---- Ficha (modo general vs preset/biblioteca) ----
    if args.bloque:
        ficha = ficha_desde_cli(args.bloque, args.ambito)
    else:
        ruta = args.picot or PRESET_CASO
        if not os.path.exists(ruta):
            sys.exit("No se encontró la ficha: %s" % ruta)
        ficha, _, _ = cargar_ficha(ruta)
    bloques = [b["terminos"] for b in ficha["bloques"]]
    nombres = [b["concepto"] for b in ficha["bloques"]]
    ambito = args.ambito or ficha.get("ambito") or None

    # ---- Traductor de sintaxis (otra base de datos) ----
    if args.sintaxis:
        cadena, notas = traducir_sintaxis(bloques, args.sintaxis)
        print("\nESTRATEGIA EN SINTAXIS DE: %s" % args.sintaxis.upper())
        print("(OR dentro de cada concepto · AND entre conceptos)\n")
        print(cadena)
        if args.sintaxis == "pubmed" and (args.rs or args.pdc):
            print("\n[+] Añade el filtro de RS: AND systematic[sb]")
        for n in notas:
            print("\nNota: " + n)
        print()
        return

    # ---- Guardar ficha en la biblioteca ----
    if args.guardar:
        if args.ambito:
            ficha["ambito"] = args.ambito
        ruta = guardar_ficha(ficha, args.guardar)
        print("✓ Ficha guardada en: %s" % ruta)
        # Guardar no impide buscar: continúa con la búsqueda normalmente.

    num = 5 if args.pdc else args.num
    query = build_query(bloques, rs=args.rs, ambito=ambito, pdc=args.pdc,
                        desde=args.desde, hasta=args.hasta)

    # ---- Mostrar estrategia ----
    if ficha.get("nombre"):
        print("\nFICHA: %s" % ficha["nombre"])
    if ficha.get("pregunta"):
        print("Pregunta PICOT: %s" % ficha["pregunta"])
    print("\nESTRATEGIA (OR dentro de cada concepto · AND entre conceptos):")
    print(estrategia_legible(bloques, nombres))
    if args.pdc:
        print("  [+] Modo punto-de-cuidado: guías + revisiones sistemáticas (top %d)" % num)
    elif args.rs:
        print("  [+] Filtro: revisiones sistemáticas")
    if ambito:
        print("  [+] Ámbito (Clinical Queries): %s" % ambito)
    if args.desde or args.hasta:
        print("  [+] Años: %s–%s" % (args.desde or "…", args.hasta or "…"))
    print("\nCadena enviada a PubMed:\n  %s" % query)

    if args.mostrar_estrategia:
        print(); return

    # ---- Buscar ----
    resultados = []
    total = 0
    if args.fuente in ("pubmed", "ambas"):
        print("\nBuscando en PubMed…")
        r = esearch_full(query, retmax=num, sort=args.orden)
        total, ids = r["count"], r["ids"]
        # Seguridad: avisar si PubMed descartó términos en silencio
        alertar_terminos_descartados(r["warnings"])
        if r["translation"]:
            print("\nAsí interpretó PubMed la consulta (QueryTranslation):\n  %s" % r["translation"])
        if total == 0:
            print("\nSin resultados en PubMed. Sugerencias: quita --rs/--punto-de-cuidado, "
                  "amplía años, o elimina el bloque más restrictivo.\n")
        else:
            resultados += esummary(ids)

    if args.fuente in ("epistemonikos", "ambas"):
        print("Consultando Epistemonikos…")
        epi, enlace, uso_api = buscar_epistemonikos(bloques, retmax=num)
        if uso_api and epi:
            resultados += epi
            print("  (vía API de Epistemonikos)")
        else:
            print("  Epistemonikos requiere token de API. Búscalo con un clic aquí:")
            print("  → %s" % enlace)
            print("  (Para integrar resultados, registra un token y expórtalo como EPISTEMONIKOS_TOKEN.)")

    if resultados and args.fulltext:
        print("Buscando texto completo gratis (legal, vía Unpaywall)…")
        enriquecer_fulltext(resultados)

    if resultados:
        imprimir_consola(resultados, max(total, len(resultados)), conciso=args.pdc)
        if args.export:
            exportar(resultados, max(total, len(resultados)), query, args.export)


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as e:
        sys.exit("Error de red: %s" % e)
    except KeyboardInterrupt:
        sys.exit("\nInterrumpido.")
