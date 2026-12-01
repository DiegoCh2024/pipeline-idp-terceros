# Sensibilidades y denominadores de la exactitud de la vía manual (R08)

Misma comparación registrada (docs/medicion-2026-11-16-exactitud.md), con el mismo código; las variantes no la reemplazan. Concordancia de lo guardado en el ambiente de calidad con la verdad del kit 3102 (datos sintéticos). Solo agregados.

## Sensibilidades

| Comparación | Campos | Correctos | Vacíos | Distintos | Concordancia (IC 95 % de Wilson) | Prototipo correcto |
|---|---|---|---|---|---|---|
| Registrada (39 trámites) | 377 | 285 | 92 | 0 | 0,756 (0,710 a 0,797) | 377 |
| (a) Regla original de la ciudad, sin el ajuste de Bogotá | 377 | 283 | 92 | 2 | 0,751 (0,705 a 0,792) | 377 |
| (b) Con el par excluido (40 trámites) | 388 | 292 | 96 | 0 | 0,753 (0,707 a 0,793) | 388 |
| Solo el trámite del par excluido | 11 | 7 | 4 | 0 | 0,636 (0,354 a 0,848) | 11 |

El par excluido salió del análisis de tiempos por secciones de la vía manual sin anotar, no por la digitación.

## (c) Por sesión (descriptivo; cuatro gestores, sin inferencia entre ellos)

| Comparación | Campos | Correctos | Vacíos | Distintos | Concordancia (IC 95 % de Wilson) | Prototipo correcto |
|---|---|---|---|---|---|---|
| S01 | 101 | 69 | 32 | 0 | 0,683 (0,587 a 0,766) | 101 |
| S02 | 94 | 74 | 20 | 0 | 0,787 (0,694 a 0,858) | 94 |
| S03 | 87 | 67 | 20 | 0 | 0,770 (0,671 a 0,846) | 87 |
| S04 | 95 | 75 | 20 | 0 | 0,789 (0,697 a 0,859) | 95 |

## (d) Denominadores

Kit de la medición (lo que evalúa la extracción del prototipo):

| Documento | Documentos | Campos con valor en la verdad |
|---|---|---|
| RUT | 80 | 720 |
| Certificado de cámara | 40 | 280 |
| Certificación bancaria | 60 | 360 |
| **Total** | 180 | 1360 |

Comparación con la vía manual (trámites del análisis):

| Documento | Documentos | Campos que aplican | Ausentes por construcción | Excluidos por regla | Comparados |
|---|---|---|---|---|---|
| RUT | 39 | 234 | 0 | 22 | 212 |
| Certificado de cámara | 20 | 20 | 0 | 0 | 20 |
| Certificación bancaria | 29 | 145 | 0 | 0 | 145 |
| **Total** | 88 | 399 | 0 | 22 | 377 |

Comparación con el par excluido:

| Documento | Documentos | Campos que aplican | Ausentes por construcción | Excluidos por regla | Comparados |
|---|---|---|---|---|---|
| RUT | 40 | 240 | 0 | 22 | 218 |
| Certificado de cámara | 20 | 20 | 0 | 0 | 20 |
| Certificación bancaria | 30 | 150 | 0 | 0 | 150 |
| **Total** | 90 | 410 | 0 | 22 | 388 |

Campos que aplican: los de la regla para cada tipo de documento. Ausente por construcción: la verdad del documento no trae el campo. Excluido por regla: la fecha del RUT que la plataforma no admitía (más de 30 días) el día de la sesión.
