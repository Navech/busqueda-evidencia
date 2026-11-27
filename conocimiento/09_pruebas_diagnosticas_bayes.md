# 09 · Preguntas diagnósticas: exactitud, valores predictivos, LR y Bayes

Uso: cuando la PICOT es **diagnóstica** ("¿qué tan bueno es el test X para la enfermedad Y?") o
cuando hay que interpretar un estudio de exactitud diagnóstica. Para el riesgo de sesgo de estos
estudios, la herramienta es **QUADAS-2** (no RoB 2 ni AMSTAR 2).

Fuentes (curso MED860, Medicina UC, 2026):
- Cápsula 15: *Análisis de sensibilidad, especificidad y valor predictivo* (Dr. Jaime Cerda).
- Cerda Lorca J, Cifuentes Águila L. *Inferencia bayesiana en el proceso de diagnóstico clínico: un
  enfoque docente para la toma de decisiones.* Rev Chilena Infectol 2024;41(6):762-768.
  doi:10.4067/s0716-10182024000600168
- *Uso de curvas ROC en investigación clínica.* Rev Chilena Infectol 2011 (lectura sugerida del
  curso; el texto usa como ejemplo PCT frente a PCR en endocarditis infecciosa).

---

## 1. El diseño

Un estudio de exactitud diagnóstica es **transversal**: a cada paciente se le hacen, al mismo
tiempo, el test índice y el **estándar de oro**. La tabla 2×2 queda así:

|  | Estándar + | Estándar − |
|---|---|---|
| **Test +** | a (VP) | b (FP) |
| **Test −** | c (FN) | d (VN) |

## 2. Propiedades del test y lo que sirve en la consulta

| Medida | Fórmula | Responde a | ¿Depende de la prevalencia? |
|---|---|---|---|
| Sensibilidad | a/(a+c) | P(test + \| enfermo) | No: pertenece al test |
| Especificidad | d/(b+d) | P(test − \| sano) | No |
| VPP | a/(a+b) | P(enfermo \| test +) | **Sí** |
| VPN | d/(c+d) | P(sano \| test −) | **Sí** |
| LR+ | Se/(1−Sp) | cuánto multiplica las odds un resultado + | No |
| LR− | (1−Se)/Sp | cuánto multiplica las odds un resultado − | No |

- **Los valores predictivos son lo que importa al pie de la cama, pero no se pueden trasladar de un
  estudio a otro.** Si la prevalencia sube, el VPP sube y el VPN baja. En el ejemplo de la cápsula,
  con el mismo test (Se 86 %, Sp 95 %), una prevalencia de 21 % da VPP 84 % y VPN 96 %, y una de
  50 % da VPP 96 % y VPN 87 %.
- **No reportes el VPP/VPN de un estudio como si valiera para el paciente del usuario** si la
  prevalencia del estudio difiere de la de su contexto (urgencias frente a APS frente a tamizaje).
  Usa los LR.

## 3. De probabilidad pre-test a post-test (teorema de Bayes)

Bayes en su forma de odds:

> **odds post-test = odds pre-test × LR**

Los pasos:
1. Probabilidad pre-test **P** (clínica, o la prevalencia del contexto).
2. odds pre = P / (1 − P).
3. odds post = odds pre × LR del resultado obtenido.
4. P post = odds post / (1 + odds post).

**Ejemplo validado** (Cerda 2024): test rápido para *S. pyogenes* frente a cultivo faríngeo, n=277,
con a=51, b=10, c=8, d=208.
- Se = 51/59 = 86 %; Sp = 208/218 = 95 %.
- **LR+ = (51/59)/(10/218) = 18,84**; **LR− = (8/59)/(208/218) = 0,14**.
- Escolar con exudado bilateral, pre-test 30 % → odds 0,43 → × 18,84 = 8,10 → **post-test 89 %**.
- La probabilidad post-test se vuelve la pre-test del siguiente dato (razonamiento iterativo).
  Esto vale solo si los tests son condicionalmente independientes; si no lo son, se sobreestima.

Guía orientativa para el peso de un LR (convención MBE habitual, no viene de las fuentes del curso):
LR+ >10 o LR− <0,1 cambian mucho la probabilidad; 5–10 / 0,1–0,2, moderadamente; 2–5 / 0,2–0,5,
poco; 1–2 / 0,5–1, casi nada.

**En la respuesta, cuando la pregunta sea diagnóstica:** reporta Se, Sp, LR+ y LR− con IC si
están, y la prevalencia del estudio. Si el usuario dio un contexto clínico, muestra el paso de
pre-test a post-test con la aritmética visible, para que se pueda verificar.

## 4. Tests continuos: curva ROC y AUC

- La curva ROC grafica la sensibilidad frente a 1−especificidad para todos los puntos de corte. El
  **AUC** resume la capacidad discriminativa en todo el rango y **no depende de la prevalencia**.
- AUC 0,5 = no discrimina; 1,0 = perfecto. **No hay un umbral universal**; 0,75 está a medio camino
  y suele leerse como "aceptable".
- **Reporta siempre el IC95 % del AUC**: si incluye 0,5, no se puede afirmar que el test discrimine.
- **Para comparar dos tests**, los AUC deben venir de **los mismos pacientes** (comparación pareada)
  y con una prueba formal. Que un AUC sea mayor que otro *sugiere*, no demuestra. En el ejemplo,
  PCT 0,86 (0,75–0,96) frente a PCR 0,66 (0,51–0,80).
- El punto de corte "óptimo" suele elegirse con el **índice de Youden** (Se + Sp − 1), pero el corte
  clínico depende de qué cuesta más, un falso negativo o un falso positivo.

## 5. Búsqueda para preguntas diagnósticas

- PICOT diagnóstica: P = población con la sospecha, I = test índice, C = estándar de oro (o un test
  alternativo), O = exactitud (Se/Sp/LR/AUC).
- En PubMed suma términos de exactitud (`sensitivity and specificity[MeSH]`, `ROC curve`,
  `likelihood ratio`, `diagnostic accuracy`), **sin** el filtro de ECA, porque estos estudios no son
  ensayos. Prefiere RS de exactitud diagnóstica (las de Cochrane DTA, por ejemplo).
