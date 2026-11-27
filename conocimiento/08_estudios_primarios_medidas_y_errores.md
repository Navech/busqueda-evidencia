# 08 · Estudios primarios: medidas de asociación y errores estadísticos frecuentes

Uso: cuando la mejor evidencia disponible **no es una RS** (un ECA, una cohorte, un casos y
controles) o cuando hay que leer los estudios primarios que trae una RS. Complementa a 02–04, que
miden revisiones. Para comparar estimadores entre estudios, ver 05.

Fuentes (curso MED860 *Inserción Temprana en Investigación en Salud*, Medicina UC, 2026):
- Cápsula 10: *Medidas de asociación: ¿OR, RR o HR?* (Dra. Elvira Balcells).
- Cápsula 16: *Errores frecuentes en artículos científicos* (Dr. Tomás Reyes).
- Roberts MR, Ashrafzadeh S, Asgari MM. *Research Techniques Made Simple: Interpreting Measures of
  Association in Clinical Research.* J Invest Dermatol 2019;139(3):502-511. doi:10.1016/j.jid.2018.12.023
- Makin TR, Orban de Xivry JJ. *Ten common statistical mistakes to watch out for when writing or
  reviewing a manuscript.* eLife 2019;8:e48175. doi:10.7554/eLife.48175

---

## 1. Qué medida corresponde a qué diseño

| Desenlace | Se describe con | Se compara con | Diseño típico |
|---|---|---|---|
| Binario, prevalencia | proporción (0–1) | razón de prevalencias, OR | transversal |
| Binario, casos ya ocurridos | odds de exposición | **OR** | casos y controles |
| Binario, en el tiempo, seguimiento completo | incidencia acumulada (*risk*) | **RR** (*risk ratio*), diferencia de riesgo | cohorte, ECA |
| Binario, en el tiempo, con pérdidas o censura | tasa de incidencia (casos / persona-tiempo) | **IRR**, **HR** | cohorte larga, ECA con supervivencia |
| Continuo | media (DE) o mediana (RIC) | diferencia de medias, β | cualquiera |

Reglas que se desprenden:

- **La incidencia acumulada exige el denominador completo**: todos los que estaban en riesgo al
  inicio. Si hay muchas pérdidas de seguimiento, muertes por otra causa o abandono, el RR "crudo"
  queda mal calculado. Para eso existe la tasa por persona-tiempo y el HR.
- **El HR es un riesgo instantáneo**, no acumulado. Sale de un análisis de tiempo hasta el evento
  (Cox) y supone riesgos proporcionales. La cápsula lo presenta como sinónimo del IRR, pero son
  intercambiables solo si el riesgo es constante en el tiempo: **no los mezcles sin declararlo**.
- **Un casos y controles no puede dar un RR**: no hay incidencia, porque el investigador fijó cuántos
  casos y controles entraban. Si un casos y controles reporta "riesgo relativo", es un OR mal
  nombrado o algo derivado con supuestos: revisa los métodos.
- **OR ≈ RR solo si el evento es raro (<10 %).** Con eventos frecuentes el OR exagera el efecto.
  Ejemplo de la cápsula, la misma tabla 2×2 de tabaco e infarto: **OR 3,04 frente a RR 2,51.**
  Presentar ese OR como "triplica el riesgo" es falso.

### Ojo con "riesgo relativo"
En la literatura, *relative risk* se usa indistintamente para RR, IRR, HR e incluso OR. **Antes de
citar un "riesgo relativo", mira en los métodos cuál de ellos es.** Si no se puede determinar, dilo.

## 2. Siempre la magnitud absoluta junto a la relativa

Una razón (RR, OR, HR) mide la fuerza de la asociación. El impacto clínico lo mide la diferencia
absoluta. Por cada desenlace binario que reportes, intenta dar:

- **Diferencia de riesgo (DR)** = R₁ − R₀ (riesgo en expuestos menos riesgo en no expuestos).
- **Reducción relativa del riesgo (RRR)** = (R₀ − R₁) / R₀ = 1 − RR.
- **NNT** = 1 / |DR|, redondeado **hacia arriba**. Si la DR es un daño, es un **NNH**.

El mismo RR 0,75 vale NNT 400 con un riesgo basal de 1 % y NNT 20 con uno de 20 %. Si el estudio
no da el riesgo basal, **no inventes el NNT**: señala que falta.

## 3. Otras medidas que aparecen (Roberts 2019)

- **r de Pearson**: relación **lineal** entre dos variables continuas. Supone normalidad.
  **ρ de Spearman**: relación monótona por rangos; sirve para datos ordinales o no normales.
- **β de regresión lineal**: cambio en el desenlace por cada unidad del predictor.
- **χ² / test exacto de Fisher**: dicen *si* hay asociación entre variables categóricas, **no su
  magnitud**. Un p de χ² no es un tamaño de efecto.

## 4. Validez: sesgo y confusión

- **Sesgo de información**: error sistemático al medir la exposición o el desenlace (mala
  clasificación).
- **Sesgo de selección**: la muestra no representa a la población objetivo.
- **Confusión**: una tercera variable se asocia con la exposición y con el desenlace. Se controla
  aleatorizando, emparejando, estratificando o ajustando. Ejemplo de Roberts: vitamina D sérica y
  cáncer de piel, OR crudo 1,85 que baja a 1,15 al ajustar por exposición solar. **Si el OR se
  mueve mucho al ajustar, el crudo era sobre todo confusión.** Aun ajustado puede quedar
  confusión residual o no medida.
- **Asociación ≠ correlación ≠ causalidad.** Una correlación cuantifica cuánto se mueven juntas dos
  variables numéricas. La causalidad exige más: temporalidad, magnitud, plausibilidad,
  replicación. En un observacional, **no traduzcas "se asocia" por "causa"**.

## 5. Checklist de errores estadísticos (Makin 2019 + cápsula 16)

Cuando aprecies un estudio primario, recorre estos puntos y reporta los que apliquen:

| # | Error | Cómo detectarlo |
|---|---|---|
| 1 | **Sin grupo control adecuado** | El efecto se mide antes y después en un solo grupo. Puede ser regresión a la media, efecto placebo o el paso del tiempo. |
| 2 | **Comparar dos efectos sin compararlos directamente** | "Significativo en A, no significativo en B, luego A ≠ B". Falta la prueba de interacción entre grupos. |
| 3 | **Unidades de análisis infladas** | Mediciones repetidas del mismo sujeto (ojos, dientes, lesiones, visitas) contadas como si fueran sujetos independientes. Los grados de libertad deben corresponder a sujetos o a un modelo mixto. |
| 4 | **Correlaciones espurias** | Un r arrastrado por un outlier o por subgrupos mezclados. Pide el gráfico de dispersión. |
| 5 | **Muestras pequeñas** | Poca potencia (error tipo II) **y** efectos inflados cuando sí sale significativo. |
| 6 | **Análisis circular** (*double dipping*) | Los mismos datos se usan para seleccionar y para probar. |
| 7 | **Flexibilidad de análisis / p-hacking** | Muchas variables, tests o transformaciones sin plan previo. Busca un protocolo registrado y un análisis primario declarado. Cruzar "todo con todo" es *data fishing*. |
| 8 | **Sin corrección por comparaciones múltiples** | Muchos desenlaces o subgrupos, cada uno a p<0,05, sin Bonferroni ni FDR. Con 20 pruebas se espera un "hallazgo" por azar. |
| 9 | **Sobreinterpretar un resultado no significativo** | "Sin diferencia" no es "equivalente". Mira el IC: si es ancho, el estudio no descarta nada. |
| 10 | **Correlación leída como causalidad** | Ver §4. |

A esa lista la cápsula 16 suma estos puntos:

- **Tamaño muestral**: el estudio debe declarar si lo calculó y con qué supuestos (efecto esperado,
  potencia, α). Si no lo calculó (serie de casos, muestra por conveniencia), debe decirlo.
- **Estadística descriptiva según n y distribución.** Con n pequeño (en la práctica, menos de unos
  30) o variables no normales u ordinales, lo correcto es **mediana y RIC**. Media y DE se reservan
  para n grandes con distribución normal. Con n muy pequeño se dan **frecuencias absolutas**, no
  porcentajes: decir "50 %" de n=2 confunde.
- **El test debe calzar con los datos**: no paramétrico (Wilcoxon, Mann-Whitney, Spearman) cuando
  corresponde.
- **El valor p depende del diseño y del n.** Con n enorme casi todo sale significativo: ALT 17 frente
  a 20 o glucosa 97 frente a 101 con p<0,05 no es una diferencia clínica. Con n pequeño se pierden
  diferencias reales. **Prioriza tamaño de efecto e IC** sobre el p.
- **Pearson sin gráfico de dispersión es un error.** Si la relación no es lineal, corresponde
  Spearman u otro modelo.

## 6. Cómo usarlo en la respuesta

- En la tabla de resultados, cada fila lleva: diseño, **tipo exacto de medida** (RR/OR/HR/IRR/DM),
  IC95 %, y diferencia absoluta o NNT si se puede calcular con datos del propio estudio.
- Si encuentras errores de la §5 en un estudio clave, lístalos como limitaciones concretas
  ("unidades infladas: 120 ojos de 60 pacientes analizados como independientes"), no como frases
  genéricas.
- Todo lo de este documento son **criterios para leer**. Nunca justifica afirmar algo que el texto
  completo no dice.
