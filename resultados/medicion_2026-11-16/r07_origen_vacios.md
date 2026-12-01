# Origen de los vacíos de la vía manual y auditoría del lector (R07)

Formularios impresos de la vía manual: 40 (datos sintéticos del kit 3102). Vacíos en campos de lista: 92 en los trámites del análisis y 96 contando el par excluido. Regla registrada sin cambios (docs/medicion-2026-11-16-exactitud.md); esto la audita. Solo agregados.

## 1. ¿El formulario impreso también está vacío?

Segunda lectura con pdftotext (poppler), un motor distinto del lector del proyecto (pdfplumber).

- Validación: en los campos de lista en que el lector leyó un valor (44), la segunda lectura encuentra ese mismo valor en 44: actividad_principal_codigo 13 de 13; banco 9 de 9; ciudad 13 de 13; tipo_cuenta 9 de 9.
- En los 96 vacíos, la segunda lectura encuentra un valor de lista en 0: ninguno es un error del lector; el impreso también está vacío.

## 2. ¿El valor está guardado en la plataforma?

Con lo que el autor vio en pantalla (trámites revisados: 7).

| Origen | Vacíos (trámites del análisis) |
|---|---|
| vacío en el impreso, guardado en la plataforma | 16 |
| vacío en el impreso y en la plataforma | 0 |
| vacío en el impreso, sin revisar en pantalla | 76 |
| leído mal por el programa | 0 |

## 3. Patrones

| Sesión | Trámites | Trámites con vacíos | Vacíos |
|---|---|---|---|
| S01 | 10 | 9 | 32 |
| S02 | 10 | 5 | 20 |
| S03 | 9 | 6 | 20 |
| S04 | 10 | 6 | 20 |

- Vacíos por documento y tipo de persona (trámites del análisis): BANCO de persona jurídica 26, BANCO de persona natural 14, RUT de persona jurídica 26, RUT de persona natural 26.
- Documentos por campos de lista vacíos (todos los formularios): BANCO con 0 de 2 vacíos: 9, BANCO con 2 de 2 vacíos: 21, RUT con 0 de 2 vacíos: 13, RUT con 2 de 2 vacíos: 27. Documentos con un solo campo vacío de dos: 0.
- Trámites con certificación bancaria: listas del RUT y del banco vacías a la vez 21, con valor a la vez 9, mixtas 0.

| Fecha del RUT | Listas del RUT con valor | Listas del RUT vacías |
|---|---|---|
| Admitida por la plataforma | 4 | 14 |
| No admitida (más de 30 días) | 9 | 13 |

## 4. Conclusión

Con los datos de hoy, con los datos disponibles no se puede separar el formulario de la sesión.
Quedan 76 vacíos sin revisar en pantalla; con el censo (libro A1b) la conclusión se recalcula.

## 5. Segunda lectura independiente del autor (A5)

Pendiente: el autor transcribe a mano los campos comparados (plantilla A5), sin ver la salida del programa.
