# Exactitud de la digitación en la medición del 16 de noviembre de 2026

Regla, desviación y precisiones fijadas antes de comparar: `docs/medicion-2026-11-16-exactitud.md`. Documentos del kit del 8 de noviembre (semilla 3102); verdad de referencia del generador. Lo digitado es lo que quedó guardado en el ambiente de calidad, leído de los formularios impresos de la plataforma. El prototipo es el código congelado de la versión 1, la de la medición de tiempos, sin revisión humana.

- Formularios leídos: 40; sin emparejar con el kit: 0.
- Trámites del análisis: 39 (los de la vía manual de los pares analizados); el par que salió del análisis de tiempos se informa aparte (1 trámite).
- Fechas del RUT que no se comparan porque la plataforma no admitía un RUT de más de 30 días el 2026-11-16: 22 (de todos los trámites).
- Trámites con la región registrada y la ciudad vacía: 27.
- Trámites con un suplente registrado como persona de contacto (sin identificación): 10.
- Trámites con una fila de suplente agregada y sin datos: 7.
- Ciudades reconocidas por su componente, un ajuste posterior a ver los resultados (la lista de la plataforma dice «Bogotá» y el kit «Bogotá, D.C.»; con la regla tal como se registró contarían como valores distintos): 2.

## Lo digitado frente a la verdad

- Campos comparados: 377. Correctos: 285; omisiones (campo vacío): 92; valores distintos: 0.
- Exactitud de lo digitado: 0,756 (Wilson del 95 %: 0,710 a 0,797). El prototipo acierta 377 de esos 377 campos.

| Documento | Campo | Clase | Campos | Correctos | Omisiones | Distintos | Exactitud | Prototipo correcto |
|---|---|---|---|---|---|---|---|---|
| RUT | direccion_principal | escrito | 39 | 39 | 0 | 0 | 1,000 | 39 |
| RUT | ciudad | lista | 39 | 13 | 26 | 0 | 0,333 | 39 |
| RUT | correo_electronico | escrito | 39 | 39 | 0 | 0 | 1,000 | 39 |
| RUT | telefono_1 | escrito | 39 | 39 | 0 | 0 | 1,000 | 39 |
| RUT | actividad_principal_codigo | lista | 39 | 13 | 26 | 0 | 0,333 | 39 |
| RUT | fecha_generacion_documento | fecha | 17 | 17 | 0 | 0 | 1,000 | 17 |
| Certificación bancaria | banco | lista | 29 | 9 | 20 | 0 | 0,310 | 29 |
| Certificación bancaria | nombre_titular | escrito | 29 | 29 | 0 | 0 | 1,000 | 29 |
| Certificación bancaria | tipo_cuenta | lista | 29 | 9 | 20 | 0 | 0,310 | 29 |
| Certificación bancaria | numero_cuenta | escrito | 29 | 29 | 0 | 0 | 1,000 | 29 |
| Certificación bancaria | fecha_expedicion | fecha | 29 | 29 | 0 | 0 | 1,000 | 29 |
| Certificado de cámara | fecha_expedicion | fecha | 20 | 20 | 0 | 0 | 1,000 | 20 |

### Por clase de campo

| Clase | Campos | Correctos | Omisiones | Distintos | Exactitud (Wilson 95 %) |
|---|---|---|---|---|---|
| escrito | 175 | 175 | 0 | 0 | 1,000 (0,979 a 1,000) |
| lista | 136 | 44 | 92 | 0 | 0,324 (0,251 a 0,406) |
| fecha | 66 | 66 | 0 | 0 | 1,000 (0,945 a 1,000) |

### Por sesión (descriptivo: cuatro gestores, sin inferencia entre gestores)

| Sesión | Campos | Correctos | Omisiones | Distintos | Exactitud |
|---|---|---|---|---|---|
| S01 | 101 | 69 | 32 | 0 | 0,683 |
| S02 | 94 | 74 | 20 | 0 | 0,787 |
| S03 | 87 | 67 | 20 | 0 | 0,770 |
| S04 | 95 | 75 | 20 | 0 | 0,789 |

## Prototipo frente a lo digitado, en los mismos campos (Tabla G5)

- Pares comparados: 377, de 88 documentos.

| | Lo digitado acierta | Lo digitado falla |
|---|---|---|
| **Prototipo acierta** | 285 | 92 |
| **Prototipo falla** | 0 | 0 |

- Exactitud del prototipo: 1,000; de lo digitado: 0,756.
- Diferencia (prototipo menos lo digitado): 0,244; intervalo bootstrap del 95 % sobre los documentos: 0,205 a 0,281.
- McNemar exacta sobre los pares discordantes: p = 0,0000. Los campos de un mismo documento, y los documentos de un mismo gestor, no son independientes: el valor p es aproximado y el resultado se lee de forma descriptiva.

## Personas relacionadas (personas jurídicas, por trámite)

- Trámites: 20. Personas en los documentos: 63.
- Digitadas con su identificación: 20; correctas: 20. Trámites con una sola persona digitada o ninguna: 20.
- Extraídas por el prototipo: 63; correctas: 63.

## Par que salió del análisis de tiempos (aparte)

- Campos: 11; correctos: 7; omisiones: 4; distintos: 0.

## Notas

- Una omisión es un campo que el documento trae y que no quedó guardado; un valor distinto es un dato guardado que no coincide con el documento. La regla cuenta los dos como fallos; no significan lo mismo: la omisión puede venir de la sesión cronometrada o del formulario, y el valor distinto es un error de transcripción o de selección.
- Los documentos son sintéticos y de texto plano, y la sesión fue observada en un ambiente de pruebas: esta exactitud no es la de la operación ni la de documentos reales.
- Este informe no trae valores ni códigos de documento.
