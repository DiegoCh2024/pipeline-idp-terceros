# Piloto de la medición de tiempos: resumen agregado (D14)

**Qué es y qué no es.** Es la única medición con gestores y cronómetro que existe. **No es la medición del protocolo:** los 40 pares con el orden balanceado no se midieron. El piloto se diseñó para probar el procedimiento y estimar la variabilidad, y el protocolo decía que no entraba al análisis; se reporta como **evidencia exploratoria**, con sus desviaciones, y no permite concluir que la vía asistida sea más rápida en la operación.

Calculado con `scripts/evaluacion/resumir_piloto.py` desde `captura_piloto_2026-10-19.xlsx` (SHA-256 `1f17d52c8d6cc7a28ea93fc1f17777464c648990d7afa7d142c2658e2a96ae4c`), que no se versiona porque trae el puesto de cada trámite. Este resumen solo trae agregados.

## Condiciones y desviaciones

- Pares de trámites gemelos medidos: 10, en 5 puestos; excluidos: 1 (anotados como «excluido» en el libro, con su motivo); válidos: 9.
- Vía manual en el ambiente de calidad de la plataforma; vía asistida en la interfaz del prototipo. El tiempo manual que se compara es el de las secciones con soporte documental; el asistido es el total de la vía.
- Documentos sintéticos de texto plano, más fáciles de leer que los reales.
- **Orden no balanceado:** la vía manual se hizo primero en 9 pares y la asistida primero en 0. El aprendizaje del trámite puede favorecer a la segunda vía, de modo que la diferencia no se puede separar del orden.
- Trámites manuales con una corrección por devolución cronometrada: 4.
- En la vía asistida no se anotó la vuelta del fin de la extracción: solo el tiempo total.

## Tiempos (pares válidos)

- Mediana de la vía manual (secciones con soporte documental): 4,24 min (de 2,68 a 5,13).
- Mediana de la vía asistida: 1,63 min (de 1,38 a 1,97).
- Mediana de la diferencia, manual menos asistida: 2,41 min (de 1,30 a 3,31); intervalo bootstrap del 95 % de 2,02 a 3,19.
- Pares en que la vía asistida tomó menos tiempo: 9 de 9.
- Pares con una diferencia de al menos 2 minutos (la diferencia mínima de interés, fijada antes del piloto): 8 de 9.
- Desviación estándar de las diferencias: 0,62 min; con los pares excluidos, 0,70.
- Exploratorio: Wilcoxon de rangos con signo (aproximación normal), W+ = 45,0, n = 9, p = 0,0091, r = 0,89. Con el orden sin balancear y pocos pares, este valor p no es una prueba confirmatoria.

Por tipo de persona (descriptivo): juridica, 5 pares, mediana de la diferencia 2,41 min; natural, 4 pares, mediana de la diferencia 2,39 min.

## Sensibilidad por puesto

- Puestos con al menos un par válido: 5 (de 1 a 2 pares por puesto).
- Puestos cuya mediana de la diferencia favorece a la vía asistida: 5 de 5; rango de esas medianas: de 1,79 a 2,98 min.
- Intervalo bootstrap que remuestrea puestos en lugar de pares: de 2,28 a 2,79 min. Con tan pocos puestos el intervalo es inestable.

## Composición del tiempo de la vía manual

- Trámites manuales con el detalle por sección: 10.
- Medianas por trámite: secciones con soporte documental, 4,18 min; secciones sin soporte, 0,98 min; carga de documentos, 0,71 min; total, 5,97 min.
- Las secciones con soporte documental ocupan una mediana del 71 % del tiempo del trámite manual: es la parte que el prototipo puede tocar.

### Vía manual por grupo de secciones (minutos)

| Grupo de secciones | Trámites | Mediana | Mínimo | Máximo |
|---|---|---|---|---|
| Información básica | 10 | 1,40 | 1,20 | 1,68 |
| Información fiscal y tributaria | 10 | 1,04 | 0,78 | 2,32 |
| Información bancaria | 7 | 0,61 | 0,45 | 0,65 |
| Representantes, junta directiva y socios | 5 | 1,35 | 1,27 | 1,73 |
| Correcciones por devolución | 4 | 0,40 | 0,36 | 0,49 |
| Secciones sin soporte documental | 10 | 0,98 | 0,54 | 1,40 |
| Carga de documentos | 10 | 0,71 | 0,17 | 0,87 |
| Total del trámite | 10 | 5,97 | 3,38 | 7,40 |

Un grupo con un solo trámite no se muestra.

## Qué se puede decir y qué no

- Se puede decir: en el piloto, con documentos sintéticos y en condiciones controladas, la vía asistida tomó menos tiempo que la manual en los pares válidos, y la diferencia observada es la que se informa arriba.
- No se puede decir: que el prototipo reduce el tiempo en la operación, ni cuánto. Faltan el orden balanceado, más pares, documentos con el aspecto de los reales y la medición del paso de los datos al formulario, que la vía asistida no incluye.
- La comparación con la línea base de la organización es solo descriptiva: los trámites de la línea base no son los del piloto.
