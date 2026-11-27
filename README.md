# busqueda-evidencia · Skill de Claude Code para MBE

Skill de [Claude Code](https://claude.com/claude-code) para **búsqueda eficiente de evidencia
biomédica y análisis crítico** (Medicina Basada en Evidencia). Convierte una pregunta clínica en una
**PICOT**, propone la estrategia, **espera tu aprobación** y busca en **fuentes reales** (PubMed /
Epistemonikos): referencias **verificables, nunca inventadas**. Además hace **apreciación crítica** de
revisiones sistemáticas (**AMSTAR 2**) y evalúa la **certeza GRADE** (tabla *Summary of Findings*).

> A diferencia de un chatbot genérico, **no alucina referencias**: cada cita trae **PMID/DOI** real y
> el acceso a texto completo es **solo legal** (Unpaywall/PMC; nunca Sci-Hub/Anna's Archive).

## Qué hace

- **Buscar** evidencia con una estrategia booleana transparente (PICOT, MeSH, `[tiab]`, truncamiento).
- **Modo punto-de-cuidado** (guías + revisiones sistemáticas) y filtros por tipo de pregunta (Clinical Queries).
- **Verificar** si referencias de una IA existen de verdad (Sí / Parcial / No).
- **Apreciación crítica** de una RS con **AMSTAR 2** (16 ítems, 7 dominios críticos, confianza global).
- **GRADE-asist**: hoja de trabajo con todas las medidas de efecto + IC del abstract y los dominios de certeza.
- **Traductor de sintaxis** entre PubMed / Cochrane / Scopus / LILACS / Epistemonikos.

## Requisitos

- **Python 3** (solo biblioteca estándar — no instala nada).
- Conexión a internet (PubMed E-utilities y Unpaywall, ambas públicas y gratuitas).

## Instalación

Clónalo dentro de la carpeta de skills de Claude Code, con **este nombre exacto** de carpeta
(el `SKILL.md` referencia esa ruta):

```bash
git clone https://github.com/<tu-usuario>/busqueda-evidencia.git \
  ~/.claude/skills/busqueda-evidencia
```

(También sirve a nivel de proyecto en `.claude/skills/busqueda-evidencia/`.)

### Agente (subagente) opcional

El repo incluye también el subagente equivalente en `agents/busqueda-evidencia.md` (misma metodología, pensado
para correr aislado con `Bash` + `Read`). Para instalarlo y mantenerlo **sincronizado** con el repo, enlázalo:

```bash
ln -s ~/.claude/skills/busqueda-evidencia/agents/busqueda-evidencia.md \
  ~/.claude/agents/busqueda-evidencia.md
```

Así, editar el archivo del repo actualiza el agente vivo (y al revés). El `SKILL.md` y el agente comparten la
misma política y flujo.

## Configuración

NCBI y Unpaywall piden un **email de contacto** (no es una API key). Ponlo en tu entorno:

```bash
export NCBI_EMAIL="tu-correo@ejemplo.com"     # recomendado (cortesía de NCBI)
export NCBI_TOOL="busqueda_evidencia_mbe"     # opcional
export EPISTEMONIKOS_TOKEN="..."              # opcional: integra resultados de Epistemonikos
```

Sin `NCBI_EMAIL` el motor usa un placeholder y funciona igual.

## Uso

Dentro de Claude Code, invoca `/busqueda-evidencia` o simplemente pide buscar/criticar evidencia: el
skill guía el flujo (PICOT → aprobación → búsqueda → presentación). También puedes usar el motor directo:

```bash
SK=~/.claude/skills/busqueda-evidencia
python3 $SK/buscar_evidencia.py --mostrar-estrategia          # ver la estrategia, sin buscar
python3 $SK/buscar_evidencia.py --punto-de-cuidado            # guías + RS, top 5
python3 $SK/buscar_evidencia.py --sugerir-mesh "heart attack" # vocabulario MeSH
python3 $SK/buscar_evidencia.py --apreciacion 31623894        # apreciación crítica (AMSTAR 2)
python3 $SK/buscar_evidencia.py --grade 31623894              # hoja GRADE (certeza)
python3 $SK/buscar_evidencia.py --verificar "10.1016/S0140-6736(19)32233-0"
```

## Base de conocimiento (`conocimiento/`)

Documentos que el skill lee para razonar el análisis crítico (no son datos de pacientes ni papers
concretos, sino **metodología**):

| Archivo | Contenido |
|---|---|
| `01_revisiones_sistematicas.md` | Cómo se hace una RS bien hecha (las 8 etapas). |
| `02_credibilidad_amstar2.md` | AMSTAR 2 completo (16 ítems + guía + 7 dominios críticos + confianza global), ROBIS. |
| `03_apreciacion_critica_plantillas.md` | Preguntas de apreciación crítica (la pregunta del estudio, resultados, calidad/limitaciones). |
| `04_grade_certeza_sof.md` | GRADE: tabla SoF, certeza por desenlace, factores que suben/bajan. |
| `05_comparabilidad_estimadores.md` | Familias de estimadores que no se mezclan; conversiones permitidas. |
| `06_sintesis_sin_metaanalisis.md` | Etiquetas MA/SWiM/VC/NARR para síntesis sin metaanálisis. |
| `07_acceso_biblioteca_uc.md` | Texto completo vía Biblioteca UC (Primo, EZproxy). |
| `08_estudios_primarios_medidas_y_errores.md` | RR/OR/HR/IRR por diseño, NNT, confusión, 10 errores estadísticos (Makin 2019). |
| `09_pruebas_diagnosticas_bayes.md` | Se/Sp/VPP/VPN, LR, Bayes pre→post-test, ROC/AUC. |
| `10_gestores_y_pregunta_investigacion.md` | Exportar a Mendeley/EndNote; pregunta→hipótesis→objetivo. |

## Principios

- **Referencias siempre reales y verificables** (PMID/DOI); nunca inventadas.
- **El abstract solo sirve para cribar**: la **respuesta final** y todo veredicto AMSTAR 2/GRADE se confirman
  **entrando al texto completo** de las fuentes clave (si no hay acceso, se dice y queda provisional).
- **Acceso a texto completo solo por vías legales** (Unpaywall/PMC); nunca Sci-Hub/Anna's Archive.
- **AMSTAR 2 y GRADE = juicio transparente**, nunca un veredicto fabricado.
- **Credibilidad (cómo está hecha la RS) ≠ certeza del efecto (GRADE)**: son juicios separados.

## Créditos y licencia

Creado por **Clemente Navech** para el módulo de Medicina Basada en la Evidencia (BPP 2026), con apoyo
de Claude Code. Licencia **MIT** (ver `LICENSE`).

> Apoyo a la decisión clínica con fines educativos; **no sustituye** el juicio profesional ni la
> verificación del médico tratante.
