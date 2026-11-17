# Tamaño del conjunto de prueba

Semiamplitud del intervalo de Wilson del 95 % según el número de documentos, con una exactitud supuesta de 0,90 (el criterio de decisión de la Tabla 5) y de 0,95. El documento es la unidad, porque los campos de un mismo documento no son independientes. Cuenta de diseño: no usa ningún dato.

| Documentos | Semiamplitud con 0,90 | Semiamplitud con 0,95 | Por tipo, si se reparten en tres | Semiamplitud por tipo con 0,90 |
|---|---|---|---|---|
| 30 | 0,111 | 0,089 | 10 | 0,193 |
| 50 | 0,085 | 0,067 | 16 | 0,153 |
| 75 | 0,069 | 0,053 | 25 | 0,122 |
| 100 | 0,060 | 0,045 | 33 | 0,105 |
| 150 | 0,048 | 0,036 | 50 | 0,085 |
| 200 | 0,042 | 0,031 | 66 | 0,074 |
| 300 | 0,034 | 0,025 | 100 | 0,060 |
| 500 | 0,026 | 0,019 | 166 | 0,046 |

Menor número de documentos con una semiamplitud de 0,05 o menos: 141 con 0,90 y 83 con 0,95.
Con una semiamplitud de 0,03 o menos: 388 con 0,90 y 215 con 0,95.

Contar documentos y no campos es conservador: el intervalo real, por bootstrap sobre los documentos, queda entre este y el que darían los campos como si fueran independientes.
