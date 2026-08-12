# Revisiones que no agrupan: recuento de votos y síntesis estructurada

> Qué hacer cuando una revisión sistemática **no tiene metaanálisis** y solo reporta
> "X de Y estudios favorecieron la intervención".
> Relacionado: [01 revisiones sistemáticas](01_revisiones_sistematicas.md) ·
> [02 AMSTAR 2](02_credibilidad_amstar2.md) · [04 GRADE](04_grade_certeza_sof.md) ·
> [05 comparabilidad](05_comparabilidad_estimadores.md)

## 1. Por qué existe este documento

Dos de las revisiones centrales de un ranking real reportaban así:

- *"Of 63 experiments, 43 demonstrated significant benefits"* (heterogeneidad tal que
  **"a meta-analysis is not possible"**).
- *"21 of 23 retention outcomes favored the intervention (SMD 0,12–2,5)"*.

Ninguna entrega un estimador combinado. Tratarlas como si lo hicieran —ponerlas en la misma columna
que un metaanálisis con IC— sobrevende la evidencia. Este documento fija cómo leerlas y cómo
reportarlas.

## 2. Qué es el recuento de votos

Contar cuántos estudios "salieron a favor" y compararlo con cuántos no. Se reconoce por frases como
*"la mayoría de los estudios encontró…"*, *"43 de 63"*, *"5 de 8 mostraron diferencias
significativas"*.

## 3. Por qué es un método débil — cinco razones

1. **Ignora la magnitud.** Un estudio con d = 0,05 y otro con d = 1,2 cuentan igual: un voto.
2. **Ignora la precisión y el tamaño.** Un ensayo de 20 personas pesa lo mismo que uno de 20.000.
3. **Confunde "no significativo" con "sin efecto".** Un estudio pequeño con efecto real pero IC
   ancho se cuenta como voto en contra.
4. **Pierde potencia a medida que hay MÁS estudios** — el resultado contraintuitivo que lo condena:
   si la potencia individual es baja, la proporción esperada de resultados significativos tiende a
   la potencia, no a 1. Con muchos estudios pequeños, el recuento puede concluir "no funciona" para
   un efecto que existe.
5. **Depende del umbral.** Cambiar p<0,05 por p<0,01 cambia el veredicto sin que cambie un dato.

## 4. La versión defendible

| Variante | ¿Aceptable? |
|---|---|
| Recuento por **significación estadística** ("cuántos salieron p<0,05") | ❌ no defendible |
| Recuento por **dirección del efecto** ("cuántos apuntan a favor, con o sin significación"), idealmente con **prueba de signos** | ✅ aceptable si se declara como tal |

La segunda es la que recomienda el *Cochrane Handbook* (§12.2.2) cuando no se puede agrupar: se
cuenta el signo, no el asterisco, y se puede contrastar contra la hipótesis de 50/50.

## 5. Cómo reportarlo sin sobrevenderlo

**No se puede decir:**
- "el efecto de X es…" (no hay estimador)
- "X funciona" a secas
- poner el recuento junto a un SMD en la misma columna de un ranking

**Sí se puede decir:**
- *"De 63 experimentos, 43 mostraron beneficio significativo. La revisión no agrupa, así que este
  recuento informa **consistencia de dirección**, no magnitud ni precisión."*
- *"Los 7 desenlaces de transferencia favorecieron la intervención, con SMD individuales entre 0,33
  y 1,1; no hay estimador combinado ni evaluación de sesgo de publicación."*

Reportar el **rango** de los efectos individuales, cuando existan, es mucho más informativo que el
recuento solo.

## 6. Los otros métodos de SWiM

*Synthesis Without Meta-analysis* (SWiM, BMJ 2020) reconoce alternativas mejores que el recuento:

- **Resumen de estadísticos de efecto** — mediana y rango intercuartílico de los efectos.
- **Combinación de valores p** (Fisher, Stouffer) — detecta señal, no da magnitud.
- **Albatross plot** — p contra n, permite estimar el efecto subyacente.
- **Harvest plot** — barras por subgrupo o dominio.

Si la revisión usó alguno de estos, dilo: es mejor evidencia que un recuento simple.

## 7. Jerarquía operativa para un ranking

De más a menos informativo:

1. **Metaanálisis** con estimador agrupado e IC → `[MA]`
2. **Síntesis estructurada** con los efectos individuales y su rango → `[SWiM]`
3. **Recuento por dirección** del efecto → `[VC]`
4. **Recuento por significación** → `[VC]`, con advertencia
5. **Revisión narrativa** sin extracción sistemática → `[NARR]`

Una técnica cuyo mejor respaldo es un `[VC]` **no puede** ocupar la misma casilla que una con `[MA]`
aunque "suene" igual de contundente.

## 8. Efecto sobre AMSTAR 2 y GRADE

**AMSTAR 2:** los ítems 11, 12 y 15 se marcan *"No meta-análisis"* y **no cuentan como fallo**. Pero
ojo: el ítem 15 (sesgo de publicación) queda **sin poder evaluarse**, y eso es una limitación real
que hay que declarar, no un aprobado.

**GRADE:** sin estimador combinado no se puede juzgar bien **imprecisión**, y el **sesgo de
publicación** queda indeterminado. Una síntesis basada en recuento de votos **rara vez supera
certeza Baja**, por buena que sea la conducción de la revisión.

## 9. Etiquetas obligatorias

Cuando una respuesta mezcle fuentes de distinto tipo, cada cifra o veredicto lleva su etiqueta
`[MA]` / `[SWiM]` / `[VC]` / `[NARR]`. **Regla dura: un `[VC]` nunca comparte columna con un `[MA]`
en una tabla comparativa**, y en un gráfico va en un bloque aparte —
ver [05, §7](05_comparabilidad_estimadores.md).

## 10. Casos de referencia

| Revisión | Qué reporta | Cómo debe citarse |
|---|---|---|
| Trumble 2024 (PMID 37615780) | 43/63 experimentos con beneficio; *"a meta-analysis is not possible"*; sin RoB formal; AMSTAR 2 críticamente baja | `[VC]` — consistencia de dirección en 63 experimentos; **sin magnitud**; y su unidad más estudiada era psicología introductoria, no medicina |
| Green 2018, BEME 48 (PMID 29390949) | 19 estudios, 41 desenlaces; 21/23 de retención y 7/7 de transferencia favorecen; SMD **individuales** 0,12–2,5 y 0,33–1,1 | `[SWiM]` — mejor que un recuento simple porque da los efectos individuales; sigue **sin estimador combinado ni sesgo de publicación** |
