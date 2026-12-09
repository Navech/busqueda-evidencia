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
        doi, pmcid = "", ""
        for x in a.get("articleids", []):
            if x.get("idtype") == "doi":
                doi = x.get("value", "")
            elif x.get("idtype") == "pmc":
                # esummary ya lo trae: sale gratis, sin request extra, y es la ruta
                # de texto completo más fiable de todas.
                pmcid = x.get("value", "")
        autores = [au["name"] for au in a.get("authors", []) if au.get("authtype") == "Author"]
        art = {
            "fuente": "PubMed", "pmid": pid,
            "titulo": (a.get("title") or "").rstrip("."),
            "autores": autores,
            "primer_autor": a.get("sortfirstauthor", autores[0] if autores else ""),
            "anio": (a.get("pubdate", "") or "")[:4],
            "revista": a.get("source", ""),
            "doi": doi,
            "tipo": ", ".join(a.get("pubtype", [])),
            "url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % pid,
        }
        if pmcid:
            art["pmcid"] = pmcid
            art["pmc_url"] = "https://pmc.ncbi.nlm.nih.gov/articles/%s/" % pmcid
        arts.append(art)
    return arts


def efetch_abstract(pmids):
    """Devuelve el/los abstract(s) en texto plano (formato MEDLINE legible)."""
    ids = pmids if isinstance(pmids, str) else ",".join(pmids)
    return _eutils("efetch.fcgi", {
        "db": "pubmed", "id": ids, "rettype": "abstract", "retmode": "text"})


# --------------------------------------------------------------------------- #
# Texto completo gratis y LEGAL (Unpaywall)  ·  NO se usa Sci-Hub / Anna's Archive
# --------------------------------------------------------------------------- #
# Dominios comprobados empíricamente. Springer/Wiley/Elsevier/Nature devuelven 403 o
# redirigen a un IdP; PMC .../pdf/ devuelve reCAPTCHA. Se ordenan al final para no
# gastar intentos en ellos.
DOMINIOS_BLOQUEADOS = ("link.springer.com", "onlinelibrary.wiley.com", "sciencedirect.com",
                       "tandfonline.com", "journals.sagepub.com", "idp.", "nature.com/articles")
EDITORES_OA_OK = ("journals.plos.org", "frontiersin.org", "biomedcentral.com", "bmj.com",
                  "mdpi.com", "elifesciences.org", "jmir.org", "cell.com", "hindawi.com")
UA_NAVEGADOR = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def normalizar_pmc(url):
    """Lleva cualquier forma de URL de PMC a la página HTML canónica.

    Unpaywall devuelve formas legacy (`www.ncbi.nlm.nih.gov/pmc/articles/8056687`, sin
    prefijo PMC) y a veces la ruta `/pdf/`, que responde con reCAPTCHA. La HTML sí se puede
    leer con WebFetch o curl.
    """
    if not url:
        return url
    m = re.search(r"/pmc/articles/(PMC)?(\d+)", url) or re.search(r"/articles/(PMC)?(\d+)", url)
    if m and ("ncbi.nlm.nih.gov" in url or "europepmc.org" in url or "pmc." in url):
        return "https://pmc.ncbi.nlm.nih.gov/articles/PMC%s/" % m.group(2)
    return url


def _clase_oa(url):
    """Clasifica una localización OA para ordenarla por probabilidad real de éxito."""
    u = (url or "").lower()
    if "ncbi.nlm.nih.gov/pmc" in u or "pmc.ncbi" in u or "europepmc.org/pmc" in u:
        return 0, "pmc"
    if any(b in u for b in DOMINIOS_BLOQUEADOS):
        return 3, "bloqueado"
    if any(e in u for e in EDITORES_OA_OK):
        return 2, "editor OA"
    return 1, "repositorio"


def unpaywall(doi):
    """
    Busca una versión de acceso abierto LEGAL de un DOI (manuscrito del autor,
    repositorio, OA híbrido, PubMed Central...). Devuelve dict o None.

    Recorre TODAS las oa_locations, no solo best_oa_location: para muchos artículos
    la "mejor" según Unpaywall es la del editor, que bloquea, mientras que en la lista
    hay una copia en PMC o en un repositorio que sí se puede leer.
    """
    if not doi:
        return None
    url = "https://api.unpaywall.org/v2/%s?email=%s" % (urllib.parse.quote(doi), EMAIL)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": TOOL})
        d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
        time.sleep(PAUSA)
    except urllib.error.HTTPError as e:
        # Un fallo de red NO es lo mismo que un paywall: distinguirlo evita
        # falsos "sin acceso abierto" silenciosos.
        return {"is_oa": None, "oa_status": "", "pdf_url": "", "locations": [],
                "error": "HTTP %s" % e.code}
    except Exception as e:
        return {"is_oa": None, "oa_status": "", "pdf_url": "", "locations": [],
                "error": str(e)[:80]}

    brutas = list(d.get("oa_locations") or [])
    best = d.get("best_oa_location")
    if best and not any((l.get("url") == best.get("url")) for l in brutas):
        brutas.insert(0, best)

    locs, vistas = [], set()
    for l in brutas:
        u = normalizar_pmc(l.get("url_for_pdf") or l.get("url") or "")
        if not u or u in vistas:
            continue
        vistas.add(u)
        orden, clase = _clase_oa(u)
        locs.append({"url": u, "clase": clase, "orden": orden,
                     "host_type": l.get("host_type") or "", "version": l.get("version") or ""})
    locs.sort(key=lambda x: x["orden"])
    return {
        "is_oa": bool(d.get("is_oa")),
        "oa_status": d.get("oa_status") or "",
        "pdf_url": locs[0]["url"] if locs else "",
        "via": locs[0]["clase"] if locs else "",
        "locations": locs,
        "error": None,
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
                a["oa_via"] = info.get("via", "")
                a["oa_locations"] = info.get("locations", [])
                a["fulltext_error"] = info.get("error")
        # El PMCID que ya trae esummary es la ruta más fiable: si no hay PDF de Unpaywall,
        # la página HTML de PMC igual sirve.
        if not a.get("pdf_url") and a.get("pmc_url"):
            a["pdf_url"] = a["pmc_url"]
            a["oa"] = True
            a["oa_via"] = "pmc"
    return arts


PMC_AWS = "https://pmc-oa-opendata.s3.amazonaws.com"


def pmc_aws_json(pmc_url_o_id):
    """URL del JSON de metadatos de la copia abierta de PMC en AWS (pmc-oa-opendata).
    Ese JSON lista pdf_url, xml_url y media_urls (figuras Y suplementos). No pasa por
    el reCAPTCHA de pmc.ncbi.nlm.nih.gov. Solo existe para artículos del subconjunto OA."""
    m = re.search(r"PMC(\d+)", pmc_url_o_id or "")
    if not m:
        return ""
    pmcid = "PMC" + m.group(1)
    return "%s/%s.1/%s.1.json" % (PMC_AWS, pmcid, pmcid)


def plan_fulltext(art):
    """Receta ordenada para conseguir el texto completo. El script no descarga (stdlib):
    imprime las rutas que SÍ funcionan, en orden, y marca las que no."""
    L = ["\n" + "=" * 78,
         "PLAN DE TEXTO COMPLETO — %s" % cita_corta(art),
         "=" * 78]
    rutas = []
    if art.get("pmc_url"):
        aws = pmc_aws_json(art["pmc_url"])
        if aws:
            rutas.append(("pmc-aws", aws, "ok"))
        rutas.append(("pmc", art["pmc_url"], "ok"))
    for l in art.get("oa_locations") or []:
        if art.get("pmc_url") and l["url"] == art["pmc_url"]:
            continue
        rutas.append((l["clase"], l["url"], "bloqueado" if l["clase"] == "bloqueado" else "ok"))
    if not rutas:
        L.append("Sin localizaciones de acceso abierto conocidas.")
        if art.get("doi"):
            L.append("  DOI: https://doi.org/%s" % art["doi"])
        L.append("\nVías legales: biblioteca institucional · préstamo interbibliotecario ·")
        L.append("pedir el PDF al autor de correspondencia · buscar el preprint.")
        L.append("Si no lo consigues: DÍSELO al usuario, pide el PDF, y marca la respuesta")
        L.append("como PROVISIONAL / basada solo en abstract. NUNCA inventes los datos.")
        L.append("=" * 78)
        return "\n".join(L)

    L.append("Rutas ordenadas por probabilidad de éxito:")
    for i, (clase, url, estado) in enumerate(rutas, 1):
        if estado == "bloqueado":
            L.append(" %d. [%s]  %s" % (i, clase, url))
            L.append("      ⛔ este dominio devuelve 403 o redirige a un IdP — NO gastes intentos")
            continue
        etiqueta = {"pmc": "PMC · HTML", "pmc-aws": "PMC · AWS (PDF + figuras + suplementos)"}.get(
            clase, clase)
        L.append(" %d. [%s]  %s" % (i, etiqueta, url))
        if clase == "pmc-aws":
            L.append("      Bash → curl -s \"%s\" -o meta.json ; en el JSON, pdf_url y media_urls vienen como"
                     % url)
            L.append("      s3://pmc-oa-opendata/… → cámbialo por %s/… (sin el ?md5=) y baja TODO:" % PMC_AWS)
            L.append("      PDF + cada figura + cada suplemento (docx/xlsx/tiff). 404 = no está en el subconjunto OA.")
        elif clase == "pmc":
            L.append("      WebFetch → esta URL tal cual  (NUNCA la ruta /pdf/ : devuelve reCAPTCHA)")
            L.append("      Bash → curl -sL -A \"$UA\" \"%s\" -o /tmp/ft.html   → Read /tmp/ft.html"
                     % url)
        elif url.lower().endswith(".pdf") or "pdf" in url.lower():
            L.append("      Bash → curl -sL -A \"$UA\" \"%s\" -o /tmp/ft.pdf && pdftotext /tmp/ft.pdf "
                     "/tmp/ft.txt   → Read /tmp/ft.txt" % url)
        else:
            L.append("      WebFetch → esta URL   ·   o curl -sL -A \"$UA\" … -o /tmp/ft.html → Read")
    L.append("")
    L.append("Excepción útil: nature.com/articles/XXXX.pdf SÍ baja con curl -A \"$UA\";")
    L.append("la página HTML nature.com/articles/XXXX (sin .pdf) NO.")
    L.append("Si la página PMC da reCAPTCHA y no hay copia AWS: API OAI de PMC →")
    L.append("  https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/?verb=GetRecord&identifier="
             "oai:pubmedcentral.nih.gov:<nº PMCID>&metadataPrefix=pmc  (texto completo en XML).")
    L.append("Lectura ÍNTEGRA: cuerpo entero + tablas + figuras vistas como imagen + suplementos.")
    L.append("Máximo 1 intento por dominio bloqueado. Si todas fallan: pide el PDF al usuario")
    L.append("y marca la respuesta PROVISIONAL. Nunca Sci-Hub / Anna's Archive.")
    L.append("")
    L.append("UA=\"%s\"" % UA_NAVEGADOR)
    L.append("=" * 78)
    return "\n".join(L)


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
# --------------------------------------------------------------------------- #
# Fuentes fuera de PubMed: ERIC (educación/psicología), Europe PMC y OpenAlex.
# Las tres son gratis y sin token. Existen porque PubMed NO cubre la psicología
# cognitiva ni la investigación educativa: declarar "no hay evidencia" habiendo
# buscado solo en PubMed es un error de cobertura, no un hallazgo.
# --------------------------------------------------------------------------- #
CLAVES_ART = ("fuente", "pmid", "titulo", "autores", "primer_autor",
              "anio", "revista", "doi", "tipo", "url")


def _art(fuente, **kw):
    """Construye un artículo con el contrato completo. imprimir_consola accede a
    varias claves sin .get, así que ninguna puede faltar."""
    a = {k: (kw.get(k) or "") for k in CLAVES_ART}
    a["autores"] = kw.get("autores") or []
    a["fuente"] = fuente
    if not a["primer_autor"] and a["autores"]:
        a["primer_autor"] = a["autores"][0]
    for k, v in kw.items():
        if k not in CLAVES_ART:
            a[k] = v
    return a


def _http_json(url, timeout=25):
    """GET JSON genérico (fuera de NCBI). Respeta la pausa de cortesía."""
    req = urllib.request.Request(url, headers={"User-Agent": TOOL})
    d = json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8"))
    time.sleep(PAUSA)
    return d


def _terminos(bloques):
    """Normaliza a lista de listas de términos parseados.

    Acepta las dos formas que circulan por el script: la ficha PICOT
    ([{concepto, terminos:[...]}, ...]) y la lista cruda de --sintaxis ([[t1, t2], ...]).
    """
    out = []
    for b in bloques:
        crudos = b.get("terminos") if isinstance(b, dict) else b
        out.append([_parse_termino(t) for t in (crudos or []) if t and str(t).strip()])
    return out


def traducir_eric(bloques, rs=False, desde=None, hasta=None, solo_peer=True):
    """Traduce a la sintaxis Solr de la API de ERIC."""
    notas, partes = [], []
    hay_mesh = False
    for terms in _terminos(bloques):
        alt = []
        for t in terms:
            core = t["core"]
            if t["is_mesh"]:
                hay_mesh = True
                alt.append('subject:"%s"' % core.strip('"'))
            else:
                c = core.replace("*", "").strip('"')
                alt.append('(title:"%s" OR description:"%s")' % (c, c))
        if alt:
            partes.append("(%s)" % " OR ".join(alt))
    if hay_mesh:
        notas.append("ERIC no usa MeSH: esos términos se buscaron como descriptores del "
                     "ERIC Thesaurus (subject:). Verifica que el descriptor exista.")
    if any("*" in t["raw"] for terms in _terminos(bloques) for t in terms):
        notas.append("Solr no admite comodines dentro de frases entrecomilladas: se quitaron "
                     "los '*'. Añade variantes a mano si hace falta.")
    if rs:
        partes.append('(description:"meta-analysis" OR description:"systematic review" '
                      'OR publicationtype:"Information Analyses")')
    if desde or hasta:
        partes.append("publicationdateyear:[%s TO %s]" % (desde or "1900", hasta or "2100"))
    if solo_peer:
        partes.append("peerreviewed:T")
    return " AND ".join(partes), notas


def traducir_europepmc(bloques, rs=False, desde=None, hasta=None, preprints=True):
    """Traduce a la sintaxis de Europe PMC. Es la base nueva más fiel a PubMed:
    sí indexa MeSH, así que la traducción conserva el vocabulario controlado."""
    notas, partes = [], []
    for terms in _terminos(bloques):
        alt = []
        for t in terms:
            core = t["core"].strip('"')
            if t["is_mesh"]:
                alt.append('MESH:"%s"' % core)
            elif t["multiword"] or t["quoted"]:
                alt.append('TITLE_ABS:"%s"' % core.replace("*", ""))
            else:
                alt.append("TITLE_ABS:%s" % core)
        if alt:
            partes.append("(%s)" % " OR ".join(alt))
    if rs:
        partes.append('(PUB_TYPE:"Meta-Analysis" OR PUB_TYPE:"Systematic Review" '
                      'OR TITLE_ABS:"systematic review")')
    if desde or hasta:
        partes.append("FIRST_PDATE:[%s-01-01 TO %s-12-31]" % (desde or "1900", hasta or "2100"))
    if not preprints:
        partes.append('(SRC:"MED" OR SRC:"PMC")')
    else:
        notas.append("Incluye preprints (SRC:PPR). Un preprint NO está revisado por pares: "
                     "márcalo como tal si lo citas. Usa --sin-preprints para excluirlos.")
    return " AND ".join(partes), notas


def traducir_openalex(bloques, rs=False, desde=None, hasta=None):
    """Traduce al filtro title_and_abstract.search de OpenAlex.
    Se usa `filter=` y no `search=` porque este último ignora los booleanos."""
    notas, partes = [], []
    hay_mesh = False
    for terms in _terminos(bloques):
        alt = []
        for t in terms:
            if t["is_mesh"]:
                hay_mesh = True
            c = t["core"].strip('"').replace("*", "")
            alt.append('"%s"' % c)
        if alt:
            partes.append("(%s)" % " OR ".join(alt))
    if hay_mesh:
        notas.append("OpenAlex no tiene vocabulario controlado: los MeSH se degradaron a texto "
                     "libre.")
    notas.append("El ranking de OpenAlex es ruidoso: úsalo como red de arrastre y criba a mano. "
                 "NUNCA como única base de un veredicto.")
    return " AND ".join(partes), notas


def buscar_eric(bloques, retmax=10, desde=None, hasta=None, rs=False):
    cadena, notas = traducir_eric(bloques, rs, desde, hasta)
    url = ("https://api.ies.ed.gov/eric/?search=%s&format=json&rows=%d"
           "&fields=id,title,author,publicationdateyear,source,description,publicationtype,url,"
           "e_fulltextauth" % (urllib.parse.quote(cadena), min(retmax, 200)))
    d = _http_json(url)
    # ERIC devuelve el error DENTRO de un HTTP 200: sin esto, revienta con KeyError.
    if "error" in d:
        msg = d["error"].get("msg") if isinstance(d["error"], dict) else str(d["error"])
        return [], 0, cadena, notas + ["ERIC rechazó la sintaxis: %s" % str(msg)[:120]]
    r = d.get("response", {})
    arts = []
    for doc in r.get("docs", []):
        eid = doc.get("id", "")
        au = doc.get("author") or []
        if isinstance(au, str):
            au = [au]
        pt = doc.get("publicationtype") or []
        if isinstance(pt, str):
            pt = [pt]
        doi = ""
        for u in ([doc.get("url")] if isinstance(doc.get("url"), str) else (doc.get("url") or [])):
            m = re.search(r"doi\.org/(10\.\S+)", u or "")
            if m:
                doi = m.group(1)
        a = _art("ERIC", titulo=(doc.get("title") or "").rstrip("."), autores=au,
                 anio=str(doc.get("publicationdateyear") or ""), revista=doc.get("source") or "",
                 doi=doi, tipo=", ".join(pt), url="https://eric.ed.gov/?id=%s" % eid, eric_id=eid)
        if doc.get("e_fulltextauth"):
            a["pdf_url"] = "https://files.eric.ed.gov/fulltext/%s.pdf" % eid
            a["oa"], a["oa_via"] = True, "ERIC fulltext"
        arts.append(a)
    return arts, int(r.get("numFound", 0)), cadena, notas


def buscar_europepmc(bloques, retmax=10, desde=None, hasta=None, rs=False, preprints=True):
    cadena, notas = traducir_europepmc(bloques, rs, desde, hasta, preprints)
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=%s"
           "&format=json&pageSize=%d&resultType=core"
           % (urllib.parse.quote(cadena), min(retmax, 100)))
    d = _http_json(url)
    arts = []
    for r in (d.get("resultList", {}) or {}).get("result", []) or []:
        src = r.get("source") or ""
        etiqueta = "Europe PMC (preprint)" if src == "PPR" else "Europe PMC"
        au = [x.strip() for x in (r.get("authorString") or "").split(",") if x.strip()]
        revista = (r.get("journalTitle")
                   or ((r.get("journalInfo") or {}).get("journal") or {}).get("title")
                   or (r.get("bookOrReportDetails") or {}).get("publisher") or "")
        pmid = r.get("pmid") or ""
        a = _art(etiqueta, pmid=pmid, titulo=(r.get("title") or "").rstrip("."), autores=au,
                 anio=str(r.get("pubYear") or ""), revista=revista, doi=r.get("doi") or "",
                 tipo=", ".join((r.get("pubTypeList") or {}).get("pubType") or []),
                 url=("https://pubmed.ncbi.nlm.nih.gov/%s/" % pmid if pmid
                      else "https://europepmc.org/article/%s/%s" % (src or "MED", r.get("id", ""))))
        if r.get("pmcid"):
            a["pmcid"] = r["pmcid"]
            a["pmc_url"] = "https://pmc.ncbi.nlm.nih.gov/articles/%s/" % r["pmcid"]
        for u in ((r.get("fullTextUrlList") or {}).get("fullTextUrl") or []):
            if u.get("availabilityCode") in ("F", "OA") and not a.get("pdf_url"):
                a["pdf_url"] = normalizar_pmc(u.get("url") or "")
                a["oa"], a["oa_via"] = True, "Europe PMC"
        arts.append(a)
    return arts, int(d.get("hitCount", 0)), cadena, notas


def buscar_openalex(bloques, retmax=10, desde=None, hasta=None, rs=False):
    cadena, notas = traducir_openalex(bloques, rs, desde, hasta)
    filtros = ["title_and_abstract.search:%s" % cadena]
    if desde:
        filtros.append("from_publication_date:%s-01-01" % desde)
    if hasta:
        filtros.append("to_publication_date:%s-12-31" % hasta)
    if rs:
        filtros.append("type:review")
    url = ("https://api.openalex.org/works?filter=%s&per-page=%d&mailto=%s"
           % (urllib.parse.quote(",".join(filtros)), min(retmax, 200), EMAIL))
    d = _http_json(url)
    arts = []
    for w in d.get("results", []):
        ids = w.get("ids") or {}
        au = [(a.get("author") or {}).get("display_name") or ""
              for a in (w.get("authorships") or [])]
        loc = (w.get("primary_location") or {}).get("source") or {}
        doi = (w.get("doi") or "").replace("https://doi.org/", "")
        pmid = (ids.get("pmid") or "").rstrip("/").split("/")[-1]
        a = _art("OpenAlex", pmid=pmid, titulo=(w.get("title") or "").rstrip("."),
                 autores=[x for x in au if x], anio=str(w.get("publication_year") or ""),
                 revista=loc.get("display_name") or "", doi=doi, tipo=w.get("type") or "",
                 url=("https://doi.org/%s" % doi) if doi else (w.get("id") or ""))
        oa = w.get("open_access") or {}
        if oa.get("is_oa") and oa.get("oa_url"):
            a["pdf_url"] = normalizar_pmc(oa["oa_url"])
            a["oa"], a["oa_via"] = True, "OpenAlex"
        arts.append(a)
    return arts, int((d.get("meta") or {}).get("count", 0)), cadena, notas


def deduplicar(arts):
    """Fusiona el mismo artículo llegado por varias bases. Sin esto, Europe PMC
    (superconjunto de PubMed) duplicaría todo y aparentaría el doble de evidencia."""
    unicos, indice, fusionados = [], {}, 0
    for a in arts:
        claves = []
        if a.get("doi"):
            claves.append("doi:" + a["doi"].lower().strip())
        if a.get("pmid"):
            claves.append("pmid:" + str(a["pmid"]))
        if a.get("titulo"):
            claves.append("ti:" + _norm(a["titulo"])[:80])
        prev = next((indice[k] for k in claves if k in indice), None)
        if prev is None:
            for k in claves:
                indice[k] = a
            unicos.append(a)
            continue
        fusionados += 1
        prev.setdefault("tambien_en", [])
        if a["fuente"] not in prev["tambien_en"] and a["fuente"] != prev["fuente"]:
            prev["tambien_en"].append(a["fuente"])
        for k, v in a.items():          # rellena huecos (p. ej. Europe PMC aporta el pmcid)
            if v and not prev.get(k):
                prev[k] = v
        for k in claves:
            indice.setdefault(k, prev)
    return unicos, fusionados


NO_PROGRAMATICAS = "PsycINFO, Embase, CINAHL, Cochrane Library, LILACS, Web of Science, Scopus"


FUENTES_VALIDAS = ("pubmed", "europepmc", "eric", "openalex", "epistemonikos")
ALIAS_FUENTES = {"ambas": ["pubmed", "epistemonikos"],          # retrocompatible
                 "todas": ["pubmed", "europepmc", "eric", "openalex"]}


def normalizar_fuentes(valor):
    """'pubmed,eric' o 'todas' -> lista ordenada sin duplicados. Valida a mano porque
    --fuente ya no puede usar `choices` (acepta listas)."""
    fuentes = []
    for parte in (valor or "pubmed").split(","):
        p = parte.strip().lower()
        if not p:
            continue
        for f in ALIAS_FUENTES.get(p, [p]):
            if f not in FUENTES_VALIDAS:
                sys.exit("Fuente desconocida: '%s'. Válidas: %s (o los alias: %s)."
                         % (f, ", ".join(FUENTES_VALIDAS), ", ".join(ALIAS_FUENTES)))
            if f not in fuentes:
                fuentes.append(f)
    return fuentes or ["pubmed"]


def imprimir_cobertura(conteos, fusionados, unicos):
    print("\n" + "─" * 20 + " COBERTURA POR FUENTE " + "─" * 20)
    for nombre, mostrados, total, nota in conteos:
        print("  %-22s %3d mostrados de %6s encontrados%s"
              % (nombre, mostrados, total if total else "?", ("   " + nota) if nota else ""))
    if fusionados:
        print("  Duplicados fusionados: %d (por DOI/PMID/título)  →  Únicos: %d"
              % (fusionados, unicos))
    print("  Bases NO consultadas (no son programáticas): %s" % NO_PROGRAMATICAS)
    print("  → un 0 acá NO es un 0 en la literatura. Para esas bases usa --sintaxis y busca a mano.")
    print("─" * 62)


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


SINTAXIS = ("pubmed", "cochrane", "scopus", "lilacs", "epistemonikos",
            "eric", "europepmc", "openalex")


def traducir_sintaxis(bloques, destino):
    """Devuelve (cadena_traducida, notas[])."""
    P = [[_parse_termino(t) for t in b if t and t.strip()] for b in bloques]
    notas = []

    # Bases con traductor propio (definidos arriba, junto a sus buscadores)
    if destino == "eric":
        return traducir_eric(bloques)
    if destino == "europepmc":
        return traducir_europepmc(bloques)
    if destino == "openalex":
        return traducir_openalex(bloques)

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
    # Heterogeneidad I2 — TODOS los valores, no solo el primero: un abstract con varios
    # desenlaces trae varios I², y quedarse con el primero es una fuente clásica de cruce.
    i2_todos = []
    for m in re.finditer(r"i\s*2?\s*[=:]?\s*(\d{1,3}(?:[.,]\d+)?)\s*%", low):
        frag = " ".join(low[max(0, m.start() - 70):m.start()].split())
        i2_todos.append((m.group(1) + "%", frag[-66:]))
    i2 = i2_todos[0][0] if i2_todos else None
    # Nº de estudios incluidos (prioriza ECA; \b evita capturar dígitos a mitad de número
    # como "642" dentro de "2642 papers")
    m = re.search(r"\b(\d{1,4})\s+(?:rcts?|randomi[sz]ed controlled trials?)\b", low)
    if not m:
        m = re.search(r"\b(\d{1,4})\s+(?:studies|trials|articles)\s+(?:were\s+)?"
                      r"(?:included|met|identified|eligible)", low)
    if not m:
        m = re.search(r"\b(\d{1,4})\s+(?:studies|trials)\b", low)
    nstudies = m.group(1) if m else None
    # Medida de efecto: se reutiliza el MISMO extractor que --apreciacion.
    # Antes había una segunda regex propia acá, y mantener dos era la causa de que las dos
    # hojas dieran cifras distintas para el mismo abstract.
    medidas = extraer_resultados_principales(txt)
    efecto = medidas[0]["texto"] if medidas else None
    return {"diseno": diseno, "partida": partida, "i2": i2, "i2_todos": i2_todos,
            "nstudies": nstudies, "efecto": efecto, "medidas": medidas}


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
        L.append("  • Medidas de efecto (usa el ctx: para asignar cada una a su desenlace):")
        for i, r in enumerate(resultados, 1):
            marca = "  ✗" if any(a.startswith("✗") for a in r.get("alertas", [])) else ""
            L.append("      %d. %s%s" % (i, r["texto"], marca))
            if r.get("contexto"):
                L.append("         ctx: \"…%s\"" % r["contexto"])
        L += resumen_validacion(resultados)
    else:
        L.append("  • Efecto + IC       : %s" % (insumos["efecto"] or "(revisar en el texto)"))
    L.append("  • Heterogeneidad I² : %s" % (insumos["i2"] or "(revisar en el texto)"))
    if len(insumos.get("i2_todos") or []) > 1:
        L.append("      ⚠ hay %d valores de I² en el abstract (%s): asigna cada uno a su"
                 % (len(insumos["i2_todos"]), " · ".join(v for v, _ in insumos["i2_todos"])))
        L.append("        desenlace ANTES de juzgar inconsistencia. Contextos:")
        for v, c in insumos["i2_todos"]:
            L.append("          %-5s ← \"…%s\"" % (v, c))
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


RAZONES = ("RR", "OR", "HR", "ARR", "AOR", "IRR")   # nulo = 1, no pueden ser <= 0
DIFERENCIAS = ("MD", "SMD", "WMD", "G", "D")        # nulo = 0


def _num(x):
    """Normaliza un número de abstract a float. Devuelve None si no se puede."""
    try:
        return float((x or "").replace(" ", "").replace("·", ".").replace(",", "."))
    except (ValueError, AttributeError):
        return None


def validar_medida(medida, valor, lo, hi):
    """Valida una medida de efecto contra reglas ARITMÉTICAS (sin conocimiento del tema).

    Devuelve lista de alertas. Convención:
      '✗' = imposible → la extracción está mal, NO se cita.
      '⚠' = sospechoso → se confirma contra el texto antes de citar.
    Solo reglas verificables por aritmética, para no generar falsos positivos por tema.
    """
    a = []
    v, l, h = _num(valor), _num(lo), _num(hi)
    et = (medida or "").upper().strip()

    if l is not None and h is not None:
        if l > h:
            a.append("✗ IC invertido (%s > %s): la extracción cruzó dos cifras. NO la uses." % (lo, hi))
        elif v is not None and not (l <= v <= h):
            a.append("✗ el estimador (%s) queda FUERA de su propio IC [%s; %s]: casi siempre "
                     "significa que el punto es de un subgrupo y el IC de otro." % (valor, lo, hi))
    elif (l is None) != (h is None):
        a.append("⚠ IC incompleto: se leyó solo un extremo.")
    else:
        a.append("⚠ sin IC95%: no se puede juzgar imprecisión (GRADE).")

    if et in RAZONES:
        if v is not None and v <= 0:
            a.append("✗ un cociente (%s) no puede ser ≤ 0." % et)
        if l is not None and l <= 0 and h is not None and h > 0:
            a.append("⚠ límite inferior ≤ 0 en un cociente: ¿es en realidad una diferencia?")
        # asimetría en escala log: un IC de razón es simétrico en log, no en escala natural
        if v and l and h and v > 0 and l > 0 and h > 0:
            import math
            try:
                if abs(math.log(h / v) - math.log(v / l)) > 0.5:
                    a.append("⚠ IC muy asimétrico en escala log: verifica que estimador e IC "
                             "vengan de la misma fila.")
            except ValueError:
                pass
    if et in DIFERENCIAS and v is not None and abs(v) > 3:
        a.append("⚠ magnitud inusual para %s (%s): ¿es una diferencia de medias en unidades "
                 "brutas y no estandarizada?" % (et, valor))
    return a


def formatear_medida(d):
    """Render canónico de una medida. Único punto de impresión (antes estaba duplicado)."""
    s = ("%s %s" % (d["medida"], d["valor"])) if d.get("medida") else d["valor"]
    if d.get("lo") and d.get("hi"):
        s += " (IC95%% %s a %s)" % (d["lo"], d["hi"])
    return s


def resumen_validacion(medidas):
    """Bloque de texto con el veredicto de validación sobre una lista de medidas."""
    L, malas, dudosas = [], 0, 0
    for i, d in enumerate(medidas, 1):
        for al in d.get("alertas", []):
            (L.append("     %s #%d %s" % (al[0], i, al[2:])) or None)
            if al.startswith("✗"):
                malas += 1
            else:
                dudosas += 1
    if not medidas:
        return []
    if not L:
        return ["", "  ✓ Validación numérica: las %d medidas son internamente consistentes."
                    % len(medidas),
                "    (No garantiza que la ETIQUETA de desenlace sea la correcta — usa el ctx:.)"]
    out = ["", "  ⚠ VALIDACIÓN NUMÉRICA — %d alerta(s) sobre %d medidas:" % (malas + dudosas, len(medidas))]
    out += L
    out.append("  Regla: toda cifra ✗ se DESCARTA (no se cita, se vuelve al texto) · "
               "toda ⚠ se confirma antes de citarla.")
    return out


def extraer_resultados_principales(abstract):
    """Extrae TODAS las medidas de efecto del abstract (RR/OR/HR/MD/SMD/WMD + IC95%).

    Devuelve lista de dicts: {medida, valor, lo, hi, texto, contexto, alertas}.
    El `contexto` son los ~90 caracteres previos, que casi siempre contienen el nombre
    del desenlace — así el evaluador puede asignar cada cifra a su subgrupo.
    """
    txt = abstract or ""
    # Pase 1: medida ETIQUETADA (RR/OR/HR/MD…), admitiendo la abreviatura entre corchetes/paréntesis
    # que algunas revistas intercalan (p. ej. "risk ratio [RR] 0·94 [95% CI 0·86-1·02]").
    pat = re.compile(
        r"\b(WMD|SMD|MD|aRR|aOR|IRR|RR|OR|HR|risk ratio|odds ratio|hazard ratio|"
        r"mean difference|relative risk|Hedges'? ?g|Cohen'? ?s? ?d|g|d)\b"
        r"(?:\s*[\[\(](?:a?RR|a?OR|HR|WMD|SMD|MD)[\]\)])?"
        r"\s*(?:of|was|were|=|:)?\s*"
        r"(-?\s?\d+(?:[.,·]\d+)?)\s*[;,(\[]?\s*"
        r"(?:95\s*%?\s*(?:ci|confidence interval)\s*[:=,]?\s*[\[\(]?\s*"
        r"(-?\s?\d+(?:[.,·]\d+)?)\s*(?:to|,|-|–|—|;)\s*(-?\s?\d+(?:[.,·]\d+)?))?",
        re.I)
    # Pase 2: estimador "pelado" (sin token) seguido inmediatamente de (95% CI a–b) — captura
    # subgrupos escritos como "(0·99 [95% CI 0·91-1·07])". Patrón muy específico → bajo falso positivo.
    pat2 = re.compile(
        r"(?<![\w·.,])(-?\d+(?:[.,·]\d+)?)\s*[\[\(]\s*95\s*%?\s*(?:ci|confidence interval)\s*[:=,]?\s*"
        r"[\[\(]?\s*(-?\s?\d+(?:[.,·]\d+)?)\s*(?:to|,|-|–|—|;)\s*(-?\s?\d+(?:[.,·]\d+)?)",
        re.I)

    def _n(x):
        return (x or "").replace(" ", "").replace("·", ".").replace(",", ".")
    vistos, salida = set(), []

    def _ctx(pos):
        """~90 caracteres previos al match: casi siempre contienen el desenlace."""
        frag = txt[max(0, pos - 90):pos]
        frag = " ".join(frag.split())
        if len(frag) > 86:
            frag = "…" + frag[-85:]
        return frag

    def _add(label, val, lo=None, hi=None, pos=0):
        sig = (_n(val), _n(lo), _n(hi))  # dedup por las CIFRAS, no por la etiqueta
        if sig in vistos:
            return
        vistos.add(sig)
        v = val.replace(" ", "")
        l = lo.replace(" ", "") if lo else None
        h = hi.replace(" ", "") if hi else None
        d = {"medida": label, "valor": v, "lo": l, "hi": h,
             "contexto": _ctx(pos), "alertas": validar_medida(label, v, l, h)}
        d["texto"] = formatear_medida(d)
        salida.append(d)

    for m in pat.finditer(txt):
        crudo = m.group(1)
        # Falso positivo clásico: la conjunción inglesa "or" (y las letras sueltas d/g)
        # casan con las etiquetas OR/D/G. Como estadísticos van SIEMPRE en mayúscula;
        # en minúscula solo se aceptan si traen IC, que es lo que las vuelve inequívocas.
        if crudo.lower() in ("or", "d", "g", "md", "rr", "hr") and crudo != crudo.upper() \
                and not (m.group(3) and m.group(4)):
            continue
        medida = crudo.upper().replace("RISK RATIO", "RR").replace("RELATIVE RISK", "RR")
        medida = medida.replace("ODDS RATIO", "OR").replace("HAZARD RATIO", "HR")
        medida = medida.replace("MEAN DIFFERENCE", "MD")
        medida = re.sub(r"^(HEDGES.? ?G)$", "g", medida)
        medida = re.sub(r"^(COHEN.? ?S? ?D)$", "d", medida)
        _add(medida, m.group(2), m.group(3), m.group(4), m.start())
    for m in pat2.finditer(txt):
        # sin etiqueta: el evaluador la asigna con ayuda del contexto que ahora sí se imprime
        _add(None, m.group(1), m.group(2), m.group(3), m.start())
    return salida[:12]


def validar_texto_libre(s):
    """Valida medidas de efecto pegadas a mano (p. ej. extraídas del TEXTO COMPLETO,
    donde el script no participa). Devuelve (lineas, n_imposibles)."""
    medidas = extraer_resultados_principales(s)
    L = ["\n" + "=" * 78,
         "VALIDACIÓN DE CIFRAS EXTRAÍDAS A MANO",
         "=" * 78]
    if not medidas:
        L.append("No se reconoció ninguna medida de efecto con el formato esperado.")
        L.append("Formato: 'SMD 0.63 (95% CI 0.52 to 0.82)' · 'RR 1.20 (95% CI 0.98-1.47)'")
        L.append("Si la cifra existe pero no se reconoce, NO asumas que está bien: revísala a mano.")
        return L, 0
    malas = 0
    for i, d in enumerate(medidas, 1):
        imposible = any(a.startswith("✗") for a in d["alertas"])
        malas += 1 if imposible else 0
        L.append("  %d. %s%s" % (i, d["texto"], "   ✗ INVÁLIDA" if imposible else "   ✓"))
        for a in d["alertas"]:
            L.append("       %s" % a)
    i2 = re.findall(r"i\s*2?\s*[=:]?\s*(\d{1,3}(?:[.,]\d+)?)\s*%", s.lower())
    if len(i2) > 1:
        L.append("  ⚠ hay %d valores de I² (%s): asigna cada uno a su desenlace."
                 % (len(i2), " · ".join(i2)))
    for v in i2:
        if _num(v) is not None and not (0 <= _num(v) <= 100):
            L.append("  ✗ I²=%s%% está fuera del rango 0–100." % v)
            malas += 1
    L.append("-" * 78)
    if malas:
        L.append("VEREDICTO: %d cifra(s) IMPOSIBLE(S). Vuelve al texto completo y re-extrae." % malas)
        L.append("No publiques ninguna de ellas. Este comando sale con código 1.")
    else:
        L.append("VEREDICTO: internamente consistentes. Ojo: esto NO verifica que la etiqueta de")
        L.append("desenlace sea la correcta — para eso, crúzalas contra el abstract.")
    L.append("=" * 78)
    return L, malas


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
    if len(insumos.get("i2_todos") or []) > 1:
        L.append("      ⚠ hay %d valores de I² (%s): asigna cada uno a su desenlace."
                 % (len(insumos["i2_todos"]), " · ".join(v for v, _ in insumos["i2_todos"])))
    if resultados:
        for i, r in enumerate(resultados, 1):
            marca = "  ✗" if any(a.startswith("✗") for a in r.get("alertas", [])) else ""
            L.append("  %d. %s%s" % (i, r["texto"], marca))
            if r.get("contexto"):
                L.append("     ctx: \"…%s\"" % r["contexto"])
        L += resumen_validacion(resultados)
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
            via = a.get("oa_via")
            otras = len(a.get("oa_locations") or [])
            extra = ""
            if via:
                extra = "  (vía: %s%s)" % (via, "; %d rutas más" % (otras - 1) if otras > 1 else "")
            print("    📄 Texto completo gratis (legal): %s%s" % (a["pdf_url"], extra))
        elif a.get("fulltext_error"):
            print("    ⚠ Unpaywall no respondió (%s) — puede haber acceso abierto igualmente."
                  % a["fulltext_error"])
        elif a.get("doi") and a.get("oa") is False:
            print("    🔒 Sin acceso abierto. Vías legales: biblioteca institucional · "
                  "préstamo interbibliotecario · pedir el PDF al autor.")
    print("\n" + "-" * 78)
    print("Todas estas referencias existen y son verificables (links reales).")
    print("-" * 78 + "\n")


def exportar(arts, total, estrategias, ruta):
    """`estrategias` es [(fuente, cadena)] — una por base consultada."""
    if isinstance(estrategias, str):          # retrocompatibilidad
        estrategias = [("PubMed", estrategias)]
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
        L = ["# Resultados de búsqueda de evidencia\n", "## Estrategias por base\n"]
        for nombre, cadena in estrategias:
            L += ["**%s** (lista para pegar):\n" % nombre, "```\n%s\n```\n" % cadena]
        L += ["**Total:** %d  ·  **Mostrados:** %d\n" % (total, len(arts)),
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
def construir_parser():
    """Construye el ArgumentParser. Separado de main() para poder testearlo sin ejecutar nada."""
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
    p.add_argument("--fuente", default="pubmed", metavar="a,b,c",
                   help="Fuentes separadas por coma: pubmed, europepmc, eric, openalex, "
                        "epistemonikos. Alias: 'ambas' (pubmed+epistemonikos), "
                        "'todas' (pubmed+europepmc+eric+openalex). Def. pubmed.")
    p.add_argument("--sin-preprints", dest="preprints", action="store_false",
                   help="Excluir preprints en Europe PMC (por defecto se incluyen y se marcan).")
    p.set_defaults(preprints=True)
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
    p.add_argument("--fulltext", dest="fulltext", action="store_true",
                   help="(ACTIVO POR DEFECTO, no hace falta pasarlo) Buscar PDF gratis legal vía Unpaywall.")
    p.add_argument("--sin-fulltext", "--no-fulltext", dest="fulltext", action="store_false",
                   help="No consultar Unpaywall (más rápido; igual muestra PubMed/DOI).")
    p.add_argument("--fulltext-plan", dest="fulltext_plan", metavar="PMID|DOI",
                   help="Imprimir la ruta ordenada para conseguir el texto completo, y salir.")
    p.add_argument("--validar-cifras", dest="validar_cifras", metavar='"SMD 0.63 (95% CI ...)"',
                   help="Validar medidas de efecto extraídas a mano (del texto completo) y salir. "
                        "Código de salida 1 si alguna es imposible.")
    p.set_defaults(fulltext=True)
    return p


def main():
    p = construir_parser()
    args = p.parse_args()

    # ---- Validación de cifras extraídas a mano (sin red) ----
    if args.validar_cifras:
        lineas, malas = validar_texto_libre(args.validar_cifras)
        print("\n".join(lineas))
        sys.exit(1 if malas else 0)

    # ---- Plan de texto completo ----
    if args.fulltext_plan:
        ref = args.fulltext_plan.strip()
        pmid = ref
        if not ref.isdigit():
            v = verificar(ref)
            pmid = (v.get("pmid") or "") if v else ""
            if not pmid:
                print("No se pudo resolver '%s' a un PMID." % ref)
                return
        arts = enriquecer_fulltext(esummary([pmid]))
        if not arts:
            print("PMID %s no encontrado." % pmid)
            return
        print(plan_fulltext(arts[0]))
        return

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
    fuentes = normalizar_fuentes(args.fuente)
    resultados, conteos, estrategias = [], [], [("PubMed", query)]
    total = 0
    for f in fuentes:
        try:
            if f == "pubmed":
                print("\nBuscando en PubMed…")
                r = esearch_full(query, retmax=num, sort=args.orden)
                total, ids = r["count"], r["ids"]
                # Seguridad: avisar si PubMed descartó términos en silencio
                alertar_terminos_descartados(r["warnings"])
                if r["translation"]:
                    print("\nAsí interpretó PubMed la consulta (QueryTranslation):\n  %s"
                          % r["translation"])
                if total == 0:
                    print("\nSin resultados en PubMed. Sugerencias: quita --rs/--punto-de-cuidado, "
                          "amplía años, o elimina el bloque más restrictivo.\n")
                else:
                    resultados += esummary(ids)
                conteos.append(("PubMed", len(ids), total, ""))

            elif f == "epistemonikos":
                print("Consultando Epistemonikos…")
                epi, enlace, uso_api = buscar_epistemonikos(bloques, retmax=num)
                if uso_api and epi:
                    resultados += epi
                    print("  (vía API de Epistemonikos)")
                    conteos.append(("Epistemonikos", len(epi), len(epi), ""))
                else:
                    print("  Epistemonikos requiere token de API. Búscalo con un clic aquí:")
                    print("  → %s" % enlace)
                    print("  (Para integrarlo, registra un token y expórtalo como "
                          "EPISTEMONIKOS_TOKEN.)")
                    conteos.append(("Epistemonikos", 0, 0, "sin token: solo enlace"))

            elif f in ("eric", "europepmc", "openalex"):
                etiqueta = {"eric": "ERIC", "europepmc": "Europe PMC", "openalex": "OpenAlex"}[f]
                print("\nBuscando en %s…" % etiqueta)
                if f == "eric":
                    arts, n, cadena, notas = buscar_eric(
                        bloques, retmax=num, desde=args.desde, hasta=args.hasta, rs=args.rs)
                elif f == "europepmc":
                    arts, n, cadena, notas = buscar_europepmc(
                        bloques, retmax=num, desde=args.desde, hasta=args.hasta, rs=args.rs,
                        preprints=args.preprints)
                else:
                    arts, n, cadena, notas = buscar_openalex(
                        bloques, retmax=num, desde=args.desde, hasta=args.hasta, rs=args.rs)
                print("Cadena enviada a %s:\n  %s" % (etiqueta, cadena))
                for nt in notas:
                    print("  Nota: %s" % nt)
                estrategias.append((etiqueta, cadena))
                resultados += arts
                nota_extra = ""
                if f == "europepmc":
                    pre = sum(1 for a in arts if "preprint" in a["fuente"])
                    nota_extra = "(incluye %d preprint%s)" % (pre, "s" if pre != 1 else "") if pre else ""
                if f == "openalex":
                    nota_extra = "⚠ ranking ruidoso: criba a mano"
                conteos.append((etiqueta, len(arts), n, nota_extra))
        except Exception as e:
            # Aislamiento: que una base caiga no puede tumbar la búsqueda entera.
            print("  ⚠ %s no respondió (%s). Se continúa con las demás fuentes." % (f, str(e)[:90]))
            conteos.append((f, 0, 0, "ERROR"))

    resultados, n_dups = deduplicar(resultados)

    if resultados and args.fulltext:
        print("\nBuscando texto completo gratis (legal, vía Unpaywall)…")
        enriquecer_fulltext(resultados)

    if len(fuentes) > 1 or conteos:
        imprimir_cobertura(conteos, n_dups, len(resultados))

    if resultados:
        imprimir_consola(resultados, max(total, len(resultados)), conciso=args.pdc)
        if args.export:
            exportar(resultados, max(total, len(resultados)), estrategias, args.export)


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as e:
        sys.exit("Error de red: %s" % e)
    except KeyboardInterrupt:
        sys.exit("\nInterrumpido.")
