# Reproducir la evaluación

Cómo regenerar, desde una copia limpia del repositorio, cada resultado de la evaluación que cita la tesis (revisión de la asesora,
R16 y R20). El código del prototipo evaluado es la versión 1, la etiqueta `evaluacion-congelada`, la misma de la medición de tiempos;
los scripts de evaluación son los del commit que se reproduce. Ningún paso necesita documentos reales: los documentos son sintéticos y
se regeneran con su semilla.

El repositorio conserva en `src/` la versión 2 (`evaluacion-congelada-v2`), que no se modifica y que la tesis no evalúa. Por eso todo
paso que usa el prototipo se corre con `scripts/evaluacion/con_version_1.py`: saca una copia de la etiqueta de la versión 1 en una
carpeta temporal, fija la variable `IDP_CODIGO` con su ruta, corre el script en la raíz del repositorio y retira la copia. Los scripts
de evaluación importan el prototipo de esa copia.

## 1. Requisitos

- Python 3.13 (la versión registrada en `resultados/entorno.json`).
- Las dependencias fijadas: `pip install -r requirements.lock`.
- Git, para la copia limpia y para regenerar el kit con el código con que se armó.
- Tesseract con los datos del idioma español y poppler (en Debian o Ubuntu, `apt install tesseract-ocr tesseract-ocr-spa
  poppler-utils`; en Windows, el instalador de Tesseract con el idioma español y poppler en el `PATH`). Aunque los documentos de la
  evaluación son PDF con texto, la certificación bancaria lee con OCR el membrete cuando no encuentra el banco en el texto
  (`src/idp_terceros/certificacion_bancaria.py`), y sin el idioma español ese paso falla.

## 2. Copia limpia y verificación del código

```bash
git clone <repositorio> pipeline-idp-terceros
cd pipeline-idp-terceros
git checkout <commit>
python scripts/evaluacion/con_version_1.py scripts/evaluacion/verificar_congelamiento.py   # la copia es la versión 1
python -m pytest -q                                        # pruebas automáticas
```

## 3. Reproducción integral (un comando)

```bash
python scripts/evaluacion/reproducir_todo.py
```

Saca una copia limpia del commit y una copia del código de la versión 1 (git worktree, en carpetas temporales), regenera el kit de
la medición, corre la extracción y las evaluaciones de la sección 4 con la versión 1 y pregunta a git qué resultados versionados
cambiaron. Escribe `resultados/reproduccion_integral.md`.

**Resultado esperado:** el kit regenerado y las 180 salidas de la versión 1 con las huellas registradas en
`resultados/reproduccion/huellas_de_referencia.json`, y ningún archivo versionado distinto. Termina con código 0; con 1 si algo no se
reproduce, y el informe dice qué.

**En otro sistema operativo.** Las huellas de referencia se registraron en Windows. `verdad_kit.json`, `registro_del_kit.json` y las
180 salidas se escriben con el fin de línea del sistema, y las salidas y los ejemplos de `docs/ejemplos` llevan la ruta del archivo de
parámetros con el separador del sistema (`config\\parametros.yaml` en Windows). En Linux o macOS esos bytes cambian sin que cambie el
contenido: cuando la huella exacta no coincide, el programa compara la normalizada (fin de línea LF y `/` como separador en las
cadenas JSON que son una ruta relativa a un archivo), también registrada, y un resultado versionado que cambió se compara igual con
su versión del commit. El informe marca esos casos como «igual salvo el formato del sistema» o los lista aparte, y no cuentan como
un resultado que cambió. Hasta el 5 de diciembre de 2026 (y en la etiqueta `version-final-tesis`) la comparación era solo exacta, y
en otro sistema operativo el programa terminaba con código 1 por esas diferencias de formato.

## 4. Paso a paso, sin datos de fuera del repositorio

**Kit de la medición (semilla 3102).** El generador cambió después de armarlo (el 15 de noviembre se acotó la fecha del RUT), así que
se regenera con el código del commit `d1ba2e0`, del 8 de noviembre de 2026:

```bash
git worktree add --detach ../codigo_kit d1ba2e0
python ../codigo_kit/scripts/evaluacion/armar_kit_medicion.py sinteticos_kit_medicion_2026-11-08 --semilla 3102 --hoy 2026-11-08
git worktree remove ../codigo_kit
K=sinteticos_kit_medicion_2026-11-08
python scripts/evaluacion/verdad_desde_kit.py $K --pdfs $K/6_pdfs_por_doc_id      # verdad de referencia y PDF por documento
python scripts/evaluacion/verdad_desde_kit.py $K --casilla-53                      # casilla 53 en la verdad
V1="python scripts/evaluacion/con_version_1.py"                                    # corre con el prototipo de la versión 1
$V1 scripts/evaluacion/extraer_kit.py $K/3_hoja_de_captura.xlsx $K/6_pdfs_por_doc_id $K/8_json_prototipo_v1
```

Resultado esperado: las huellas del kit y de las salidas iguales a las de `resultados/reproduccion/huellas_de_referencia.json`.
`extraer_kit.py` corre `scripts/evaluar_oe4.py extraer` tal como quedó en la versión 1.

**Resultados** (cada comando, precedido de `$V1`, reescribe el archivo versionado; resultado esperado: `git diff` sin cambios en él):

| Resultado | Comando | Qué sostiene en la tesis |
|---|---|---|
| `resultados/medicion_2026-11-16/oe4_clasificacion.{md,json}` | `python scripts/evaluacion/evaluar_clasificacion.py $K/3_hoja_de_captura.xlsx $K/6_pdfs_por_doc_id --salida resultados/medicion_2026-11-16/oe4_clasificacion.md` | Clasificación del tipo de documento |
| `resultados/medicion_2026-11-16/oe4_extraccion.md` | `python scripts/evaluacion/evaluar_extraccion.py $K/3_hoja_de_captura.xlsx $K/8_json_prototipo_v1 --salida resultados/medicion_2026-11-16/oe4_extraccion.md` | Exactitud de la extracción por estrato, fuente y campo |
| `resultados/medicion_2026-11-16/oe4_alertas.{md,json}` | `python scripts/evaluacion/evaluar_alertas.py $K/3_hoja_de_captura.xlsx $K/8_json_prototipo_v1 --salida resultados/medicion_2026-11-16/oe4_alertas.md` | Alerta de confianza en los campos de alto riesgo |
| `resultados/medicion_2026-11-16/intervalos_kit.{md,json}` | `python scripts/evaluacion/intervalos_kit.py` | Matriz de confusión e intervalos de Wilson (R10, R11) |
| `resultados/auditoria_verdad.{md,json}` | `python scripts/evaluacion/auditoria_verdad.py` | Auditoría independiente de la verdad de referencia (R06) |
| `resultados/validacion_paquetes.{md,json}` | `python scripts/evaluacion/validar_paquetes_kit.py` | Paquetes frente al esquema, trazabilidad y personas (R13) |
| `resultados/reproduccion_v1.{md,json}` | `python scripts/evaluacion/reproducir_con_v1.py` | Casos sembrados (semilla 11) y puntaje de extracción del Apéndice H (semilla 41) |
| `resultados/causales_sembradas_v1.{md,json}` | `python scripts/evaluacion/causales_sembradas.py --hoy 2026-11-16 --salida resultados/causales_sembradas_v1.md` | Causales de rechazo sembradas (Tabla 14) |
| `resultados/casos_sembrados_dv.{md,json}` | `python scripts/evaluacion/verificar_caso_dv.py` | Denominadores de los casos sembrados y caso del dígito de verificación (R14) |
| `resultados/escenarios_alerta_aprobacion.{md,json}` | `python scripts/evaluacion/escenarios_alerta_aprobacion.py` | Escenarios de alerta y aprobación (R12) |
| `resultados/medicion_2026-11-16/cota_plataforma.{md,json}` | `python scripts/evaluacion/cota_concordancia_plataforma.py` | Cota de la concordancia de lo guardado en la plataforma y diferencia con el prototipo (R07); solo lee resultados versionados |
| `resultados/linea_base/esperado_cierre_mes.{md,json}` | `python scripts/evaluacion/analizar_concentracion.py --esperado 2026-04 2026-09` | Proporción esperada al cierre del mes (R03) |
| `informe/figuras/figura_flujo_inclusion.png` | `python informe/herramientas/figuras_108.py` | Figura del flujo de inclusión (R09); solo en el repositorio privado (sección 7) |
| `docs/medicion-2026-11-16-desviaciones.md` | `python scripts/evaluacion/registro_desviaciones.py` | Registro de desviaciones y estado de cada criterio (R01); necesita el historial completo (sección 7) |
| `docs/diccionario-campos.md` | `python scripts/evaluacion/diccionario_campos.py` | Diccionario de campos |
| `docs/ejemplos/` | `python scripts/evaluacion/ejemplos_sinteticos.py` | Ejemplos de entrada y salida |

## 5. Con datos de fuera del repositorio

Estos resultados necesitan archivos que no se publican (los que usan el prototipo se corren también con `$V1`); `resultados/reproduccion/huellas_de_referencia.json` guarda la huella SHA-256 de
cada uno, para comprobar que se usa el mismo (`sha256sum ARCHIVO` o, en PowerShell, `Get-FileHash ARCHIVO`). El motivo de cada uno está
en `resultados/reproduccion_integral.md`.

| Entrada | Resultados | Comandos |
|---|---|---|
| Hoja de apuntes de la sesión (`APUNTES.xlsx`) | Tiempos: `oe4_tiempos_sus.md`, `sensibilidad.md`, `inferencia_por_gestor.md`, `ric_y_wilson.md`; carga de los gemelos: `conciliacion_y_carga.md` | Los de `resultados/medicion_2026-11-16/LEEME.md` (apuntes_a_captura, preparar_tiempos, analizar_tiempos, sensibilidad_tiempos); luego `python scripts/evaluacion/inferencia_por_gestor.py`, `python scripts/evaluacion/ric_y_wilson.py captura.xlsx` y `python scripts/evaluacion/conciliacion_y_carga.py --apuntes APUNTES.xlsx --captura captura.xlsx` |
| Formularios de la vía manual (`FORMULARIOS/`, 40 PDF) | `exactitud_digitacion.md`, `oe4_manual.md`, `sensibilidad_exactitud.md`, `r07_origen_vacios.md` | Con `$V1`: `python scripts/evaluacion/evaluar_digitacion_medicion.py FORMULARIOS $K APUNTES.xlsx $K/8_json_prototipo_v1`; `python scripts/evaluacion/sensibilidad_exactitud.py`; `python scripts/evaluacion/origen_vacios.py --pantalla LIBRO_A1.xlsx` |
| Libro A1 anotado por el autor | `a1_persistencia.md`, `r07_origen_vacios.md` | `python scripts/evaluacion/persistencia_formulario.py LIBRO_A1.xlsx` |
| Libro de tamaño de muestra con el extracto de la bandeja | `resultados/linea_base/tamano_seguimiento.md`, `efecto_diseno_extracto.md` | `python scripts/evaluacion/efecto_diseno_extracto.py LIBRO.xlsx`; `python scripts/evaluacion/tamano_seguimiento.py LIBRO.xlsx` |

Los formularios y el libro A1 van en `sinteticos_formularios_calidad/` y el kit en `sinteticos_kit_medicion_2026-11-08/`, carpetas que
git ignora. El lector de los formularios (`evaluar_digitacion_medicion.py`) y los dos programas del libro de tamaño de muestra están solo
en el repositorio privado (sección 7).

## 6. Antes de compartir una copia

```bash
python scripts/privacidad/escanear_historial.py --arbol      # árbol de trabajo
python scripts/privacidad/escanear_historial.py              # historial completo
```

Los dos deben terminar sin hallazgos fuera de la lista blanca (`scripts/privacidad/valores_sinteticos.txt`).

## 7. Versión pública y repositorio privado

La versión final del repositorio público (etiqueta `version-final-tesis`) contiene el código, el cuaderno, la configuración, las
pruebas, los scripts de evaluación, la documentación y los resultados, y conserva la etiqueta `evaluacion-congelada`. No contiene:

| Qué | Dónde está | Por qué |
|---|---|---|
| `informe/`: los borradores de la tesis, sus figuras y los programas que las arman | Repositorio privado | Son material de elaboración; la versión final se publica en PDF en la publicación «Versión final del trabajo de grado» de la etiqueta `version-final-tesis` |
| `CLAUDE.md` (instrucciones de trabajo para el asistente de programación) y `docs/plan-t6-fuente-de-verdad.md` (decisión interna sobre la fuente de verdad del código) | Repositorio privado | No respaldan ningún resultado y podían confundir a quien revisa el trabajo |
| `scripts/evaluacion/evaluar_digitacion_medicion.py`, el lector de los formularios, y las pruebas que lo usan (`test_evaluacion_digitacion_medicion.py`, `test_evaluacion_origen_vacios.py` y `test_evaluacion_persistencia_formulario.py`) | Repositorio privado | Lleva las etiquetas del formulario de la plataforma de la organización |
| La auditoría de las cifras de la tesis (`scripts/evaluacion/auditoria_cifras.py`, sus pruebas `test_evaluacion_auditoria_cifras*.py` y `resultados/auditoria_cifras.md`) | Repositorio privado | Trae cifras de los registros de la organización que solo están en la tesis |
| Los programas que leen el extracto de la bandeja (`tamano_seguimiento.py` y `efecto_diseno_extracto.py`) y sus pruebas (`test_evaluacion_efecto_diseno_extracto.py` y `test_evaluacion_revision_asesora.py`) | Repositorio privado | Usan los nombres internos de los tipos de formulario de la organización; sus resultados sí se publican |
| El historial completo de git | Repositorio privado | Los commits de la versión pública se publicaron aparte y tienen otros identificadores |

Por eso, en la copia pública, `reproducir_todo.py` arma el kit con el commit `1360a91`, gemelo de `d1ba2e0` (el código del
prototipo, los scripts, la configuración y el cuaderno son idénticos), y no corre dos pasos, que declara con su motivo: la figura del
flujo de inclusión, cuyo programa está en `informe/`, y el registro de desviaciones, cuyas fechas e identificadores de commit son los
del historial completo. Esos identificadores se verifican en el repositorio privado.
