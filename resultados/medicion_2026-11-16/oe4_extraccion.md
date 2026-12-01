# Evaluación de la extracción (OE4)

Criterio fijado de antemano: F1 de 0,90 o más en PDF con texto. Intervalos del 95 % por bootstrap sobre los documentos (2000 remuestreos, semilla 2026) y de Wilson para la exactitud.

El F1 de cada estrato y el global son micro: suman los verdaderos positivos, los falsos positivos y los falsos negativos de todos los campos simples y calculan Precision, Recall y F1 sobre esas sumas. Un valor correcto es un verdadero positivo; un valor distinto, un falso positivo y un falso negativo; un campo que el documento trae y no se extrajo, un falso negativo; uno extraído que el documento no trae, un falso positivo; y un campo vacío en la verdad y en lo extraído no cuenta.

Parámetros: hash `11e225a84396d2c7`.

## Por estrato

| Documento | Fuente | Documentos | Campos | Exactitud (IC) | Precision | Recall | F1 (IC) | CER (IC) | WER (IC) | Criterio |
|---|---|---|---|---|---|---|---|---|---|---|
| Certificado de cámara | PDF con texto | 40 | 280 | 1,000 (0,986 a 1,000) | 1,000 | 1,000 | 1,000 (1,000 a 1,000) | 0,000 (0,000 a 0,000) | 0,000 (0,000 a 0,000) | cumple |
| Certificación bancaria | PDF con texto | 60 | 360 | 1,000 (0,989 a 1,000) | 1,000 | 1,000 | 1,000 (1,000 a 1,000) | 0,000 (0,000 a 0,000) | 0,000 (0,000 a 0,000) | cumple |
| RUT | PDF con texto | 80 | 720 | 1,000 (0,995 a 1,000) | 1,000 | 1,000 | 1,000 (1,000 a 1,000) | 0,000 (0,000 a 0,000) | 0,000 (0,000 a 0,000) | cumple |

## Global por fuente

| Fuente | Documentos | Campos | F1 (IC) | CER (IC) | Criterio |
|---|---|---|---|---|---|
| PDF con texto | 180 | 1360 | 1,000 (1,000 a 1,000) | 0,000 (0,000 a 0,000) | cumple |

## Por campo crítico

Sin intervalo: con tan pocos documentos por campo un intervalo diría más de lo que los datos sostienen.

### Certificado de cámara, pdf con texto

| Campo | Aciertos | Falsos positivos | Falsos negativos | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| camara_comercio_emisora | 40 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| ciiu_principal | 40 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| fecha_expedicion | 40 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| matricula_no | 40 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| nit | 40 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| razon_social | 40 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| ultimo_ano_renovado | 40 | 0 | 0 | 1,000 | 1,000 | 1,000 |

### Certificación bancaria, pdf con texto

| Campo | Aciertos | Falsos positivos | Falsos negativos | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| banco | 60 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| fecha_expedicion | 60 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| nombre_titular | 60 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| numero_cuenta | 60 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| numero_identificacion_titular | 60 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| tipo_cuenta | 60 | 0 | 0 | 1,000 | 1,000 | 1,000 |

### RUT, pdf con texto

| Campo | Aciertos | Falsos positivos | Falsos negativos | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| actividad_principal_codigo | 80 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| ciudad | 80 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| correo_electronico | 80 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| direccion_principal | 80 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| dv | 80 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| fecha_generacion_documento | 80 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| nit | 80 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| nombre_completo | 40 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| razon_social | 40 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| telefono_1 | 80 | 0 | 0 | 1,000 | 1,000 | 1,000 |

## Campos de lista

Se evalúan como conjuntos: el orden no importa; un elemento de la verdad que no se extrajo es un falso negativo, uno extraído que no está en la verdad es un falso positivo, y una identificación o un código distinto cuenta como ambos. Las personas se emparejan por número de identificación (solo dígitos); el nombre no entra en esta medida. Un documento sin elementos en la verdad ni en lo extraído no cuenta. Estas listas no entran en el F1 global.

| Lista | Documento | Fuente | Documentos | Esperados | Extraídos | Aciertos | Precision | Recall | F1 (IC) |
|---|---|---|---|---|---|---|---|---|---|
| Representantes y socios | Certificado de cámara | PDF con texto | 40 | 71 | 71 | 71 | 1,000 | 1,000 | 1,000 (1,000 a 1,000) |
| Representantes y socios | RUT | PDF con texto | 40 | 128 | 128 | 128 | 1,000 | 1,000 | 1,000 (1,000 a 1,000) |
| Casilla 53 del RUT | RUT | PDF con texto | 80 | 236 | 236 | 236 | 1,000 | 1,000 | 1,000 (1,000 a 1,000) |

## Errores más frecuentes

Total de errores: 0. La causa es una clasificación automática (escaneado → OCR; plantilla que no está en el kit, según el campo `plantilla_en_kit` o, si falta, el emisor → plantilla nueva; el resto → regla) que el autor confirma al revisarla.

| # | Documento | Campo | Clase de error | Fuente | Causa probable | Veces |
|---|---|---|---|---|---|---|

## Notas

- La unidad que se remuestrea es el documento, no el campo: los campos de un mismo documento no son independientes.
- Un intervalo ancho es un resultado: con n pequeño no se puede afirmar más de lo que dice el intervalo.
- Los casos que antes se probaron con OCR simulado se marcan aparte en el informe final.
