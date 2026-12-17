# Diagrama del pipeline — mapa conceptual y prompt (versión 3)

## 1. Qué debe comunicar el diagrama (tres ideas, en este orden)

1. **El recorrido**: el dato operativo se convierte en un dataset semanal, ese dataset alimenta un
   predictor, el predictor alimenta un asignador y el asignador produce una decisión que se ve en
   pantalla.
2. **La diferencia de la tesis**: el predictor no se entrena para acertar el número, sino para
   minimizar el costo de la decisión (Decision Focused Learning). Esa es la única caja que debe
   destacar sobre las demás.
3. **El ciclo**: las políticas se comparan y el resultado vuelve al predictor (reentrenamiento).

Todo lo demás —nombres de librerías, número de reglas, parámetros— va en el texto de la tesis, no
en la figura. Si un rótulo no aporta a una de esas tres ideas, se elimina.

## 2. Qué NO debe aparecer

- Ni una sola caja dentro de otra caja (eso fue lo que llenó de texto la versión anterior).
- Textos de más de seis palabras por línea.
- Rótulos que repitan el título: «Registros operativos de Grupo Cimenta (2024–2026)» → «Registro operativo».
- Columnas de distinta altura: todas las etapas son iguales y ocupan el mismo alto.
- Zonas vacías: cada caja tiene su texto centrado y las bandas ocupan todo el ancho disponible.
- Iconos decorativos, sombras, degradados, 3D, leyendas y pies de figura.

## 3. Mapa de elementos (esto es lo que el diagrama representa)

Seis etapas iguales en una fila, dos bandas horizontales debajo y dos conectores verticales.

| # | Elemento | Texto exacto (línea 1 / línea 2) | Posición |
|---|---|---|---|
| 1 | Etapa | «Registro operativo» / «pedidos y caja · 2024–2026» | 1.ª caja |
| 2 | Etapa | «Dataset semanal» / «157 semanas × 18 variables» | 2.ª caja |
| 3 | Etapa (destacada) | «Predictor de caja» / «entrenamiento DFL» | 3.ª caja |
| 4 | Etapa | «Asignación de compras» / «mochila 0-1 con límite de caja» | 4.ª caja |
| 5 | Etapa | «Decisión del comprador» / «comprar · financiar · postergar» | 5.ª caja |
| 6 | Etapa | «Resultados» / «panel · caja proyectada · sobrecosto» | 6.ª caja |
| A | Banda de soporte | «Plataforma web · PostgreSQL · FastAPI · React» | bajo las etapas 4 a 6 |
| B | Banda de evaluación | «Evaluación comparativa de políticas · 157 semanas · prueba pareada» | pie, todo el ancho |
| C | Etiqueta de retorno | «reentrenamiento» | sobre la flecha que sube de B a 3 |

Flechas: seis horizontales entre etapas (1→2→3→4→5→6), una vertical desde la etapa 4 hasta la
banda B, y una vertical de retorno desde el extremo izquierdo de B hasta la etapa 3.

---

## 4. Prompt para copiar

> Actúa como diseñador de figuras académicas. Genera **una sola imagen** horizontal 16:9, fondo
> blanco, 300 ppp, tipografía sans-serif tipo Arial, sin sombras, sin degradados y sin 3D. Es una
> figura para una tesis de ingeniería: debe leerse impresa a 16 cm de ancho.
>
> **Título (una línea, arriba, 22 pt, negrita, azul marino #1F3864):**
> «Flujo de procesamiento del sistema basado en Decision Focused Learning»
>
> **Composición.** Márgenes del 4 % en los cuatro lados. Debajo del título, una fila de **seis
> cajas del mismo tamaño** que ocupa el 45 % del alto de la imagen. Debajo de esa fila, una banda
> fina de soporte alineada con las cajas 4 a 6. En el pie, una banda de evaluación de todo el ancho.
> No debe quedar ningún espacio vacío entre los elementos: el conjunto llena el marco.
>
> **Las seis cajas de la fila.** Todas con borde de 1,5 pt y relleno blanco. Dentro, solo dos
> líneas: el título en negrita 14 pt y el detalle en 11 pt. Nada más.
> 1. «Registro operativo» / «pedidos y caja · 2024–2026» — borde azul marino #1F3864
> 2. «Dataset semanal» / «157 semanas × 18 variables» — borde azul marino
> 3. «Predictor de caja» / «entrenamiento DFL» — **esta caja con borde rojo vino #C00000 de 3 pt y
>    fondo rojo vino claro; es el elemento que debe destacar**, con una etiqueta pequeña encima que
>    diga «propuesta»
> 4. «Asignación de compras» / «mochila 0-1 con límite de caja» — borde azul marino
> 5. «Decisión del comprador» / «comprar · financiar · postergar» — borde azul marino
> 6. «Resultados» / «panel · caja proyectada · sobrecosto» — borde azul medio #2E75B6
>
> Cada caja lleva un número pequeño en un círculo gris #7F7F7F en su esquina superior izquierda,
> del 1 al 6, **sin tapar el texto**.
>
> **Flechas.** Seis flechas horizontales azul marino #1F3864, de 3 pt, con punta mediana, que unen
> las cajas en orden. Una flecha verde #548235 baja desde la caja 4 hasta la banda de evaluación.
> Otra flecha verde sube desde el extremo izquierdo de esa banda hasta la caja 3, con la etiqueta
> «reentrenamiento» en gris junto a ella.
>
> **Banda de soporte (bajo las cajas 4 a 6).** Rectángulo delgado de relleno azul muy claro, sin
> borde, con una sola línea de texto 10 pt azul marino: «Plataforma web · PostgreSQL · FastAPI ·
> React». Se conecta con una línea vertical corta a las cajas 4, 5 y 6.
>
> **Banda de evaluación (pie, todo el ancho).** Rectángulo verde #548235, alto 8 % de la imagen,
> con texto blanco 11 pt en una sola línea: «Evaluación comparativa de políticas · 157 semanas ·
> prueba pareada».
>
> **Prohibido.** Cajas dentro de cajas; más de dos líneas de texto por caja; textos de más de seis
> palabras por línea; iconos, ilustraciones, personas o logos; leyendas; marcos alrededor de la
> imagen; texto en inglés; cualquier palabra que no esté en este prompt.
>
> **Criterio de calidad.** Si al reducir la imagen a 16 cm de ancho algún texto no se lee, aumenta
> la fuente y reduce el texto, nunca al revés. La imagen debe ser legible en blanco y negro.

---

## 5. Cómo verificar el resultado antes de aceptarlo

1. ¿Se lee completo a 16 cm de ancho? Si hay que ampliar, no sirve.
2. ¿Algún texto tiene menos de 10 pt? No debería.
3. ¿Queda alguna zona vacía grande? Si sí, las cajas no están bien dimensionadas.
4. ¿Hay cajas anidadas? Debe haber exactamente seis cajas de etapa, una banda de soporte y una
   banda de evaluación: nueve elementos en total.
5. ¿La ortografía coincide con el prompt, palabra por palabra? Revisar «prueba pareada»,
   «reentrenamiento» y los separadores «·».
6. ¿El rojo aparece solo en la etapa 3? El resto debe ser azul, gris y verde.

## 6. Variante si el asesor pide ver las tres capas por separado

Sustituir la banda de soporte por tres barras apiladas bajo las cajas 4 a 6, cada una con su
nombre —«Presentación: React», «Lógica: FastAPI», «Datos: PostgreSQL»—, sin dibujar cajas
individuales ni flechas entre ellas. Todo lo demás del prompt no cambia. Esto agrega tres rótulos,
no tres columnas: el diagrama sigue teniendo nueve elementos.
