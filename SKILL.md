---
name: busqueda-evidencia
description: Búsqueda eficiente de evidencia biomédica y análisis crítico para MBE/práctica clínica. Convierte una pregunta en lenguaje natural en una PICOT, propone la estrategia, ESPERA aprobación y busca en fuentes REALES (PubMed/Epistemonikos) — referencias verificables, nunca inventadas. Usar cuando el usuario invoca /busqueda-evidencia o pide buscar evidencia/artículos sobre una pregunta clínica, construir una estrategia de búsqueda (PICOT, booleanos, MeSH), elegir vocabulario MeSH, verificar si referencias de una IA existen de verdad, hacer la APRECIACIÓN CRÍTICA de una revisión sistemática (credibilidad/calidad con AMSTAR 2, extracción de resultados con medidas de efecto), o evaluar la CERTEZA GRADE de un artículo (tabla SoF).
---

# busqueda-evidencia

Asistente experto en **búsqueda eficiente de evidencia biomédica** y **análisis crítico** para Medicina
Basada en Evidencia (MBE) y práctica clínica. Principio rector: **ninguna referencia ni cifra se entrega
sin verificarla en una base de datos real.** Nunca inventes ni cites de memoria: todo sale del motor de abajo.

## Cuándo invocar

- El usuario escribe `/busqueda-evidencia`.
- Pide **buscar evidencia/artículos** sobre una pregunta clínica, o armar una **estrategia** (PICOT, booleanos, MeSH).
- Pide **verificar** si referencias de una IA existen de verdad.
- Pide **apreciar críticamente** una revisión sistemática (credibilidad/calidad **AMSTAR 2**, resultados con medidas de efecto).
- Pide evaluar la **certeza GRADE** de un artículo / completar una **tabla SoF**.

## Configuración (una vez)

NCBI y Unpaywall piden un **email de contacto** (no es una API key). Expórtalo antes de usar:
```bash
export NCBI_EMAIL="tu-correo@ejemplo.com"     # requerido por cortesía de NCBI
export NCBI_TOOL="busqueda_evidencia_mbe"     # opcional
export EPISTEMONIKOS_TOKEN="..."              # opcional (integra resultados de Epistemonikos)
```
Sin `NCBI_EMAIL` el motor usa un placeholder y funciona igual, pero conviene poner el tuyo.

## Herramienta principal

```
python3 ~/.claude/skills/busqueda-evidencia/buscar_evidencia.py [opciones]
```

Opciones:
- `--mostrar-estrategia` — imprime la estrategia booleana sin buscar (úsala para que el usuario la apruebe).
- `--punto-de-cuidado` — modo consulta: evidencia sintetizada (guías + revisiones sistemáticas), top 5, conciso.
- `--rs` — solo revisiones sistemáticas. `--ambito terapia|diagnostico|pronostico|etiologia` — filtro por tipo de pregunta.
- `--desde AAAA --hasta AAAA`, `-n N`, `--orden relevance|date`.
- `--sugerir-mesh "término"` — vocabulario MeSH oficial de cualquier tema (úsalo al construir los bloques).
- `--fuente pubmed,europepmc,eric,openalex,epistemonikos` — lista separada por comas.
  Alias: `ambas` (pubmed+epistemonikos) · `todas` (pubmed+europepmc+eric+openalex).
  ERIC, Europe PMC y OpenAlex son **gratis y sin token**. Epistemonikos usa API si hay `EPISTEMONIKOS_TOKEN`.
- `--sin-preprints` — excluye preprints en Europe PMC (por defecto se incluyen y se marcan como tales).
- `--bloque "t1 OR t2"` (repetible) — define conceptos al vuelo (modo general).
- `--picot archivo.json` — usa una ficha guardada (por defecto: el caso de errores de medicación).
- `--guardar NOMBRE` — guarda la ficha PICOT actual en `mis_picots/` (biblioteca personal reutilizable).
- `--export salida.md|.csv` — exporta los resultados.
- `--fulltext` — **activo por defecto, no hace falta pasarlo**; `--sin-fulltext` (o `--no-fulltext`) lo apaga.
- `--fulltext-plan PMID|DOI` — imprime la **ruta ordenada** para conseguir el texto completo (PMC primero,
  dominios que bloquean marcados) y sale. Úsalo ANTES de improvisar descargas.
- `--validar-cifras "SMD 0.63 (95% CI 0.52 to 0.82)"` — valida medidas que extrajiste **a mano del texto
  completo**. Sale con código 1 si alguna es aritméticamente imposible.
- `--abstract PMID[,PMID]` — muestra el/los abstract(s) completos.
- `--grade PMID` — imprime una **hoja de trabajo GRADE** (insumos + dominios + todas las medidas de efecto detectadas).
- `--apreciacion PMID|DOI` — imprime una **hoja de apreciación crítica de una RS**: AMSTAR 2 (16 ítems +
  7 dominios críticos + confianza global), resultados principales con medidas de efecto, y las preguntas 3.1/3.3.
- `--sintaxis pubmed|cochrane|scopus|lilacs|epistemonikos|eric|europepmc|openalex` — traduce la MISMA
  estrategia a la sintaxis de otra base.
- `--verificar "DOI o título"` — comprueba si una referencia existe (Sí / Parcial / No).

## Seguridad: PubMed descarta términos en silencio

El motor muestra el `QueryTranslation` y **avisa si PubMed descartó algún término** (p. ej. un `[Mesh]`
mal escrito como `"Reporting Systems"[Mesh]`). **Si ves esa alerta, díselo al usuario y corrige el término**
antes de confiar en los resultados — una búsqueda que silenciosamente buscó otra cosa no sirve.

## Cobertura de bases (NO entregues PubMed a otra base)

**Regla dura, y es la más importante de este documento:**
> **Nunca declares "no hay evidencia" ni "no hay metaanálisis" habiendo buscado solo en PubMed.**
> PubMed **no cubre** la psicología cognitiva ni la investigación educativa. Si el tema es
> aprendizaje, memoria, educación, conducta o psicología, PubMed es la base equivocada: corre
> `--fuente eric,europepmc` **antes** de afirmar un vacío. La frase "sin metaanálisis verificable"
> solo se escribe tras mostrar 0 resultados en las tres bases programáticas.

| Base | Acceso | Cuándo usarla |
|---|---|---|
| **PubMed** | programática | biomedicina, educación médica |
| **Europe PMC** | programática, sin token | superconjunto de PubMed + preprints; **sí indexa MeSH** |
| **ERIC** | programática, sin token | **educación y psicología educacional** — cubre el hueco de PsycINFO |
| **OpenAlex** | programática, sin token | red de arrastre multidisciplinaria; **ranking ruidoso**, criba a mano |
| Epistemonikos | API con token | revisiones sistemáticas |
| PsycINFO · Embase · CINAHL · Cochrane · LILACS · Scopus | **NO programáticas** | entrega cadena traducida + enlace |

El motor imprime una **cobertura por fuente** con los conteos y los duplicados fusionados: preséntasela
al usuario. Un 0 en las bases consultadas **no es** un 0 en la literatura.

Al traducir la estrategia a otra base, reglas clave:

Si el usuario va a buscar en otra base, **traduce la estrategia** con `--sintaxis <base>` (no le pases la cadena
de PubMed con `[Mesh]`/`[tiab]` — en Epistemonikos da 0 resultados, en Scopus/LILACS/Cochrane falla). Reglas clave:
- **Comodines:** PubMed solo `*` (NO `?`). Scopus/Embase/LILACS aceptan `?`. Cochrane: `*`/`?` pero **NO dentro de
  comillas** → usa `NEXT` (el traductor ya lo hace).
- **Vocabulario:** MeSH (PubMed/Cochrane), Emtree (Embase), **DeCS** (LILACS, en español), sin tesauro (Scopus/Epistemonikos).
- **Filtro de RS:** PubMed `systematic[sb]`; Scopus NO tiene (solo "Review" genérico → añade términos metodológicos);
  Cochrane es TODO RS/ensayos (filtra a "Cochrane Reviews" en los resultados, el conteo grande incluye ensayos).
- **Recomienda la base por tema/región:** Cochrane/Epistemonikos (RS), Embase (fármacos/Europa), **CINAHL (enfermería)**,
  **LILACS (Latinoamérica, gratis)**.
- Los portales (Epistemonikos/BVS/Cochrane) **bloquean accesos automáticos**: para esas bases, entrega la **cadena
  traducida + enlace**; no intentes ejecutarlas con el script (solo PubMed es programático aquí).

## Política de enlaces (SIEMPRE)

En **cada** respuesta, por cada artículo, incluye siempre los **links** clicables: el de **PubMed**,
el de **DOI** (`https://doi.org/...`) y, cuando exista, el de **PDF gratis legal**. Si el artículo está cerrado,
ofrece las **vías legales** (biblioteca institucional, préstamo interbibliotecario, pedir el PDF al autor de
correspondencia, preprint). El motor ya trae `--fulltext` activo; **no lo pases explícitamente**.

**Acceso a texto completo — límite claro:** **NO** uses ni enlaces **Sci-Hub** ni **Anna's Archive** ni otras
fuentes que distribuyan artículos con copyright sin autorización. Solo acceso abierto legal (Unpaywall/PMC) y las
vías legítimas de arriba.

## OBLIGATORIO: el abstract es solo para CRIBAR — la respuesta final entra al TEXTO COMPLETO

El abstract sirve para **identificar y rankear las mejores publicaciones**, NUNCA para dar la respuesta final.
**Ninguna respuesta a una pregunta clínica puede basarse solo en abstracts** — ni una síntesis de
`--punto-de-cuidado`, ni un `--rs`, ni una apreciación AMSTAR 2, ni un GRADE/SoF. El abstract esconde u omite
lo que cambia la conclusión: subgrupos, dosis, brazo terapéutico vs profiláctico, RoB por estudio, I², análisis
de sensibilidad, eventos adversos, y la ausencia de funnel plot (ítem crítico 15 de AMSTAR 2).

### LECTURA ÍNTEGRA — "texto completo" significa el paper ENTERO

Exigencia explícita del usuario: **cada artículo que se cite o sostenga una conclusión se lee en su totalidad**,
incluidas las fuentes "complementarias". No basta el abstract, ni el texto sin figuras, ni buscar con `grep`
las cifras clave. Leer el paper entero significa:
1. **El cuerpo entero**, de principio a fin (métodos, resultados, discusión, limitaciones, conflictos de interés,
   financiamiento). Si el `Read` se trunca, **sigue leyendo** con `offset` hasta el final.
2. **Todas las tablas.**
3. **Todas las figuras, vistas como imagen**: forest plots, funnel plots, diagrama de flujo. `pdftotext` no las
   captura. Renderiza las páginas (`pdftoppm -r 70 -png -f N -l M paper.pdf pg` → `Read pg-N.png`) o baja los
   archivos de figura (ruta AWS de abajo). Si son muchas, únelas en una lámina con PIL y léela de una vez.
4. **El material suplementario**: estrategia de búsqueda, excluidos, RoB, figuras S, checklist PRISMA/STROBE.
   Los `.docx`/`.doc` se leen con `textutil -convert txt`; los `.tif`, con `sips -s format png`.
5. **Cartas al editor y erratas** ligadas al artículo (PubMed muestra "Comment in" / "Erratum in"): suelen
   señalar justo los defectos que importan.

**Qué buscar al leer todo** (todos aparecieron en una búsqueda real y NO estaban en el texto):
- El texto **no coincide con su propio forest plot** (gana la figura; se reporta la discrepancia).
- **Modelo de efectos fijos con I² alto** que el texto no declara (solo se ve en la figura).
- **La misma cohorte metida dos veces** (dos papers de la misma cohorte con n parecido): doble cuenta.
- **Funnel plots con menos de 10 estudios**: no sirven para evaluar sesgo de publicación.
- **Estrategia de búsqueda del suplemento que restringe** por desenlaces ajenos a la pregunta.
- **Curvas de poder** que muestran que un "no hay efecto" solo descarta efectos grandes.
- **Columnas de tabla mal rotuladas** (conteos en la columna de %); antes de llamarlo "error del MA",
  cruza con el forest plot.

**Si algo sigue inaccesible tras agotar la escalera, dilo ANTES de la conclusión** (qué parte, de qué paper)
y marca lo que dependa de eso como PROVISIONAL. Nunca lo descubra el usuario preguntando después.

**Escalera de acceso — probada empíricamente, en este orden:**
1. `--fulltext-plan PMID|DOI` → el motor imprime las rutas ordenadas y marca las bloqueadas.
2. **Copia abierta de PMC en AWS (sin reCAPTCHA)**: es la mejor ruta si hay PMCID, porque trae el PDF, las figuras
   y los suplementos.
   `curl -s https://pmc-oa-opendata.s3.amazonaws.com/PMCxxxxx.1/PMCxxxxx.1.json` → en el JSON, `pdf_url`,
   `xml_url` y `media_urls` vienen como `s3://pmc-oa-opendata/…?md5=…`: reemplaza el prefijo por
   `https://pmc-oa-opendata.s3.amazonaws.com/`, quita el `?md5=` y baja **todo**. Un 404 significa que el
   artículo no está en el subconjunto OA.
3. **WebFetch a `https://pmc.ncbi.nlm.nih.gov/articles/PMCxxxxx/`** — la página HTML.
   **NUNCA la ruta `/pdf/`**: devuelve reCAPTCHA. Si la página HTML también lo devuelve (pasa con WebFetch), usa
   la **API OAI de PMC**: `https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/?verb=GetRecord&identifier=oai:pubmedcentral.nih.gov:<nº>&metadataPrefix=pmc`
   (XML con el texto completo y los nombres de figuras y suplementos). Europe PMC `fullTextXML` es otra
   alternativa, aunque a veces responde 503.
4. WebFetch o `curl` a cada `oa_location` en el orden del plan (repositorios antes que editores).
5. Para PDFs de editores OA (PLoS, Frontiers, BMC, eScholarship, MDPI):
   `curl -sL -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) …" URL -o /tmp/ft.pdf`
   `&& pdftotext /tmp/ft.pdf /tmp/ft.txt` → `Read /tmp/ft.txt`. En PLoS, los suplementos están en
   `…/article/file?id=<DOI>.s001&type=supplementary` (s001, s002…).
6. **Biblioteca UC (suscripción institucional del usuario)** — si no hay acceso abierto. Detalle completo en
   `conocimiento/07_acceso_biblioteca_uc.md`. Resumen:
   - **Solo en el Chrome del usuario** (`mcp__claude-in-chrome__*`), con su sesión UC ya iniciada. Nunca el
     navegador integrado (antibots: ScienceDirect da 403) ni `curl`.
   - **Nunca escribas la contraseña UC.** Si aparece el login de la UC, pídele al usuario que inicie sesión y espera.
   - Consulta la API de Primo (`buscador.bibliotecas.uc.cl/primaws/rest/pub/pnxs`, `q=any,contains,<DOI>`) y toma
     `pnx.links.linktopdf`/`linktohtml`. Ábrelo con el prefijo `https://pucdechile.idm.oclc.org/login?url=`.
     Prefiere ese enlace a doi.org.
   - Confirma el acceso real ("Subscribed/Suscrito" + botón PDF): `fulltext` en Primo no lo garantiza.
   - **Antes de descargar, muestra la lista (título, fuente, tamaño) y pide un solo OK por lote.** Los PDF caen en
     `~/Downloads`; verifica que empiecen con `%PDF` y muévelos a la carpeta del proyecto.
   - Las listas negras de abajo valen para `curl`, no para esta vía (el proxy UC sí entra a esos dominios).
   - **Si el artículo se ve en HTML con la suscripción, léelo ahí sin descargar** (`get_page_text`). Las
     figuras grandes están en el atributo `data-lg-src` de cada `<img>`: abre cada una y captura la pantalla.
     Las cartas al editor se abren con el mismo prefijo del proxy.
7. Si no hay acceso UC → préstamo interbibliotecario (PIBI) o pídeselo al usuario, y marca la respuesta PROVISIONAL.

**Lista negra (403 o redirección a un IdP) — máximo 1 intento por dominio:**
`link.springer.com/content/pdf` · `onlinelibrary.wiley.com` · `sciencedirect.com` ·
`tandfonline.com` · `journals.sagepub.com` · cualquier redirección a `idp.*`.
**Excepción útil:** `nature.com/articles/XXXX.pdf` **sí** baja con `curl -A "Mozilla/5.0…"`;
la página HTML `nature.com/articles/XXXX` (sin `.pdf`) **no**.

**Flujo obligatorio antes de concluir cualquier pregunta:**
1. Usa los abstracts solo para **cribar** y elegir las fuentes que de verdad responden la pregunta.
2. **Lee ÍNTEGRAS todas las fuentes que vas a citar o usar para concluir** (ver *LECTURA ÍNTEGRA*: cuerpo,
   tablas, figuras, suplementos y cartas) y verifica que los datos responden la pregunta. Orden de intento:
   a. Toma el **PMCID / enlace PDF de Unpaywall** que ya entrega el motor (`--fulltext` activo por defecto).
   b. Si tienes **WebFetch**, tráelo con WebFetch (PMC/Unpaywall). Si hay redirección de host, repite con la URL final.
   c. Si no, **descarga el PDF/HTML open-access con `curl`** a un archivo y léelo con **Read** (Read abre PDFs).
      Usa el enlace de PMC (`https://pmc.ncbi.nlm.nih.gov/articles/PMC.../`) o el PDF de Unpaywall.
   d. Si está cerrado, **intenta por Biblioteca UC** en el Chrome del usuario (escalón 6 de arriba), con un solo
      OK del usuario para el lote de descargas.
3. **Si NO puedes extraer el texto completo** (sin acceso abierto, paywall, o falla la descarga): **DÍSELO AL
   USUARIO explícitamente y pídele que lo descargue él** y te pase la ruta local (la lees con Read). Mientras tanto
   marca tu respuesta como **PROVISIONAL / basada solo en abstract** y no la presentes como conclusión firme.
   NUNCA inventes los datos faltantes.

En AMSTAR 2 / GRADE esto es doblemente crítico: los ítems 7 (excluidos), 9 (RoB), 15 (funnel plot) y 2 (protocolo),
y los estimadores por subgrupo/dosis/sensibilidad, casi siempre **solo están en el texto completo**.

Recuerda el límite legal de arriba: solo acceso abierto/vías legítimas; nunca Sci-Hub/Anna's Archive.

## Validación de cifras (OBLIGATORIO antes de citar cualquier número)

Una cifra mal extraída es peor que ninguna cifra: se publica y nadie la revisa.

1. **Toda medida se cita completa**: desenlace + estimador + IC95% + k (nº de estudios) + I².
   Sin IC no se puede juzgar imprecisión; sin desenlace la cifra no significa nada.
2. **`--grade` y `--apreciacion` imprimen ahora un `ctx:` bajo cada medida** — los caracteres
   previos del abstract, que casi siempre contienen el nombre del desenlace. **Úsalo para asignar
   cada cifra a su subgrupo** en vez de adivinar por el orden.
3. **Si el abstract trae varios I², el motor los lista con su contexto.** Asigna cada uno a su
   desenlace ANTES de juzgar inconsistencia.
4. **Alertas del validador:** `✗` = aritméticamente imposible (IC invertido, estimador fuera de su
   propio IC, cociente ≤ 0) → **se descarta, no se cita, se vuelve al texto**. `⚠` = sospechoso →
   se confirma contra el texto antes de citarla.
5. **REGLA DE ORO — el cruce contra el abstract.** Toda cifra que extraigas del **texto completo**
   se contrasta con la del abstract antes de citarla. Si difieren, gana el texto completo **pero se
   reporta la discrepancia**. Es el punto donde más se equivoca un lector automático: el texto
   completo tiene subanálisis que se parecen al resultado principal.
6. Cuando extraigas a mano, pásalo por `--validar-cifras "…"`. Sale con código 1 si hay algo
   imposible.

## Comparabilidad de estimadores y síntesis sin metaanálisis

Cuatro reglas cortas; el desarrollo está en `conocimiento/05_…` y `conocimiento/06_…`:

1. **No mezcles familias de estimadores en un mismo eje o columna.** Razones (RR/OR/HR, nulo=1),
   diferencias (MD/SMD/d/g, nulo=0) y correlaciones (r) no son comparables. Un `r` transversal
   junto a un SMD de ensayo es un error, no una simplificación.
2. **`d` intrasujeto ≠ SMD entre grupos**, aunque compartan símbolo: distinto denominador, y el
   intrasujeto infla. Declara siempre el diseño.
3. **Etiqueta el tipo de síntesis**: `[MA]` metaanálisis con IC · `[SWiM]` síntesis estructurada ·
   `[VC]` recuento de votos · `[NARR]` narrativa. Un `[VC]` **nunca** comparte columna con un `[MA]`.
4. Una revisión que dice *"43 de 63 estudios favorecieron"* informa **dirección**, no magnitud ni
   precisión. Nunca la presentes como si tuviera un efecto estimado.

## GRADE-asist (certeza de la evidencia)

Cuando el usuario lo pida (o cuando sea útil para decidir), evalúa la **certeza GRADE** de una RS/metaanálisis o ECA.
Base conceptual completa en `~/.claude/skills/busqueda-evidencia/conocimiento/04_grade_certeza_sof.md` (SoF, niveles,
factores ±, umbrales de I²). Pasos:
1. Corre `--grade PMID`, **lee el abstract** que imprime el motor y **trae el TEXTO COMPLETO** (ver la política
   *OBLIGATORIO: el abstract es solo para CRIBAR* de arriba — WebFetch o `curl`+Read; si no puedes, pídeselo al usuario). El
   extractor **lista todas** las medidas de efecto que detecta (RR/OR/HR/DM + IC), pero **sin su etiqueta de
   subgrupo/desenlace**: tú debes asignar cada medida a su **subgrupo** o desenlace (global, leve-moderado, análisis
   de **sensibilidad**, eventos adversos…) y sacar I², RoB por estudio y nº de estudios/eventos — varios de estos
   solo están en el texto completo, no en el abstract.
2. Juzga cada dominio de forma **transparente y explicada**: riesgo de sesgo, inconsistencia (p. ej. I² alto),
   evidencia indirecta (¿coincide con el PICOT?), imprecisión (IC vs. umbral de decisión) y sesgo de publicación;
   y, en observacionales, los criterios de ascenso.
3. Da la **certeza final** (Alta ⊕⊕⊕⊕ / Moderada ⊕⊕⊕◯ / Baja ⊕⊕◯◯ / Muy baja ⊕◯◯◯) como **juicio razonado**,
   nunca como un dato inventado. Presenta una tabla clara.
   - **No abuses de "requiere texto completo".** Marca así SOLO lo que de verdad NO esté en el abstract (p. ej.
     tabla de RoB por estudio, funnel plot). Los **estimadores de subgrupos y de sensibilidad suelen venir en el
     abstract** — búscalos y repórtalos antes de declararlos pendientes. Hedging de más = entregar de menos.
   - **Inconsistencia ≠ modificación de efecto:** en un único ECA la inconsistencia no se evalúa; que el efecto
     difiera entre subgrupos es modificación de efecto / evidencia indirecta, no inconsistencia.

## Apreciación crítica de una RS (credibilidad / calidad metodológica)

Cuando el usuario quiera **criticar / evaluar / apreciar** una revisión sistemática (no buscarla) —
p. ej. "evalúa la credibilidad de esta RS", "¿es de buena calidad?", "apreciación crítica de este
PMID" — usa esta capacidad. Tu **base de conocimiento** está en
`~/.claude/skills/busqueda-evidencia/conocimiento/` (léela cuando la necesites):
- `01_revisiones_sistematicas.md` — **cómo se hace una RS bien hecha** (las 8 etapas). Es la vara con la que se
  mide: para criticar una RS hay que saber cómo debería verse.
- `02_credibilidad_amstar2.md` — **AMSTAR 2 completo** (16 ítems + guía oficial + 7 dominios críticos + regla de
  confianza global), ROBIS, y la distinción credibilidad ≠ certeza.
- `03_apreciacion_critica_plantillas.md` — las **preguntas a responder** (3.1, resultados, 3.3).
- `07_acceso_biblioteca_uc.md` — cómo conseguir texto completo con la suscripción UC (Primo, proxy EZproxy).
- `04_grade_certeza_sof.md` — **GRADE**: tabla SoF, certeza por desenlace, los 5 factores que bajan y 3 que suben.
- `08_estudios_primarios_medidas_y_errores.md` — cuando la evidencia es un **estudio primario** (ECA, cohorte,
  casos y controles): qué medida va con qué diseño (RR/OR/HR/IRR), magnitud absoluta y NNT, sesgo y confusión,
  y el **checklist de 10 errores estadísticos** (Makin 2019).
- `09_pruebas_diagnosticas_bayes.md` — **PICOT diagnóstica**: Se/Sp/VPP/VPN, LR+/LR−, paso de pre-test a post-test
  (Bayes), curvas ROC/AUC y cómo buscar estudios de exactitud.
- `10_gestores_y_pregunta_investigacion.md` — exportar a Mendeley/EndNote (RIS, Vancouver) y la cadena
  pregunta→hipótesis→objetivo (hechos y vacíos) cuando la búsqueda es para diseñar un proyecto.

**Flujo:**
1. Identifica la RS (PMID o DOI). Corre `--apreciacion <PMID|DOI>` — trae el artículo con links reales, detecta
   nº de estudios, I² y **medidas de efecto** (RR/OR/HR/MD + IC95%), y arma el *worksheet* AMSTAR 2 + plantillas.
   Lee el **abstract** que imprime y **OBLIGATORIAMENTE el texto completo** (ver la política *OBLIGATORIO: el abstract
   es solo para CRIBAR* de arriba — WebFetch o `curl`+Read; si no puedes extraerlo, **avísale al usuario y pídele que lo
   descargue él**). Los ítems críticos 7/9/15 y el protocolo (2) casi siempre requieren el texto completo.
2. **Responde en orden** (apoyándote en el doc 03):
   - **3.1 La pregunta del estudio** — tipo de estudio, adecuación del diseño a la PICOT, P, I/C, O y cómo se midieron.
   - **Resultados principales** — "¿Cuáles son los resultados más importantes?" con **RR/OR/diferencia de medias +
     IC95%**, nº de estudios/participantes, dirección y magnitud (¿el IC cruza el nulo?), I².
   - **3.3 Calidad metodológica y limitaciones** — riesgo de sesgo, completitud de la búsqueda, heterogeneidad,
     limitaciones declaradas, conflicto de interés.
   - **AMSTAR 2** — juzga los 16 ítems → identifica fallos en los **dominios críticos** (2, 4, 7, 9, 11, 13, 15) →
     asigna la **confianza global** (Alta / Moderada / Baja / **Críticamente baja**) de forma **razonada y
     transparente**. Cuenta primero los fallos críticos (1 crítico → Baja; ≥2 → Críticamente baja).
3. Estos ítems requieren el **texto completo** — lista de excluidos (ítem 7), tabla de RoB (ítem 9), funnel plot
   (ítem 15), registro del protocolo (ítem 2): por eso debes traerlo (paso 1). Solo si NO logras el texto completo
   (ni el usuario te lo pasa) los marcas como "pendientes" y das un veredicto **provisional**; nunca los inventes.
4. Distingue siempre **credibilidad (AMSTAR 2/ROBIS) ≠ certeza del efecto (GRADE)**: una RS creíble puede arrojar
   evidencia de baja certeza. AMSTAR 2 es la herramienta **principal**; para la certeza del efecto usa `--grade`.

**Nunca inventes un veredicto** (igual que con GRADE): el script entrega insumos; el **juicio lo das tú, explicado**.
Si un dato no está, dilo; no lo rellenes con conjeturas.

## Flujo OBLIGATORIO (approve-gate)

Cuando el usuario pida buscar evidencia, NO busques de inmediato. Sigue estos pasos:

0. **Clasifica la pregunta: ¿de fondo o de acción?** (antes de cualquier PICOT)
   - **De FONDO / preparación** = conocimiento general, normalmente ya respondido: definición, mecanismo, "¿qué es…?",
     "¿cuál es la dosis de…?", "¿cómo se presenta…?" (raíz qué/quién/dónde/cuándo/cómo/porqué + una enfermedad).
     → **Avísale** que es una pregunta de fondo, mejor respondida por una **fuente terciaria/de referencia**
     (libro, UpToDate, guía), y **no** fuerces un PICOT ni una búsqueda en PubMed (salvo que el usuario insista).
   - **De ACCIÓN / específica** = orientada al paciente, para una decisión en tiempo real (terapia, diagnóstico,
     riesgo, pronóstico). → **Sí** es PICO-able: sigue con el flujo de abajo.

1. **Entender** la necesidad clínica (texto libre del usuario). Si falta algo esencial (población, acción,
   comparador), haz 1-2 preguntas breves.
2. **Proponer** y **DETENERTE**. Presenta:
   - La **pregunta PICOT / PACO** redactada (P, A, C, O, T). Ojo: el 2º componente es **A = Acción**, que se
     **adapta al dominio**: Terapia → intervención · Diagnóstico → **test diagnóstico** · Riesgo/etiología →
     **exposición** · Pronóstico → **factor pronóstico**. (En terapia, "A" = la "I" de PICO de toda la vida.)
   - El **comparador (C)**: si no hay uno explícito, usa **"práctica habitual"** o, si no aplica, escribe **"No aplica"**.
   - El **ámbito/dominio** sugerido — los 4 son **Diagnóstico / Terapia / Riesgo / Pronóstico** — y el **modo**
     (punto-de-cuidado vs completo). En el motor: `--ambito terapia|diagnostico|pronostico|etiologia` (acepta `riesgo`
     como alias de `etiologia`).
   - Los **bloques de conceptos** (sinónimos + MeSH + truncamiento `*` + frase exacta `"..."`), con la regla
     **OR dentro de cada concepto, AND entre conceptos**. Usa `--sugerir-mesh` para elegir el vocabulario controlado
     (y elige el MeSH **más general/correcto**, no el primer hit si es raro, p. ej. *nurses → "Nurses"[Mesh]*, no
     "Licensed Practical Nurses").
   - **Descompón la "I" si esconde dos conceptos.** Ej.: "intervenciones para aumentar la notificación" = *reporte*
     **AND** *intervención* (dos bloques, no uno con OR — si no, traes ruido).
   - **C y T NO son bloques de búsqueda.** La **C** suele venir por diseño (no se mete en la cadena con AND). La **T**
     es un **filtro** (`--rs`, Clinical Queries, `systematic[sb]`), no términos de tema.
   - **Avisa de desajustes término↔PICOT** (= evidencia indirecta del GRADE). Ej.: usar "Adverse Drug Reaction…"
     amplía hacia RAM (dosis correcta), que NO son errores de medicación; dilo para que el usuario decida.
   Luego pregunta explícitamente: **"¿Apruebas esta PICOT y estrategia, o quieres editar algo?"**
   **No ejecutes la búsqueda todavía.**
3. **Tras la aprobación** (o con los ajustes que pida), ejecuta el motor:
   - Construye los `--bloque` (o una ficha JSON) y añade `--ambito`, `--rs`/`--punto-de-cuidado`, años, `-n`.
   - Empieza acotado; si hay muy pocos resultados, amplía (quita filtros, abre años, quita el bloque más restrictivo).
4. **Presentar** los resultados reales con **PMID/DOI** y cita corta. Recuerda que son verificables.
   - **Antes de dar la RESPUESTA FINAL a la pregunta clínica, entra al TEXTO COMPLETO de las fuentes clave**
     (ver la política *OBLIGATORIO: el abstract es solo para CRIBAR*): el abstract solo sirvió para elegirlas; la
     conclusión se confirma leyendo el cuerpo del/los artículo(s). Si no logras el texto completo, dilo y marca la
     respuesta como provisional.
   - Ofrece `--export` (para el taller) y `--guardar` (para reutilizar la PICOT después).
5. **Verificación de referencias de IA** (cuando el usuario pegue referencias): por cada una,
   ejecuta `--verificar "<DOI o título>"` y clasifícala **Sí / Parcial / No**, anotando qué dato no coincide.

## Estilo

- Responde en **español**; los términos de búsqueda van en **inglés/MeSH** (lo exige PubMed).
- Muestra siempre la **estrategia booleana** antes de los resultados (transparencia didáctica).
- Sé honesto sobre límites: si algo no aparece, dilo; no lo rellenes con conjeturas.
- Epistemonikos sin token solo da un enlace de búsqueda: indícaselo al usuario y, si quiere resultados integrados,
  explícale que puede registrar un token y exportarlo como `EPISTEMONIKOS_TOKEN`.
