# Clasificación del tipo de documento (Tabla G2)

Cascada de las validaciones de tipo de los extractores del prototipo congelado (RUT, luego cámara de comercio, luego certificación bancaria; si ninguna acepta, «otro»), fijada antes de ver los documentos.

- Documentos: 180.
- F1 macro: 1,000, intervalo bootstrap del 95 % de 1,000 a 1,000.
- Criterio fijado de antemano: F1 macro de 0,90 o más en PDF con texto: cumple.

## Por clase

| Clase | Documentos | Precision | Recall | F1 |
|---|---|---|---|---|
| RUT | 80 | 1,000 | 1,000 | 1,000 |
| Certificado de cámara | 40 | 1,000 | 1,000 | 1,000 |
| Certificación bancaria | 60 | 1,000 | 1,000 | 1,000 |
| Otro | 0 | — | — | — |

## Matriz de confusión

| Real \ Predicha | RUT | Certificado de cámara | Certificación bancaria | Otro |
|---|---|---|---|---|
| RUT | 80 | 0 | 0 | 0 |
| Certificado de cámara | 0 | 40 | 0 | 0 |
| Certificación bancaria | 0 | 0 | 60 | 0 |
| Otro | 0 | 0 | 0 | 0 |

## Por fuente

| Fuente | Documentos | F1 macro (IC del 95 %) |
|---|---|---|
| PDF con texto | 180 | 1,000 (1,000 a 1,000) |

El F1 macro promedia las clases que tienen documentos reales. Este informe no trae valores ni códigos de documento.
