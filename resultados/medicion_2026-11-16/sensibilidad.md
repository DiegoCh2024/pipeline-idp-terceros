# Medición de tiempos: análisis de sensibilidad

Complementa `oe4_tiempos_sus.md`. Solo agregados: ningún código de sesión ni de par, y ninguna fila por gestor. Los tiempos son de la vía manual en las secciones con soporte documental y del total de la vía asistida.

Pares en el análisis principal: 39; excluidos por la hoja de apuntes: 1; incompletos: 0.

### Análisis principal

- Pares: 39. Mediana de la vía manual: 5,47 min; de la asistida: 3,78 min.
- Mediana de la diferencia: 1,52 min, intervalo bootstrap del 95 % 0,78 a 2,67.
- Pares en que la vía asistida ahorra tiempo: 69 %.
- Wilcoxon (aproximación normal), sin ajustar: p = 0,0003; r = 0,58.

### Sin la sesión en que el gestor dejó de revisar los campos señalados en la vía asistida

- Pares: 29. Mediana de la vía manual: 6,18 min; de la asistida: 3,97 min.
- Mediana de la diferencia: 1,42 min, intervalo bootstrap del 95 % -0,10 a 2,57.
- Pares en que la vía asistida ahorra tiempo: 59 %.
- Wilcoxon (aproximación normal), sin ajustar: p = 0,0154; r = 0,45.

### Con los pares excluidos, su vía manual como cota inferior

- Pares: 40 (los 39 del análisis y 1 excluido, con la vía manual igual a la suma de sus secciones con soporte documental que sí se anotaron: subestima su tiempo).
- Mediana de la diferencia: 1,47 min, intervalo bootstrap del 95 % 0,70 a 2,62. Hodges-Lehmann: 1,58 min (0,77 a 2,39).
- Wilcoxon (aproximación normal), sin ajustar: p = 0,0005; r = 0,55.

### Hodges-Lehmann

| Pares | n | Estimación | IC 95 % |
|---|---|---|---|
| Análisis principal | 39 | 1,70 | 0,91 a 2,46 |
| Sin la sesión en que el gestor dejó de revisar los campos señalados en la vía asistida | 29 | 1,16 | 0,26 a 2,04 |

### Métodos de los intervalos

- Mediana de la diferencia (manual menos asistida): intervalo bootstrap percentil del 95 %, remuestreando los pares (cada par aporta su diferencia), 2000 remuestreos con semilla 2026; los percentiles 2,5 y 97,5 se toman con interpolación lineal (estadistica.bootstrap). El mismo método se usa por tipo de persona y con los pares excluidos como cota inferior.
- Hodges-Lehmann: la mediana de los n(n + 1)/2 promedios de Walsh de las diferencias; su intervalo del 95 % es por aproximación normal: con los m promedios ordenados, c = ⌊m/2 − 1,96·√(n(n + 1)(2n + 1)/24)⌋ y el intervalo va del promedio c + 1 al m − c, sin corrección por empates ni por continuidad.
- Wilcoxon de rangos con signo, bilateral, sin las diferencias nulas: exacta con n ≤ 25 y sin empates; si no, aproximación normal con corrección por empates y por continuidad. r = |Z|/√n. El valor p y r se informan sin ajustar por comparaciones múltiples.
- Prueba de signos entre sesiones: binomial exacta bilateral (p = 0,5) sobre las medianas por sesión distintas de cero. Reemplaza al bootstrap que remuestrea sesiones (en oe4_tiempos_sus.md), que con cuatro sesiones solo admite 35 remuestreos distintos.

### Diferencia mínima de interés y meta

- Diferencia mínima de interés (Δ), fijada antes del piloto: 2 minutos por trámite. Pares con una diferencia de al menos Δ: 19 de 39. Límite inferior del intervalo de la mediana de la diferencia: 0,78 min, que no supera Δ: el ahorro observado no alcanza la relevancia práctica fijada de antemano.
- Meta de la vía asistida: de 1,0 a 1,5 minutos por formulario. Mediana observada: 3,78 min, fuera de la meta.

### Por estrato (descriptivo)

| Estrato | Pares | Mediana manual | Mediana asistida | Mediana de la diferencia | Pares que ahorran |
|---|---|---|---|---|---|
| E1, persona natural, solo RUT | 10 | 2,34 | 3,31 | -0,88 | 3 de 10 |
| E2, persona natural, RUT y certificación bancaria | 9 | 3,37 | 3,23 | -0,03 | 4 de 9 |
| E3, persona jurídica, 1 o 2 personas relacionadas | 10 | 6,42 | 3,70 | 2,93 | 10 de 10 |
| E4, persona jurídica, 4 o más personas relacionadas | 10 | 7,57 | 4,09 | 3,44 | 10 de 10 |

### Por tipo de persona (exploratorio)

Los estratos se planificaron; la comparación por tipo de persona se decidió después de ver los datos. De las sesiones solo se informa cuántas tienen una mediana a favor de la vía asistida y el rango de esas medianas.

| Tipo de persona | Pares | Mediana de la diferencia | Intervalo bootstrap del 95 % | Pares que ahorran | Sesiones a favor | Rango de las medianas por sesión |
|---|---|---|---|---|---|---|
| Persona natural (E1 y E2) | 19 | -0,10 | -1,33 a 0,78 | 37 % | 1 de 4 | -1,63 a 1,35 |
| Persona jurídica (E3 y E4) | 20 | 3,42 | 2,62 a 4,20 | 100 % | 4 de 4 | 2,57 a 4,47 |

### Antes y después de la pausa (descriptivo)

| Momento de la sesión | Pares | Mediana manual | Mediana asistida | Mediana de la diferencia | Pares que ahorran |
|---|---|---|---|---|---|
| antes de la pausa | 20 | 3,48 | 3,79 | 1,33 | 12 de 20 |
| después de la pausa | 19 | 6,25 | 3,78 | 2,53 | 15 de 19 |

Los estratos no se reparten igual entre las dos mitades de cada sesión, así que esta comparación mezcla el efecto del momento de la sesión con el del tipo de trámite.

### Composición del tiempo de la vía manual

- Medianas por trámite: secciones con soporte documental, 5,47 min; sin soporte, 1,95 min; carga de documentos, 1,05 min; formulario completo, 8,50 min.
- Las secciones con soporte documental ocupan una mediana del 62 % del tiempo del trámite manual.

| Grupo de secciones | Trámites | Mediana | Mínimo | Máximo |
|---|---|---|---|---|
| Información básica | 39 | 1,40 | 1,05 | 1,83 |
| Información fiscal y tributaria | 39 | 1,22 | 0,78 | 1,70 |
| Información bancaria | 39 | 0,88 | 0,20 | 1,28 |
| Representantes, junta directiva y socios | 20 | 2,91 | 2,02 | 3,93 |
| Secciones sin soporte documental | 39 | 1,95 | 1,38 | 2,83 |
| Carga de documentos | 39 | 1,05 | 0,75 | 1,92 |
| Total del trámite | 39 | 8,50 | 4,17 | 12,30 |

### Alertas de la vía asistida

- Trámites asistidos: 40; con las alertas anotadas: 7; con al menos una alerta: 4; campos corregidos por el gestor, en total: 0.

