# Rango intercuartil de los tiempos y Wilson de la exactitud manual

Generado por `scripts/evaluacion/ric_y_wilson.py` a partir de la hoja de captura de la medición del 16 de noviembre. Cada mediana reproduce la de `sensibilidad.json`. Q1 y Q3 con interpolación lineal (numpy.percentile, método 'linear'); minutos.

| Grupo | Pares | Manual: mediana (Q1 a Q3) | Asistida: mediana (Q1 a Q3) | Diferencia: mediana (Q1 a Q3) |
|---|---|---|---|---|
| Todos los pares | 39 | 5,47 (2,83 a 6,64) | 3,78 (2,00 a 4,27) | 1,52 (-0,07 a 3,42) |
| Estrato E1 | 10 | 2,34 (2,23 a 2,51) | 3,31 (2,15 a 4,54) | -0,88 (-2,07 a 0,44) |
| Estrato E2 | 9 | 3,37 (3,20 a 3,45) | 3,23 (1,92 a 3,78) | -0,03 (-0,35 a 1,40) |
| Estrato E3 | 10 | 6,42 (6,22 a 6,65) | 3,70 (2,39 a 4,22) | 2,93 (2,57 a 4,37) |
| Estrato E4 | 10 | 7,57 (6,75 a 7,70) | 4,09 (3,43 a 4,25) | 3,44 (2,77 a 4,12) |
| Personas naturales (E1 y E2) | 19 | 2,68 (2,34 a 3,34) | 3,23 (1,92 a 4,12) | -0,10 (-1,48 a 0,87) |
| Personas jurídicas (E3 y E4) | 20 | 6,64 (6,37 a 7,63) | 3,95 (2,93 a 4,28) | 3,42 (2,56 a 4,27) |

| Grupo de secciones de la vía manual | Trámites | Mediana (Q1 a Q3) |
|---|---|---|
| Información básica | 39 | 1,40 (1,24 a 1,57) |
| Información fiscal y tributaria | 39 | 1,22 (1,04 a 1,43) |
| Información bancaria | 39 | 0,88 (0,26 a 0,95) |
| Representantes, junta directiva y socios | 20 | 2,91 (2,46 a 3,45) |
| Secciones sin soporte documental | 39 | 1,95 (1,67 a 2,33) |
| Carga de documentos | 39 | 1,05 (0,90 a 1,19) |
| Total del trámite | 39 | 8,50 (5,48 a 10,22) |

Formulario completo de la vía manual: mediana 8,50 min (5,48 a 10,22), 39 trámites.

Exactitud de lo guardado por los gestores: 285 de 377 campos, 75,60 %; intervalo de Wilson del 95 %: 71,02 a 79,66 %.
