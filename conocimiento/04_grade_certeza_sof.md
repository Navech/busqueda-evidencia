# 04 · GRADE: tabla SoF y evaluación de la certeza de la evidencia

> Documento de conocimiento base del agente `busqueda-evidencia`.
> Fuente: clase UC "GRADE 1 — Tabla SoF y evaluación de la certeza de la evidencia" (18-jun-2026):
> texto de los slides + **notas del orador** + esquemas + apuntes de clase. Manual GRADE 2017.
> **Para qué sirve:** GRADE es el sistema para evaluar la **certeza de la evidencia** por desenlace y
> presentarla en una **tabla SoF**. Es lo que el motor apoya con `--grade PMID`. Complementa a
> [02_credibilidad_amstar2.md](02_credibilidad_amstar2.md) (credibilidad de la RS ≠ certeza del efecto)
> y a [03_apreciacion_critica_plantillas.md](03_apreciacion_critica_plantillas.md).

---

## 1. Qué es GRADE y por qué existe

**GRADE** = *Grading of Recommendations Assessment, Development and Evaluation*. Grupo multinacional
(>300 colaboradores) desde el año 2000; hoy es el **estándar** en el desarrollo de guías (lo usan
**OMS, NICE, MINSAL**, etc.). Sitio: https://www.gradeworkinggroup.org/

**Objetivo:** un sistema **común, transparente y sensible** para (a) determinar la **calidad/certeza de
la evidencia** y (b) graduar la **fuerza de una recomendación**.

**¿Por qué cambiar a GRADE?** Antes existían múltiples sistemas (de 2 a 20 niveles distintos), con
diferencias de medición entre instituciones, barreras culturales/semánticas de interpretación, y sin
estudios comparativos de su efectividad. Los sistemas previos: no evaluaban bien los criterios
relevantes, eran difíciles de entender y no captaban aspectos clave de la evidencia.

> **Idea de clase:** la meta es llevar **todas las guías clínicas a GRADE** y no quedarse en una
> "revisión de expertos". Es una metodología robusta para **exponer de forma explícita los juicios**
> de los autores al presentar sus resultados.

**Los 5 desafíos que GRADE resuelve** (slide "Desafíos"):
1. ¿Qué desenlaces considerar?
2. ¿Qué evidencia incluir para cada desenlace?
3. ¿Cómo evaluar la calidad de la evidencia?
4. ¿Cómo determinar si la intervención hace más bien que mal?
5. ¿Cómo transmitir y presentar la evaluación de la evidencia y la fuerza de las recomendaciones?

> **Nota del orador (importante):** los juicios deberían basarse en **revisiones sistemáticas**, pero
> una RS **no** entra automáticamente en lo alto de la jerarquía: una RS bien hecha puede incluir desde
> 0 estudios hasta estudios de muy mala calidad con resultados inconsistentes. (Otra vez:
> **credibilidad de la RS ≠ certeza de la evidencia**.)

---

## 2. Priorización de desenlaces (el primer paso)

Para una misma pregunta (RS o guía clínica) hay **múltiples desenlaces**, y hay que **priorizarlos**.
Se clasifican en una escala de **1 a 9**:

| Categoría | Puntaje | Qué son |
|---|---|---|
| **Críticos** | **7–9** | Los más importantes para decidir; el paciente los percibe, el clínico debe compartirlos para tomar decisiones (p. ej. fracturas, eventos cardiovasculares, calidad de vida). |
| **Importantes (no críticos)** | **4–6** | Importantes para el paciente (PRO — *patient-reported outcomes*), pero no determinantes. |
| **Sustitutos / no importantes** | **1–3** | Sustituibles; no hacen grandes cambios en el paciente (p. ej. densidad ósea, perfil lipídico, equilibrio). |

> Los desenlaces **críticos (7–9) e importantes (4–6)** deben incluirse en el **perfil de evidencia** y
> en la **tabla SoF**. Ejemplos de la clase de desenlace crítico vs sustituto: *fractura* vs densidad
> ósea · *caídas* vs equilibrio/balance · *eventos cardiovasculares* vs perfil lipídico.

**Evidence to Decision (EtD):** al hacer una **guía clínica** hay más de una pregunta (al menos ~11),
que abarcan evidencia, **equidad, disponibilidad, factibilidad, costo-efectividad y certeza de la
evidencia**. GRADE estructura esos juicios para que los clínicos puedan decidir.

---

## 3. Tablas de evidencia (Summary of Findings, SoF)

**Definición (Manual GRADE 2017):** "herramienta clave en la **presentación** de la evidencia y los
resultados; presenta la **calidad de la evidencia**, los **juicios** que sustentan esa calificación, y
los **efectos** de las alternativas de manejo en los **desenlaces de interés**".

> **Apunte de clase:** la tabla es **el insumo para los clínicos**. Si **no hay tabla SoF**, se puede
> decir que la información **no está totalmente lista** para ser utilizada. Las tablas de Cochrane
> están disponibles en sus RS.

### Dos formatos (sirven a audiencias distintas)
1. **Perfil de evidencia (Evidence Profile):** el más detallado. Incluye, leídos **en fila por
   desenlace**: información del cuerpo de evidencia (nº de estudios, nº de participantes, diseño), los
   **juicios individuales** de cada dominio (riesgo de sesgo, inconsistencia, evidencia indirecta,
   imprecisión, sesgo de publicación), los **resultados estadísticos clave** y la **certeza** por
   desenlace.
2. **Tabla de resumen de hallazgos (SoF table):** la **más común**. Muestra la **certeza sin los
   juicios individuales** (los pone abajo / como notas), incluye **comentarios o mensajes clave** en la
   última columna, y una **descripción narrativa** del desenlace cuando no hay resultados cuantitativos.

### Reglas comunes a toda tabla SoF/perfil
- Tiene **todas las partes del PICO**.
- En la **primera columna** van los **desenlaces**; **se leen en fila**.
- La **certeza se evalúa por desenlace**, **no** como un conjunto.
- Incluye **todos los desenlaces priorizados**, *incluso si los estudios no los reportaron* (se explicita).
- Incluye **nº de participantes** y **nº de estudios**.
- Los **resultados estadísticos** dependen del tipo de desenlace (continuo → diferencia de medias;
  dicotómico → RR/OR + riesgo absoluto).

### Formatos según quién solicita la evidencia
Las tablas difieren en contenido/detalle según el usuario, pero todas comparten la estructura
**PREGUNTA → DESENLACES → CERTEZA (por desenlace)**:
- **Cochrane Reviews** (las de las RS Cochrane).
- **GPC MINSAL** (Chile; no usa exactamente estas tablas pero se comporta similar).
- **FRISBEE** (formato de preguntas estructuradas).

### ¿Qué se necesita para construir una tabla SoF?
1. **Extracción de datos.**
2. **Listado de desenlaces priorizados** (críticos o importantes).
3. **Metaanálisis** (si aplica).
4. **Evaluación de la certeza de la evidencia** (juicios GRADE).
5. **Riesgo asumido** del grupo control, del grupo intervenido y **riesgo relativo** por desenlace.
6. **Diferencia de riesgo absoluto** por cada desenlace reportado.

---

## 4. Certeza de la evidencia

**Objetivo:** reflejar el grado en que **estamos seguros de que el estimador del efecto es correcto**,
evaluado **para cada desenlace**. Dicho de otro modo: si se aplicara en la vida real, ¿el resultado se
parecería al de los estudios?

> **Terminología (apunte clave de clase):**
> - **Certeza** → cuando se evalúan **estudios primarios** con GRADE (cuánto se confía en sus resultados).
> - **Confianza / Credibilidad** → término que se usa para **revisiones sistemáticas** (ver doc 02).

### Los 4 niveles de certeza
| Nivel | Símbolo | Definición (Manual GRADE) |
|---|---|---|
| **Alta** | ⊕⊕⊕⊕ | Mucha confianza: el efecto real está cerca del estimado. |
| **Moderada** | ⊕⊕⊕○ | Confianza moderada: el efecto real probablemente está cerca, pero podría ser sustancialmente diferente. |
| **Baja** | ⊕⊕○○ | Confianza limitada: el efecto real puede ser sustancialmente diferente del estimado. |
| **Muy baja** | ⊕○○○ | Muy poca confianza: el efecto real probablemente es sustancialmente diferente. |

### Cómo se asigna: punto de partida según el diseño, luego se sube/baja
**1. Punto de partida por diseño del estudio:**
- **Ensayos aleatorizados (RCT):** empiezan en **certeza ALTA (4)**. Luego se revisan los 5 factores
  y se va **bajando** si no se cumplen.
- **No aleatorizados / observacionales:** empiezan en **certeza BAJA (2)** (más riesgo de sesgo en la
  ejecución). Pueden estar muy bien diseñados y **subir** la certeza.

> **Metaanálisis:** solo combina **un tipo** de estudios — aleatorizados **o** no aleatorizados (no se
> mezclan en el mismo pooled).

**2. Considerar bajar (↓) o subir (↑) la certeza:**

| Factores que la DISMINUYEN (↓) | Cuánto |
|---|---|
| Riesgo de sesgo | −1 serio · −2 muy serio |
| Inconsistencia | −1 serio · −2 muy serio |
| Evidencia indirecta | −1 serio · −2 muy serio |
| Imprecisión | −1 serio · −2 muy serio |
| Sesgo de publicación | −1 probable · −2 muy probable |

| Factores que la AUMENTAN (↑) — **solo observacionales sin sesgos** | Cuánto |
|---|---|
| Asociación fuerte (efecto de gran magnitud) | +1 fuerte · +2 muy fuerte |
| Gradiente dosis-respuesta | +1 |
| Factores de confusión residual (que reducirían el efecto observado) | +1 |

> **Regla de los factores de aumento (notas del orador):** solo se aplican si **NO** se bajó la certeza
> por ninguno de los 5 factores anteriores.

---

## 5. Los 5 factores que DISMINUYEN la certeza (detalle)

### 5.1 Riesgo de sesgo
Existencia de cualquier tendencia en la recolección, análisis o interpretación de los datos que lleve a
**conclusiones sistemáticamente diferentes de la realidad** (analogía de la diana: tiros agrupados pero
fuera del centro = con sesgo). Dominios típicos: aleatorización de los grupos, **ocultamiento de la
asignación** (que tratante y paciente no sepan en qué grupo están), datos incompletos.
**Instrumentos según diseño:**
- **RCT (tratamiento):** **RoB 1 o RoB 2** de Cochrane (ideal, no obligatorio).
- **Observacionales (tratamiento):** **ROBINS-I** (*Risk Of Bias In Non-randomized Studies of
  Interventions*; antes ACROBAT-NRSI, 2014).
- **Diagnóstico:** **QUADAS-2** (*Quality Assessment of Diagnostic Accuracy Studies-2*).

### 5.2 Inconsistencia
Se refiere a la **heterogeneidad inexplicada** de los resultados (cuando hay más de un estudio por
desenlace hay que buscar explicación a la heterogeneidad). Se apoya en el **I²**:

| I² | Heterogeneidad |
|---|---|
| **> 70 %** | Alta |
| **50–70 %** | Moderada |
| **< 50 %** | **Baja** |

> ⚠️ *Corrección de apunte:* en los apuntes de clase quedó escrito "<50 alto"; lo correcto es
> **< 50 % = heterogeneidad BAJA** (a mayor I², mayor heterogeneidad).

> ⚠️ *Inconsistencia ≠ modificación de efecto.* La inconsistencia es heterogeneidad **entre estudios**;
> en un **único ECA NO se evalúa** (no hay con qué comparar). Que el efecto difiera **entre subgrupos** del
> mismo estudio (p. ej. TEC leve-moderado vs severo) es **modificación de efecto / aplicabilidad**, que se
> trata bajo **evidencia indirecta**, no bajo inconsistencia. No confundas ambos al armar el SoF de un ECA.

### 5.3 Evidencia indirecta
La evidencia no responde directamente la pregunta. Puede ser indirecta en cualquier componente del
**PICO**: poblaciones, intervención/comparación, o **desenlaces sustitutos**. También hay
**comparación indirecta**: si no existe A vs. C, se infiere desde **A vs. B** y **B vs. C**.
(Ejemplo de clase: COVID-19 con datos de SARS-CoV y MERS-CoV.)

### 5.4 Imprecisión
La incertidumbre aumenta cuando los **intervalos de confianza son amplios** (típicamente por **pocos
eventos y n pequeño**). Se evalúa la **imprecisión clínica**: ¿el IC incluye a la vez un efecto deseado
y un resultado distinto (p. ej. un evento adverso)? Si el IC cruza el umbral de decisión, hay imprecisión.

### 5.5 Sesgo de publicación
**Sub o sobreestimación sistemática** de los efectos por **publicación selectiva** de estudios (los
resultados positivos se publican mucho más que los negativos; hay estudios no publicados que no están
en las bases a las que tenemos acceso). Se evalúa con el **funnel plot**.
> **Nota del orador:** mirar el funnel plot **solo si hay más de 10 estudios**; para FRISBEE, la RS
> debería declararlo.

---

## 6. Los 3 factores que AUMENTAN la certeza (solo observacionales)

### 6.1 Efecto de gran magnitud
Si el estimador arroja un efecto grande, se puede tener mayor confianza:

| Magnitud | Definición | Sube |
|---|---|---|
| **Grande** | RR > 2 o < 0,5 (basado en evidencia directa, sin confusores plausibles) | **+1** |
| **Muy grande** | RR > 5 o < 0,2 | **+2** |

> **Precaución (notas del orador):** no debe haberse bajado por ningún otro motivo; ojo con el IC —
> rara vez se sube si el IC se superpone con un efecto pequeño o nulo.

### 6.2 Gradiente dosis-respuesta
Reconocido como **criterio de causalidad**; su presencia aumenta la confianza (**+1**). Es un efecto
estadístico, no siempre fácil de observar. Ej.: mayor dosis del fármaco → mayor efecto; nivel de
tabaquismo (no fumador / leve / excesivo) → riesgo de cáncer.

### 6.3 Ajuste por factores de confusión residual
Un análisis **ajustado por confusores** aumenta la confianza (**+1**) frente a la limitación basal de
los observacionales vs. los aleatorizados. Si pese a no medir todos los confusores se observan
resultados favorables en poblaciones más enfermas (que recibieron la intervención), el efecto real
probablemente sea **aún mayor**. La razón por la que los observacionales suelen dar evidencia baja es la
**confusión residual** (determinantes no medidos que se distribuyen desigualmente entre grupos).

---

## 7. Conexión con el motor del agente

- `--grade PMID` arma la **hoja de trabajo GRADE**: trae insumos (diseño → punto de partida, efecto +
  IC, I², nº de estudios) y lista los 5 dominios que bajan y los criterios de ascenso. **La certeza
  final la razona el evaluador**, nunca se inventa (marca lo que requiere texto completo: tabla de RoB,
  funnel plot).
- Distinción operativa: usa **`--apreciacion`** (AMSTAR 2) para juzgar **cómo está hecha la RS**
  (credibilidad) y **`--grade`** (este documento) para juzgar la **certeza del efecto por desenlace**.

**Resumen de una línea:** GRADE evalúa la **certeza del estimador del efecto, desenlace por desenlace**,
partiendo del diseño (RCT alta / observacional baja) y ajustando por 5 factores que bajan y 3 que suben,
para presentarla en una **tabla SoF** que es el insumo directo del clínico.
