# Comparabilidad entre estimadores

> Cuándo dos cifras se pueden poner en la misma tabla, en el mismo eje o en el mismo ranking —
> y cuándo hacerlo es un error que invalida la conclusión.
> Relacionado: [03 apreciación crítica](03_apreciacion_critica_plantillas.md) ·
> [04 GRADE](04_grade_certeza_sof.md) · [06 síntesis sin metaanálisis](06_sintesis_sin_metaanalisis.md)

## 1. Por qué existe este documento

En un ranking real de técnicas de estudio estuvieron a punto de compartir un mismo eje:

| Cifra | De dónde salía |
|---|---|
| `r = 0,15` | correlación transversal entre un cuestionario de sueño y las notas del semestre |
| `d = 0,40` | recuerdo libre de listas de palabras, diseño **intrasujeto**, laboratorio |
| `SMD = 0,67` | cambio de **conducta clínica** medido entre grupos, en un ensayo educativo |

Las tres son "efectos de alrededor de 0,2–0,7". Ninguna significa lo mismo que otra. Un lector que
las ve en un forest plot continuo concluye algo falso, y la culpa es de quien las graficó.

**La regla corta:** un número solo se compara con otro si coinciden en las **cuatro dimensiones**
de la §3. Si no coinciden, van en bloques separados y rotulados — nunca en el mismo eje.

## 2. Familias de estimadores y su valor nulo

| Familia | Estimadores | Nulo | Qué mide |
|---|---|---|---|
| **Razones** | RR, OR, HR, IRR, aRR, aOR | **1** | cuántas veces más probable es el evento |
| **Diferencias estandarizadas** | SMD, *d* de Cohen, *g* de Hedges | **0** | cuántas desviaciones estándar separan a los grupos |
| **Diferencias brutas** | MD, WMD, diferencia de riesgo absoluto | **0** | la diferencia en las unidades originales |
| **Asociación** | *r*, ρ de Spearman, R² | **0** | cuánto covarían dos variables |
| **Recuento de votos** | "43 de 63 favorecen" | *no tiene* | solo dirección → ver [doc 06](06_sintesis_sin_metaanalisis.md) |

Mezclar familias sin declararlo es el error más frecuente y el más caro.

## 3. Las cuatro dimensiones que deben coincidir

### 3.1 Diseño
Un `r` de un estudio **transversal** no puede compararse con un SMD de un **ensayo aleatorizado**.
El primero describe covariación en un momento; el segundo estima un efecto causal. Un `r = 0,15`
no dice que la intervención funcione: dice que las dos variables se mueven juntas un poco.

### 3.2 Unidad de contraste — el error silencioso
**`d` intrasujeto y `d` entre grupos comparten símbolo y no comparten denominador.** El intrasujeto
suele usar la DE de las diferencias, que es menor, así que **infla** la cifra respecto del mismo
efecto medido entre grupos. Un `d = 0,40` intrasujeto puede equivaler a un `d` bastante menor entre
grupos. Si el artículo no dice cuál es, es un dato faltante, no un detalle.

### 3.3 Desenlace y su distancia a lo que importa
Ordenados de más lejos a más cerca de la decisión clínica:

`sílabas sin sentido` → `listas de palabras` → `texto de estudio` → `examen de curso` →
`examen de licencia` → `conducta clínica` → `desenlace del paciente`

Un efecto grande en el primer eslabón y uno pequeño en el último **no** se ordenan por magnitud:
el segundo vale más. En GRADE esto es **evidencia indirecta** (§3.4).

### 3.4 Horizonte temporal y contexto
Medir a los 5 minutos, a los 7 días o a los 6 meses son tres preguntas distintas. Igual que medirlo
en laboratorio, en un aula o en un turno. Un metaanálisis de interferencia contextual dio
**SMD 0,99 en laboratorio y 0,35 (IC que cruza el nulo) en entornos aplicados**: la misma técnica,
el mismo desenlace, resultados incompatibles.

## 4. Conversiones legítimas — y por qué no bastan

| Conversión | Fórmula aproximada | Supuesto que se asume |
|---|---|---|
| `r` → `d` | d = 2r / √(1−r²) | grupos de tamaño similar, relación lineal |
| `d` → `g` | g = d · (1 − 3/(4·gl − 1)) | corrección de sesgo por muestra pequeña |
| `OR` → `RR` | solo si el evento es **raro** (<10 %) | con eventos frecuentes el OR exagera |

> **Convertir arregla la §2, no la §3.** Transformar un `r` transversal en un `d` no lo vuelve
> causal, ni cambia el desenlace medido, ni el horizonte. La conversión es cosmética si las cuatro
> dimensiones no coinciden. Si conviertes, **declara la fórmula y el supuesto**, y muestra también
> la cifra original.

## 5. Comparaciones prohibidas

| Lo que se juntó | Por qué está mal | Qué reportar en su lugar |
|---|---|---|
| `r` transversal junto a SMD de ECA | mezcla asociación con efecto causal | dos bloques rotulados; decir que el primero no establece dirección |
| `d` intrasujeto junto a SMD entre grupos | denominadores distintos | declarar el diseño en cada fila; no ordenarlos por magnitud |
| recuerdo de palabras junto a conducta clínica | desenlaces a distinta distancia de la decisión | ordenar por desenlace, no por cifra |
| OR junto a RR | escalas distintas salvo evento raro | convertir con el supuesto declarado, o separar |
| efecto de laboratorio junto a efecto aplicado | contextos incompatibles | subgrupo explícito, como hace Czyż 2024 |
| recuento de votos junto a metaanálisis | uno no tiene magnitud | etiquetas `[MA]` / `[VC]` → [doc 06](06_sintesis_sin_metaanalisis.md) |

## 6. Los umbrales de Cohen no son universales

0,2 / 0,5 / 0,8 vienen de la psicología experimental. En **educación**, donde los desenlaces son
distales y hay mucho ruido, efectos de 0,2–0,4 pueden ser relevantes; en **intervenciones
clínicas**, un 0,2 sobre un desenlace duro puede ser enorme. Nunca califiques de "pequeño" un
efecto sin decir respecto de qué campo, y prefiere reportar la magnitud **en la escala original**
(puntos de examen, puntos porcentuales) cuando exista.

## 7. Cómo construir un ranking honesto con estimadores no comparables

1. **Estratifica por familia y por diseño**, no por cifra.
2. Cada fila declara: desenlace · diseño · k · N · estimador con IC · I².
3. Marca la frontera: una columna o separador que diga *"no comparable con lo anterior"*.
4. Si necesitas un orden único, ordénalo por un **criterio explícito** (p. ej. certeza GRADE, o
   cercanía del desenlace a la decisión), no por el valor del estimador.
5. En gráficos: **un eje por familia**. Un forest plot con dos familias es un error de lectura
   garantizado, por muy claras que sean las etiquetas.

## 8. Checklist — antes de poner dos cifras juntas

1. ¿Son de la misma familia y tienen el mismo nulo?
2. ¿El diseño es comparable (ambas experimentales, o ambas observacionales)?
3. Si son `d`/`SMD`: ¿ambas entre grupos, o ambas intrasujeto?
4. ¿Los desenlaces están a una distancia parecida de la decisión que importa?
5. ¿Los horizontes temporales y los contextos son comparables?
6. Si alguna respuesta es "no": ¿está declarado en el texto **y** separado en el gráfico?

## 9. Conexión con GRADE

Cuando los estimadores difieren en población, intervención o desenlace, eso es **evidencia
indirecta** (baja la certeza por *indirectness*), **no inconsistencia**. La inconsistencia es
heterogeneidad entre estudios que miden *lo mismo*. Confundirlas lleva a descontar el dominio
equivocado. Ver [04, §5.3](04_grade_certeza_sof.md).

## 10. Conexión con el motor

- `--grade` y `--apreciacion` imprimen cada medida con su `ctx:` — úsalo para saber **a qué
  desenlace pertenece** antes de compararla con otra.
- La alerta `⚠ magnitud inusual para SMD` suele significar que la cifra es una **diferencia bruta**
  y no estandarizada: familias distintas.
- `--validar-cifras` comprueba la coherencia **aritmética**, no la comparabilidad. Que una cifra
  pase la validación no autoriza a ponerla junto a otra.
