# Ejemplos de entrada y salida (datos sintéticos)

Un trámite de una persona jurídica sintética, pagado por transferencia, de punta a punta con la versión 1 del prototipo. Los
documentos llevan la leyenda de documento sintético y ningún dato es real. Se regeneran idénticos con
`python scripts/evaluacion/con_version_1.py scripts/evaluacion/ejemplos_sinteticos.py` (semilla 2026, fecha de referencia 8 de noviembre de 2026).

| Archivo | Qué es |
|---|---|
| `ejemplo_rut.pdf` | RUT sintético (entrada) |
| `ejemplo_camara_de_comercio.pdf` | Certificado de existencia y representación legal sintético (entrada) |
| `ejemplo_certificacion_bancaria.pdf` | Certificación bancaria sintética (entrada) |
| `ejemplo_rut.json`, `ejemplo_camara_de_comercio.json`, `ejemplo_certificacion_bancaria.json` | Lo que extrae la versión 1 de cada documento: cada campo con su valor, su categoría y su confianza |
| `paquete_listas_restrictivas.json` | Paquete para la consulta en listas restrictivas: el tercero y sus personas relacionadas |
| `paquete_erp.json` | Paquete para el maestro de terceros del ERP: datos del tercero, responsabilidades tributarias, pago y origen de cada campo |

Los dos paquetes cumplen los esquemas de `docs/esquemas/`. El paquete para el ERP sale con alertas porque el número de cuenta se lee
con una confianza menor que el umbral: es un campo de alto riesgo que confirma una persona. El significado de cada campo está en
`docs/diccionario-campos.md`.
