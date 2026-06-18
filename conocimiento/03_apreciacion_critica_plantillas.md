# 03 · Plantillas de apreciación crítica de una RS (preguntas a responder)

> Documento de conocimiento base del agente `busqueda-evidencia`.
> Codifica las preguntas guía de la clase 3 de MBE (secciones 3.1 y 3.3) + la extracción de
> resultados. El agente las responde **en este orden** tras leer el abstract/texto completo y correr
> `--apreciacion <PMID>`.
> Apóyate en [01_revisiones_sistematicas.md](01_revisiones_sistematicas.md) (qué debería hacer la RS)
> y [02_credibilidad_amstar2.md](02_credibilidad_amstar2.md) (AMSTAR 2).

**Reglas de oro al responder:**
- Responder con **evidencia del texto** (citar qué dice el estudio), no de memoria.
- Si algo **no se puede saber con el abstract**, decirlo: "requiere el texto completo".
- **Nunca inventar** cifras, veredictos ni medidas de efecto.
- Las medidas de efecto van con su **IC 95%** siempre que estén disponibles.

---

## Sección 3.1 · La pregunta del estudio

| Dominio | Pregunta guía | Qué responder |
|---|---|---|
| **Tipo de estudio** | ¿Qué diseño es? (RS, ECA, cohorte, otro) | Identificar el diseño. Si es RS, ¿con o sin meta-análisis? ¿incluye ECA, NRSI o ambos? |
| **Adecuación del diseño** | ¿Este diseño responde bien su pregunta PICOT? | ¿El diseño es el apropiado para el tipo de pregunta (terapia/dx/pronóstico)? |
| **Población estudiada** | ¿Coincide con la **P** de su PICOT? | Población incluida vs. la P de interés. Señalar diferencias (evidencia indirecta). |
| **Intervención y comparador** | ¿Coinciden con la **I** y la **C** de su PICOT? | Intervención y comparador reales vs. los buscados. |
| **Desenlace(s)** | ¿Coinciden con la **O**? ¿Cómo los midieron? | Desenlaces primarios/secundarios y su forma de medición. |

---

## Sección · Resultados principales

> **Pregunta:** ¿Cuáles son los resultados más importantes del estudio? **Incluyan medidas de efecto
> si están disponibles (RR, OR, diferencia de medias, IC 95%).**

Qué reportar:
- **Desenlace primario** con su **medida de efecto + IC 95%** (y valor p si está).
- Desenlaces secundarios relevantes con sus medidas de efecto.
- **Nº de estudios** y **nº de participantes** combinados.
- **Dirección y magnitud** del efecto (¿a favor de la intervención o del control? ¿clínicamente
  relevante? ¿el IC cruza el "no efecto" — 1 para RR/OR, 0 para diferencia de medias?).
- **Heterogeneidad** (I²) si hay meta-análisis.
- Si hay tabla **GRADE / Summary of Findings**, reportar la **certeza** por desenlace.

**Cómo leer las medidas de efecto:**
- **RR (riesgo relativo)** y **OR (odds ratio)** — el valor nulo (sin efecto) es **1**. RR/OR < 1 →
  la intervención reduce el evento; > 1 → lo aumenta. Si el **IC 95% cruza 1**, no es estadísticamente
  significativo.
- **Diferencia de medias (MD)** y **diferencia de medias estandarizada (SMD)** — el valor nulo es
  **0**. Si el **IC 95% cruza 0**, no es significativo.
- **HR (hazard ratio)** — análogo a RR para tiempo-a-evento; nulo = 1.

---

## Sección 3.3 · Calidad metodológica y limitaciones

> Esto se integra con la evaluación **AMSTAR 2** (ver doc 02). Cada aspecto mapea a ítems/dominios.

| Aspecto | Pregunta guía | Mapeo AMSTAR 2 / qué responder |
|---|---|---|
| **Riesgo de sesgo** | ¿Identifican alguna fuente de sesgo relevante? | Ítems **9, 12, 13**. ¿Evaluaron el RoB de los estudios incluidos y lo consideraron al interpretar? |
| **Completitud de la búsqueda** | Si es RS: ¿buscaron en varias bases? ¿hay protocolo registrado? | Ítems **4** (≥2 bases, gris, registros) y **2** (protocolo previo/PROSPERO). Ambos **críticos**. |
| **Heterogeneidad** | Si es RS/meta-análisis: ¿los estudios son suficientemente similares para combinarse? | Ítems **11, 14**. ¿I² alto? ¿investigaron y discutieron sus fuentes? |
| **Limitaciones declaradas** | ¿Los autores reconocen limitaciones? ¿es suficiente esa autocrítica? | Discusión/conclusiones (etapa 8). Juzgar si la autocrítica es honesta y completa. |
| **Conflicto de interés** | ¿Se declara financiamiento? ¿podría influir en los resultados? | Ítems **16** (de la RS) y **10** (de los estudios incluidos). |

---

## Cierre · Síntesis de credibilidad y certeza

Tras responder 3.1, resultados y 3.3, cerrar con **dos juicios separados** (ver doc 02 §1):

1. **Credibilidad de la RS (AMSTAR 2):** juzgar los 16 ítems → identificar fallos en los **7
   dominios críticos** → asignar **confianza global** (Alta / Moderada / Baja / **Críticamente baja**)
   de forma razonada. Marcar qué requiere el texto completo.

2. **Certeza en el efecto (GRADE), si se pide o es útil:** riesgo de sesgo, inconsistencia,
   evidencia indirecta, imprecisión, sesgo de publicación → Alta ⊕⊕⊕⊕ / Moderada ⊕⊕⊕◯ /
   Baja ⊕⊕◯◯ / Muy baja ⊕◯◯◯. (Usar `--grade <PMID>` del motor.)

Recordar: una RS **creíble** puede arrojar evidencia de **baja certeza**, y eso es un hallazgo
legítimo, no una contradicción.
