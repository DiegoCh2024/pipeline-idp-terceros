# Prototipo frente al procesamiento manual (OE4)

Cada campo de cada documento es un par (prototipo, manual), con acierto o fallo frente a la verdad de referencia y las mismas reglas de comparación de la evaluación. Prueba de McNemar exacta, bilateral, sobre los pares discordantes. Pruebas realizadas: 2 (el conjunto y los campos de alto riesgo).

- Documentos comparados: 88.
- Campos con valor en el documento y sin fila de digitación manual, que no se comparan: 22.

### Todos los campos comparados

- Pares comparados: 377, de 88 documentos.

| | Manual acierta | Manual falla |
|---|---|---|
| **Prototipo acierta** | 285 | 92 |
| **Prototipo falla** | 0 | 0 |

- Exactitud del prototipo: 1,000; del procesamiento manual: 0,756.
- Diferencia (prototipo menos manual): 0,244; intervalo bootstrap del 95 % sobre los documentos: 0,205 a 0,281.
- McNemar exacta sobre los 92 pares discordantes: p = 0,0000. La diferencia es significativa (α = 0,05) a favor del prototipo.

### Campos de alto riesgo

- Pares comparados: 58, de 29 documentos.

| | Manual acierta | Manual falla |
|---|---|---|
| **Prototipo acierta** | 58 | 0 |
| **Prototipo falla** | 0 | 0 |

- Exactitud del prototipo: 1,000; del procesamiento manual: 1,000.
- Diferencia (prototipo menos manual): 0,000; intervalo bootstrap del 95 % sobre los documentos: 0,000 a 0,000.
- McNemar exacta sobre los 0 pares discordantes: p = 1,0000. No hay pares discordantes: no hay diferencia que contrastar.

### Por campo (descriptivo, sin contraste)

| Campo | Pares | Ambos aciertan | Solo el prototipo | Solo lo manual | Ambos fallan |
|---|---|---|---|---|---|
| actividad_principal_codigo | 39 | 13 | 26 | 0 | 0 |
| banco | 29 | 9 | 20 | 0 | 0 |
| ciudad | 39 | 13 | 26 | 0 | 0 |
| correo_electronico | 39 | 39 | 0 | 0 | 0 |
| direccion_principal | 39 | 39 | 0 | 0 | 0 |
| fecha_expedicion | 49 | 49 | 0 | 0 | 0 |
| fecha_generacion_documento | 17 | 17 | 0 | 0 | 0 |
| nombre_titular | 29 | 29 | 0 | 0 | 0 |
| numero_cuenta | 29 | 29 | 0 | 0 | 0 |
| telefono_1 | 39 | 39 | 0 | 0 | 0 |
| tipo_cuenta | 29 | 9 | 20 | 0 | 0 |

## Notas

- Lo manual es lo que quedó digitado en el sistema para esos mismos documentos. Un dato que se actualizó después del documento no es un error de digitación: esos campos se dejan fuera de la hoja antes de comparar.
- Los campos de un mismo documento no son independientes; por eso el intervalo remuestrea documentos. La prueba de McNemar los trata como independientes, de modo que su valor p es aproximado.
- Este informe no trae valores ni códigos de documento.
