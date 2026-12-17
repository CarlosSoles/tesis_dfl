# Decisiones metodológicas del OE1

Este documento registra **por qué** el dataset quedó construido como quedó. Es el respaldo que un
jurado pide cuando pregunta «¿y por qué esa etiqueta?» o «¿por qué esa partición?». Cada decisión
tiene alternativa y justificación; si alguna se cambia, se cambia aquí primero y luego en el código.

---

## D1. Unidad de análisis: la semana operativa (ISO, lunes a domingo)

**Decisión.** El panel maestro tiene una fila por semana ISO. n = 157 semanas (2024-01-01 a
2026-12-31), de las cuales 155 conservan objetivo al desplazar el horizonte.

**Alternativa descartada.** Panel denso semana × rubro (≈ 1 250 filas con 8 rubros). Se construye,
pero como tabla auxiliar (`panel_rubro.parquet`) para el análisis por categoría, no como base de
modelado.

**Por qué.** La restricción de caja y la decisión de compra del comprador ocurren una vez por
semana; el rubro explica la composición de esa compra, no su monto agregado. Modelar por
semana-rubro fragmentaría una sola decisión en varias filas con la misma caja, violando la
independencia entre observaciones.

---

## D2. Variable objetivo: caja al inicio de la semana t+2, con horizonte h = 2

**Decisión.** Se predice la caja al inicio de la semana *t+2* usando los 18 predictores medidos en
la semana *t*. Esa caja es el presupuesto del plan de compras de la semana *t+2*.

**Alternativa descartada.** Predecir la caja de la misma semana con variables de esa misma semana.

**Por qué.** El sistema se usa al cerrar la semana *t* para planificar la semana *t+2* con una
semana de anticipación. El objetivo es la caja disponible al inicio de la semana que se compra, no
la caja de cierre de esa misma semana. Con h = 2 todos los predictores están disponibles y el
presupuesto no depende de las compras que se deciden.

---

## D3. Etiqueta operativa: clase de semana por tasa de cobertura

**Decisión.** `tasa_cobertura = caja_inicio_semana / compra_semana_soles`, y tres clases:
`déficit` (< 1,00), `ajustada` (1,00 – 1,25) y `holgada` (> 1,25). Se conserva además la etiqueta
binaria `deficit` para los conteos de instancias por clase que pide el OE1.

**Alternativa descartada.** Usar `ESTADO_DECISION` (COMPRADO / COMPRADO_CON_FACTORING / DIFERIDO)
como etiqueta única.

**Por qué.** `ESTADO_DECISION` describe lo que el comprador **hizo**, no lo que el entorno
**permitía**: es una consecuencia de la política actual y usarla como etiqueta haría que el modelo
aprendiera a imitar el criterio del comprador, que es justamente lo que la tesis quiere superar.
La tasa de cobertura es una condición objetiva del negocio. `ESTADO_DECISION` se conserva como
variable descriptiva (`estado_decision_dominante`) para el análisis del OE4.

---

## D4. Los 18 predictores: lista cerrada

**Decisión.** 18 variables agregadas por semana, agrupadas en cuatro familias:

| Familia | Variables |
|---|---|
| Demanda y resultado | compra, venta, utilidad, margen % |
| Operación | n.° de OC, ticket promedio, lead time medio y p90 |
| Financiamiento | % de OC a crédito, días diferidos promedio |
| Estructura de la canasta | rubros activos, HHI, peso del rubro principal, clientes, proveedores |
| Posición de caja | caja de inicio, CxC de inicio, CxP de inicio |

**Alternativa descartada.** Usar las 43 columnas crudas.

**Por qué.** La mitad de las columnas son identificadores (OC, cliente, material) o costos ya
derivados (`COSTO_DECISION`, `MARGEN_EN_RIESGO`) que contienen información del desenlace y
provocarían fuga. Dieciocho variables permiten estimar una regresión ridge con 155 observaciones
sin sobreajuste severo (≈ 8,7 observaciones por variable).

**Nota sobre multicolinealidad.** El diagnóstico VIF del notebook 05 la cuantifica; la respuesta
metodológica es la penalización L2 del modelo del OE2, no la eliminación arbitraria de variables.

---

## D5. Partición temporal: entrenamiento 2024–2025, prueba 2026

**Decisión.** El corte es el 1 de enero de 2026.

**Alternativa descartada.** Partición aleatoria 80/20.

**Por qué.** El uso real del sistema es prospectivo. Una partición aleatoria dejaría semanas de
2026 en el entrenamiento y semanas de 2024 en la prueba, permitiendo que el modelo «vea el futuro»
y sobreestime su desempeño. Con partición temporal, el error de prueba es una estimación honesta
de lo que ocurriría al desplegar el sistema.

---

## D6. Tratamiento de valores extremos

**Decisión.** No se eliminan. Se documentan y se tratan en el OE2 con transformación logarítmica
para montos y escalado robusto para conteos.

**Por qué.** Los pedidos grandes existen y son los que más presionan la caja. Eliminarlos
reduciría artificialmente el problema que la tesis estudia.

---

## D7. Dos empresas en el mismo registro: CIMENTA y FCE

**Decisión.** Se conservan ambas y se analiza su composición por separado en el EDA.

**Por qué.** El objeto de estudio es el grupo comercial, no una razón social. Filtrar una sola
empresa reduciría el volumen en ~40 % y alteraría el ciclo de caja que se quiere modelar. Si el
asesor prefiere restringir el alcance a CIMENTA, el cambio es una línea en `features.py` y se
documenta como escenario alternativo.

---

## D8. Criterio DFL: calibración del sesgo sobre la predicción MSE

**Decisión.** El esquema DFL adoptado parte de la predicción del modelo ridge con error cuadrático
y ajusta un sesgo aditivo escalar δ. El sesgo se elige en validación temporal para minimizar el
costo total de la decisión, que es el sobrecosto de financiamiento y atraso más el margen no
realizado.

**Alternativas descartadas.** Reentrenar todos los coeficientes con una pérdida diferenciable
basada en el precio sombra de la restricción, usar mínimos cuadrados ponderados por el costo del
error y usar regresión cuantílica calibrada por costo. Esas variantes no superaron al MSE en la
validación y no se usaron en la comparación principal.

**Por qué.** El sesgo es el parámetro que conecta la predicción con la restricción presupuestaria.
Calibrarlo de forma decisional corrige la subestimación de caja que deja pedidos sin atender y
produce el mayor ahorro de margen no realizado. La calibración no usa las semanas de prueba y
mantiene la interpretabilidad del modelo lineal.
