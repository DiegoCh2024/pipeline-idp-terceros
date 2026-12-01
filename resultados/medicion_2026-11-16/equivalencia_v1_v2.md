# Equivalencia de las versiones 1 y 2 con los documentos de la medición de tiempos

Kit `sinteticos_kit_medicion_2026-11-08`, fecha de referencia 2026-11-16. Versión 1: `evaluacion-congelada` (60406eb); versión 2: `evaluacion-congelada-v2` (fe7608d). Comprobación del código, no una medición nueva con personas.

Archivos del prototipo que cambian entre las dos versiones: `Pipeline_IDP_Terceros.ipynb`, `src/idp_terceros/certificacion_bancaria.py`.

- Documentos del kit: 80 RUT, 40 certificados de cámara y 60 certificaciones bancarias.
- RUT y certificados de cámara: su código es idéntico en las dos versiones.
- Certificaciones bancarias: 60 de 60 dan exactamente la misma salida en las dos versiones.
- Estados de la versión 2 en esas certificaciones: OK.
