# Clasificación y extracción con el kit: denominadores e intervalos de Wilson

Kit de la medición (180 documentos sintéticos, versión 1 del prototipo). Sin errores, los intervalos bootstrap son degenerados (1,000 a 1,000) y no informan precisión; el intervalo de Wilson del 95 % se refiere a los documentos del generador y no demuestra certeza ni generalización.

## Clasificación del tipo de documento

| Real \ Asignada | RUT | Certificado de cámara | Certificación bancaria | Otro |
|---|---|---|---|---|
| RUT | 80 | 0 | 0 | 0 |
| Certificado de cámara | 0 | 40 | 0 | 0 |
| Certificación bancaria | 0 | 0 | 60 | 0 |
| Otro | 0 | 0 | 0 | 0 |

Bien clasificados: 180 de 180 (IC 95 % de Wilson: 0,979 a 1,000). La clase «otro» no tiene documentos en el kit.

## Extracción por grupo

| Grupo | Aciertos | Evaluados | Proporción | IC 95 % de Wilson |
|---|---|---|---|---|
| Campos simples | 1360 | 1360 | 1,000 | 0,997 a 1,000 |
| Personas de representantes y socios | 199 | 199 | 1,000 | 0,981 a 1,000 |
| Códigos de la casilla 53 | 236 | 236 | 1,000 | 0,984 a 1,000 |

Campos simples: aciertos sobre aciertos más falsos negativos, de las tablas por campo de oe4_extraccion.md. Personas y códigos: aciertos sobre los elementos esperados de la verdad de referencia.
