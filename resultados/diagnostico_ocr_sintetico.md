# Diagnóstico del OCR con documentos sintéticos

**No es una calibración.** No se cambió ningún parámetro ni ninguna regla: se corrieron los extractores como están, sobre documentos sintéticos degradados, y se contaron los aciertos contra la verdad conocida. Los documentos se generaron con la semilla 2026, 10 terceros, y los mismos terceros se degradaron en las dos modalidades. No quedan guardados en disco. Este informe no trae ningún valor de documento.

## Escaneo simulado (10 terceros)

### Aciertos por campo

| Campo | Casos | Aciertos |
|---|---|---|
| banco.banco | 10 | 10 |
| banco.id_titular | 10 | 10 |
| banco.numero_cuenta | 10 | 10 |
| banco.tipo_cuenta | 10 | 10 |
| banco.titular | 10 | 10 |
| rut.dv | 10 | 2 |
| rut.nit | 10 | 0 |
| rut.nombre | 10 | 0 |
| rut.tipo_persona | 10 | 10 |

### Estado que devolvió el extractor

| Documento | Estado | Casos |
|---|---|---|
| rut | OK_OCR | 10 |
| camara | PENDIENTE_OCR | 9 |
| banco | OK | 10 |

### Confianza media del documento (solo los casos en que el extractor la informa)

| Documento | Casos con dato | Mínima | Mediana | Máxima |
|---|---|---|---|---|
| rut | 10 | 93.4 | 94.2 | 94.6 |
| banco | 10 | 95.1 | 95.6 | 95.9 |

## Fotografía simulada (10 terceros)

### Aciertos por campo

| Campo | Casos | Aciertos |
|---|---|---|
| banco.banco | 10 | 0 |
| banco.id_titular | 10 | 0 |
| banco.numero_cuenta | 10 | 0 |
| banco.tipo_cuenta | 10 | 0 |
| banco.titular | 10 | 0 |
| rut.dv | 10 | 1 |
| rut.nit | 10 | 0 |
| rut.nombre | 10 | 0 |
| rut.tipo_persona | 10 | 5 |

### Estado que devolvió el extractor

| Documento | Estado | Casos |
|---|---|---|
| rut | OCR_BAJA_CONFIANZA | 5 |
| rut | OK_OCR | 5 |
| camara | PENDIENTE_OCR | 9 |
| banco | OCR_BAJA_CONFIANZA | 10 |

### Confianza media del documento (solo los casos en que el extractor la informa)

| Documento | Casos con dato | Mínima | Mediana | Máxima |
|---|---|---|---|---|
| rut | 10 | 20.5 | 59.5 | 93.3 |
| banco | 10 | 16.3 | 18.3 | 21.4 |

## Límites: qué no se puede concluir con estos documentos

1. **El RUT escaneado no mide la calidad del OCR.** El camino OCR del RUT recorta la casilla del NIT de una posición fija de la página, calibrada con la plantilla real de la DIAN. El RUT sintético es texto plano y no tiene esa plantilla, así que los fallos de NIT y de dígito de verificación no se pueden atribuir a la lectura del OCR. El nombre también falla aun con confianza alta, y este diagnóstico no separa si se debe a la plantilla o al extractor.
2. **La cámara de comercio no tiene camino OCR.** Un escaneo queda en `PENDIENTE_OCR` y pide digitación manual. Es una limitación declarada del alcance, no una calibración pendiente.
3. **El umbral de confianza no se puede ajustar con estos documentos.** Está en 60 para el RUT y en 60 para la certificación bancaria. En rut (fotografía simulada) hay documentos a ambos lados del umbral, pero su acierto no se puede relacionar con la confianza: en el RUT el NIT falla en todos los casos (límite 1), y en el resto de los documentos no hay casos cerca. Ajustarlo exige escaneos reales y, según el protocolo de evaluación, en la fase de evaluación se reporta la distribución de la confianza y no se cambia el umbral.
4. **La degradación la eligió el autor** (rotación, desenfoque y compresión). Puede ser más dura o más suave que la de escaneos y fotografías reales, y los documentos sintéticos de texto plano no reproducen la variedad de plantillas reales.
5. **La muestra es pequeña** (10 terceros): se informan conteos, no proporciones con intervalo.

## Entorno

- Python: 3.13.0
- Tesseract: tesseract v5.5.3.20260724 (idiomas: eng, osd, spa)
- poppler: pdftoppm version 26.09.0
