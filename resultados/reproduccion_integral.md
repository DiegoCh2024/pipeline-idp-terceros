# Reproducción integral desde una copia limpia

Commit reproducido: `58f74fc78b`; código del prototipo igual a la etiqueta `evaluacion-congelada`. Generado por scripts/evaluacion/reproducir_todo.py en una copia limpia del repositorio, sin datos de este equipo.

Kit armado con el código del commit `1360a91` (gemelo público de `d1ba2e0`, con el mismo código).

## Pasos

| Paso | Comando | Segundos |
|---|---|---|
| Kit de la medición con el código con que se armó | `python scripts/evaluacion/armar_kit_medicion.py <copia limpia>\sinteticos_kit_medicion_2026-11-08 --semilla 3102 --hoy 2026-11-08` | 23,0 |
| Verdad de referencia y PDF por documento | `python scripts/evaluacion/verdad_desde_kit.py <copia limpia>\sinteticos_kit_medicion_2026-11-08 --pdfs <copia limpia>\sinteticos_kit_medicion_2026-11-08\6_pdfs_por_doc_id` | 3,5 |
| Casilla 53 en la verdad | `python scripts/evaluacion/verdad_desde_kit.py <copia limpia>\sinteticos_kit_medicion_2026-11-08 --casilla-53` | 2,5 |
| Extracción con la versión 1 | `python <código de la versión 1>\scripts\evaluar_oe4.py extraer <copia limpia>\sinteticos_kit_medicion_2026-11-08\3_hoja_de_captura.xlsx <copia limpia>\sinteticos_kit_medicion_2026-11-08\6_pdfs_por_doc_id <copia limpia>\sinteticos_kit_medicion_2026-11-08\8_json_prototipo_v1` | 15,9 |
| Clasificación | `python scripts/evaluacion/evaluar_clasificacion.py <copia limpia>\sinteticos_kit_medicion_2026-11-08\3_hoja_de_captura.xlsx <copia limpia>\sinteticos_kit_medicion_2026-11-08\6_pdfs_por_doc_id --salida resultados/medicion_2026-11-16/oe4_clasificacion.md` | 19,8 |
| Extracción (métricas) | `python scripts/evaluacion/evaluar_extraccion.py <copia limpia>\sinteticos_kit_medicion_2026-11-08\3_hoja_de_captura.xlsx <copia limpia>\sinteticos_kit_medicion_2026-11-08\8_json_prototipo_v1 --salida resultados/medicion_2026-11-16/oe4_extraccion.md` | 7,7 |
| Alerta de confianza | `python scripts/evaluacion/evaluar_alertas.py <copia limpia>\sinteticos_kit_medicion_2026-11-08\3_hoja_de_captura.xlsx <copia limpia>\sinteticos_kit_medicion_2026-11-08\8_json_prototipo_v1 --salida resultados/medicion_2026-11-16/oe4_alertas.md` | 2,3 |
| Intervalos de Wilson del kit | `python scripts/evaluacion/intervalos_kit.py` | 0,3 |
| Auditoría independiente de la verdad | `python scripts/evaluacion/auditoria_verdad.py` | 12,6 |
| Paquetes frente al esquema | `python scripts/evaluacion/validar_paquetes_kit.py` | 13,8 |
| Casos sembrados y puntaje (Apéndice H) | `python scripts/evaluacion/reproducir_con_v1.py` | 40,6 |
| Causales sembradas (Tabla 14) | `python scripts/evaluacion/causales_sembradas.py --hoy 2026-11-16 --salida resultados/causales_sembradas_v1.md` | 167,6 |
| Caso del dígito de verificación | `python scripts/evaluacion/verificar_caso_dv.py` | 24,9 |
| Escenarios de alerta y aprobación | `python scripts/evaluacion/escenarios_alerta_aprobacion.py` | 84,9 |
| Cota de lo guardado en la plataforma | `python scripts/evaluacion/cota_concordancia_plataforma.py` | 0,7 |
| Proporción esperada al cierre del mes | `python scripts/evaluacion/analizar_concentracion.py --esperado 2026-04 2026-09` | 0,5 |
| Figura del flujo de inclusión | `python informe/herramientas/figuras_108.py` | no se corrió: el programa (informe/herramientas/figuras_108.py) está en el repositorio privado, no en esta copia |
| Registro de desviaciones | `python scripts/evaluacion/registro_desviaciones.py` | no se corrió: necesita el historial completo de git, que está en el repositorio privado: sus fechas e identificadores son los de ese historial |
| Diccionario de campos | `python scripts/evaluacion/diccionario_campos.py` | 19,4 |
| Ejemplos de entrada y salida | `python scripts/evaluacion/ejemplos_sinteticos.py` | 18,4 |

## Resultado

- Kit regenerado y salidas de la versión 1 iguales a las registradas: sí (verdad_kit.json: igual, manifiesto_sha256.csv: igual, registro_del_kit.json: igual, pdfs_por_doc_id: igual, json_prototipo_v1: igual).
- Archivos versionados que cambiaron al reproducir: 0 (todos los resultados se reproducen igual).
- Archivos nuevos que no están versionados: 0.

## Lo que necesita datos de fuera del repositorio

| Entrada | Huella SHA-256 registrada | Resultados que dependen de ella | Por qué no se publica |
|---|---|---|---|
| Hoja de apuntes de la sesión del 16 de noviembre de 2026 | `7eb91000 51259888…` | oe4_tiempos_sus.md, sensibilidad.md, inferencia_por_gestor.md, ric_y_wilson.md, conciliacion_y_carga.md | Duraciones por par de cuatro gestores: con tan pocos participantes, las filas por sesión permitirían reconocerlos (consentimiento de la medición). |
| Formularios de la vía manual guardados en el ambiente de calidad (40 PDF) | `05d3e192 da20125f…` | exactitud_digitacion.md, oe4_manual.md, sensibilidad_exactitud.md, r07_origen_vacios.md, a1_persistencia.md | Formularios impresos de la plataforma de la organización (aunque los datos son sintéticos, el formato es suyo). |
| Libro de tamaño de muestra con el extracto de la bandeja | `9b63af5c 76f6cedc…` | tamano_seguimiento.md, efecto_diseno_extracto.md | Registros de la organización, anonimizados; solo se publican agregados por canal. |
| Libro A1 de persistencia del formulario (anotado por el autor) | `09a8658e c1aa1eb7…` | a1_persistencia.md, r07_origen_vacios.md | Anotaciones del autor sobre trámites del ambiente de calidad, con sus números. |

Con esas entradas, los comandos de cada resultado están en docs/reproducir-la-evaluacion.md.
