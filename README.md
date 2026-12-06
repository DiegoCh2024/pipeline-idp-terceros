# Pipeline IDP Terceros

Automatización del proceso de vinculación de proveedores nacionales
(Colombia) mediante extracción inteligente de documentos (IDP) — RUT,
Cámara de Comercio y certificación bancaria — con validación cruzada
contra reglas de negocio y normativa DIAN.

Proyecto de trabajo de grado (UNAD, 2026). Si revisa el trabajo de grado, empiece por la guía siguiente; el resto de este README
describe cómo correr y navegar el código.

## Guía para la revisión del trabajo de grado

Este repositorio respalda el trabajo de grado *Evaluación de la exactitud de un prototipo basado en reglas para extraer datos de
documentos digitales de proveedores simulados frente a la transcripción manual*, en su versión final (etiqueta
`version-final-tesis`).

- **Informe final:** el PDF está en la publicación
  [«Versión final del trabajo de grado»](https://github.com/DiegoCh2024/pipeline-idp-terceros/releases/tag/version-final-tesis).
- **Matriz de correcciones:** `Matriz_de_correcciones.xlsx`, en la misma publicación, relaciona cada observación de la asesora con
  su estado (atendida o con limitación documentada) y con el lugar del informe o del repositorio donde se atendió. Sus referencias
  a archivos de `informe/` remiten al repositorio privado (`docs/reproducir-la-evaluacion.md`, sección 7).
- **Versión evaluada del prototipo:** la etiqueta `evaluacion-congelada`. Todos los resultados del informe se obtuvieron con ella,
  la misma con la que se midió el tiempo con los gestores. La carpeta `src/` y el cuaderno de la rama principal conservan una
  versión posterior, con correcciones identificadas después de la medición, que no se evaluó.
- **Cómo repetir la evaluación:** `python scripts/evaluacion/reproducir_todo.py` regenera, desde una copia limpia y con documentos
  sintéticos, los resultados que no necesitan datos de fuera del repositorio, y compara cada uno con el registrado
  (`docs/reproducir-la-evaluacion.md`; último registro en `resultados/reproduccion_integral.md`).

| Parte del informe | Dónde está |
|---|---|
| Prototipo (Metodología, «Prototipo») | `Pipeline_IDP_Terceros.ipynb` y `src/idp_terceros/` en la etiqueta `evaluacion-congelada`; umbrales y pesos en `config/parametros.yaml` |
| Diagnóstico del proceso (Planteamiento del Problema; Apéndices A y D) | `docs/diagnostico-proceso-vinculacion.md` |
| Línea base y dimensionamiento del seguimiento (Apéndice C) | `resultados/linea_base/` |
| Campos y paquetes de salida | `docs/diccionario-campos.md`, `docs/paquetes-de-salida.md` y `docs/esquemas/` |
| Un trámite sintético de punta a punta (Apéndice J) | `docs/ejemplos/` y `resultados/demostracion_colab_2026-11-30.md` |
| Clasificación y extracción con el kit (Resultados) | `resultados/medicion_2026-11-16/`: `oe4_clasificacion.md`, `oe4_extraccion.md` e `intervalos_kit.md` |
| Comparación con el procesamiento manual (Resultados) | `resultados/medicion_2026-11-16/` (índice en `LEEME.md`): tiempos en `oe4_tiempos_sus.md`, `sensibilidad.md`, `inferencia_por_gestor.md` y `ric_y_wilson.md`; transcripción en `exactitud_digitacion.md`, `sensibilidad_exactitud.md` y `cota_plataforma.md`; guía de la sesión en `docs/guia-de-sesion-medicion.md` |
| Protocolo y desviaciones (Apéndice E) | `docs/medicion-2026-11-16-exactitud.md` y `docs/medicion-2026-11-16-desviaciones.md` |
| Casos sembrados, paquetes y versiones (Apéndice F) | `docs/resultados_sembrados/`, `resultados/causales_sembradas_v1.md`, `resultados/validacion_paquetes.md` y `resultados/reproduccion_v1.md` |
| Casilla 53 e ICA (Apéndice G) | `docs/matriz-reglas-tributarias.md` y `docs/ica-bogota.md` |
| Aprobación automática (Apéndice H) | `docs/umbral-aprobacion-automatica.md` y `resultados/escenarios_alerta_aprobacion.md` |
| Conjunto de sustentación | `docs/conjunto-sustentacion.md` |

**Material de trabajo.** Estos archivos documentan el proceso, pero no sostienen resultados del informe; se conservan porque los
leen las pruebas o porque explican decisiones: `ficha-definicion-proyecto-idp.md` (definición inicial del proyecto),
`docs/plan-cierre-brechas.md` (seguimiento de las correcciones), `docs/protocolo-prueba-real.md`, `docs/guia-conjunto-de-prueba.md`,
`docs/manejo-de-documentos-autorizados.md` y `docs/consentimiento-informado-prueba-real.docx` (validación con documentos reales, que
no se realizó), `docs/protocolo-prueba-desafio.md` (prueba de desafío, que no se ejecutó), los resultados de la versión no evaluada
(`resultados/causales_sembradas_v2.md`, `resultados/reproduccion_v2.md` y `resultados/medicion_2026-11-16/equivalencia_v1_v2.md`),
el piloto (`resultados/piloto/`) y el dimensionamiento del conjunto de prueba (`resultados/tamano_conjunto_prueba.md` y
`resultados/registro_conjunto_prueba.yaml`).

**Lo que no está aquí.** El lector del formulario de la plataforma, los programas que leen el extracto de la bandeja y la
auditoría de las cifras de la organización quedan en un repositorio privado (`docs/reproducir-la-evaluacion.md`, sección 7).

**Uso de IA generativa.** Un asistente de IA generativa (Claude, de Anthropic) sirvió de apoyo para programar el prototipo y sus
pruebas, documentar el repositorio y editar y revisar el informe; el planteamiento del trabajo, las decisiones de diseño y de
evaluación y la interpretación de los resultados son responsabilidad del autor. La línea `Co-Authored-By` de los mensajes de
commit la agregaba la herramienta de forma automática, motivo por el cual GitHub muestra a Claude entre los colaboradores; no
indica coautoría.

## Estado actual del proyecto

Todos los módulos de la ficha están construidos y probados (el conteo de
las pruebas automáticas por destino está en `resultados/pruebas_automaticas.md`;
regresión completa del notebook sin errores):

| Módulo | Estado |
|---|---|
| 1 — Portal de carga (prototipo Gradio) | Construido, con pestaña de revisión manual |
| 1 — Flujo del canal del gestor (ficha 1.8) | Construido: selector de flujo en el módulo administrativo, carga por el solicitante interno, medio de pago propio, rechazo de documentos vencidos y declaración de autorización de datos (Ley 1581) |
| 2 — Extracción (RUT, Cámara de Comercio, certificación bancaria) | Construido |
| 3 — Consolidación y cruce entre documentos | Construido |
| 4 — Score de confiabilidad y enrutamiento | Construido |
| 5 — ERP simulado y trazabilidad | Construido |
| 6 — Repositorio documental | Construido, conectado a la carga real |
| Extensión — Revisión manual, tipificación y mejora continua | Construido |
| Paquetes de salida para listas restrictivas y ERP | Construido: estados, cobertura, alertas, esquema JSON y huella (`docs/paquetes-de-salida.md`) |
| Casos con defectos sembrados | Construido: mide qué errores de un paquete se detectan (`docs/resultados_sembrados/`) |
| Documentos sintéticos y sustitución de datos en origen | Construido y probado con verdad conocida; falta probarlo con un documento real propio |

**Cierre de brechas (12 de octubre de 2026).** El plan está en `docs/plan-cierre-brechas.md`, con el estado de cada brecha y la lista de lo
que solo puede hacer el autor. Las correcciones técnicas (T1 a T5, T7 a T10), la consistencia documental (D1 a D7), el escáner de
privacidad (C5), el inventario único (M2) y las herramientas de evaluación (C1 a C4, M4, M5) están hechas y probadas; lo que falta son
datos: los documentos reservados con su verdad de referencia, los cronometrajes pareados y el historial de git reescrito.

**Aprobación automática (decisión del 11 de octubre de 2026):** un trámite se aprueba sin revisión humana solo si no hay
coincidencia en listas restrictivas, no hay motivos de revisión obligatoria, el score de extracción llega a **92 %** (antes
95 %) y sus paquetes de salida están en estado `LISTO`. Evidencia y límites en `docs/umbral-aprobacion-automatica.md`.

**Pendiente conocido (no bloqueante, documentado en la ficha):**
- Calibrar el escenario de Cámara de Comercio **escaneada** (OCR) — ya hay 2
  certificados reales sin calibrar disponibles para cuando se retome.
- Calibrar los pesos del score de confiabilidad (Módulo 4) contra un volumen
  real de trámites — hoy son valores iniciales razonables, no un ajuste
  estadístico.
- Flujo de aprobación manual del Módulo 4 → Módulo 5 conectado; falta la UI
  de un panel de administración más completo (reenvío, eliminación,
  métricas de gestión) — fuera de alcance obligatorio del demo.

## Stack

- **Python 3.13**, `pdfplumber` (PDF nativo) + `pytesseract`/`pdf2image`
  (OCR de PDF escaneado) para extracción de texto.
- **Gradio** para el prototipo interactivo del Módulo 1 (portal de carga).
- **rapidfuzz** (Levenshtein/Jaro-Winkler) para el cruce difuso de texto del Módulo 3.
- **SQLite** (stdlib de Python) para el ERP simulado y el log de trazabilidad del Módulo 5.
- **Pytest** para las pruebas unitarias de la lógica de negocio.
- Notebook de **Jupyter/Google Colab** como entorno de desarrollo y
  ejecución principal — pensado para que el equipo del proyecto (sin
  perfil de desarrollador) pueda correrlo sin instalar nada localmente.

## Estructura del proyecto

```
Pipeline_IDP_Terceros.ipynb   Notebook principal — FUENTE DE VERDAD del código.
                                Contiene, en orden: catálogos DIAN, extracción de
                                RUT (nativo + OCR), Cámara de Comercio, certificación
                                bancaria, el prototipo Gradio del Módulo 1 (módulo administrativo
                                + portal), el cruce/consolidación entre documentos del
                                Módulo 3, el score de confiabilidad + enrutamiento del
                                Módulo 4, el ERP simulado + trazabilidad del Módulo 5,
                                el repositorio documental del Módulo 6, y el flujo de
                                revisión manual + tipificación + mejora continua
                                (extensión del Módulo 1) con su pestaña en la interfaz
                                Gradio (reubicada al final del notebook por eso mismo).

src/idp_terceros/               Espejo importable del notebook, GENERADO
    rut.py                      automáticamente (no editar a mano) para que el
    camara_comercio.py          código se pueda importar desde pruebas y scripts
    certificacion_bancaria.py   sin depender de Jupyter.
    modulo1.py
    modulo3.py
    modulo4.py
    modulo5.py
    modulo6.py
    modulo7.py                  Revisión manual, tipificación y mejora continua.
    paquetes.py                 Paquetes de salida para listas restrictivas y ERP.

scripts/
    casos_sembrados.py          Siembra defectos en los paquetes y mide cuáles se detectan.
    verificar_consistencia.py   Comprueba que README, ficha y cuaderno digan lo mismo que el código (D1 a D7).
    inventario_resumen.py       Tablas de conteo de docs/inventario.yaml, la fuente única de las cifras.
    auditar_cifras.py           Dónde aparece cada cifra de documentos y trámites (docs/auditoria-cifras.md).
    registrar_entorno.py        Versiones de Python, paquetes, Tesseract y poppler (resultados/entorno.json).
    privacidad/                 Escáner de datos personales en el historial de git y en el árbol.
    evaluacion/                 Evaluación sobre el conjunto reservado: congelamiento del código, extracción con intervalos,
                                calibración del umbral, tiempos y SUS, concentración al cierre del mes.
    distribucion_score.py       Distribución del score con documentos sintéticos limpios.
    embeber_tarifas_en_cuaderno.py  Incrusta la tabla del ICA de Bogotá en el cuaderno.
    build_src_from_notebook.py  Regenera src/idp_terceros/ a partir de las celdas
                                 del notebook. Correr después de cualquier cambio
                                 en el notebook:
                                     python scripts/build_src_from_notebook.py

config/parametros.yaml            Umbrales, pesos y vigencias fuera del código (el cuaderno lleva sus valores por defecto).
requirements.lock                Versiones exactas con las que se probó el proyecto.

tests/                           Pruebas Pytest sobre src/idp_terceros/ (catálogos,
                                 validaciones, cruces de reglas de negocio). Usan
                                 datos sintéticos — nunca PDFs reales de proveedores.

ficha-definicion-proyecto-idp.md  Ficha del proyecto: alcance, reglas de negocio,
                                   decisiones técnicas y su justificación.

docs/diagnostico-proceso-vinculacion.md
                                 Diagnóstico del proceso actual (As-Is) de vinculación de
                                 proveedores nacionales, propuesta To-Be y límite del proyecto.

docs/matriz-reglas-tributarias.md
                                 Matriz de reglas de negocio tributario sobre la casilla 53 del
                                 RUT, con su fuente oficial y lo pendiente de validar con contabilidad.

docs/ica-bogota.md                Consulta de la tarifa del ICA de Bogotá por llave CIIU, con la tabla oficial
                                 de la Secretaría Distrital de Hacienda y sus límites.

docs/paquetes-de-salida.md        Paquetes para listas restrictivas y ERP: estados, cobertura, personas
                                 relacionadas, alertas y esquemas (docs/esquemas/).

docs/pruebas-con-documentos-sinteticos.md
                                 Generador de documentos sintéticos y verificación de la anonimización.

docs/umbral-aprobacion-automatica.md
                                 Regla de aprobación automática: umbral de 92 %, condición de los paquetes y evidencia.

docs/protocolo-prueba-real.md     Protocolo de la prueba en vivo con documentos de participantes (sustitución en origen).
docs/consentimiento-informado-prueba-real.docx
                                 Plantilla de consentimiento informado para esa prueba.

docs/resultados_sembrados/        Resultados de la siembra de defectos (semilla 11).

docs/plan-cierre-brechas.md       Brechas del dictamen (C1..C5, M1..M7, T1..T10, D1..D7): estado, evidencia y alcance congelado.
docs/protocolo-evaluacion.md      Conjuntos de desarrollo y reservado, etiqueta evaluacion-congelada y regla de no corrección.
docs/inventario.yaml              Inventario único de documentos y de cifras de la organización.
docs/privacidad/                  Procedimiento para limpiar el historial de git con git filter-repo.
docs/alternativas-tecnologicas.md Justificación frente al estado del arte (citas por completar).
```

### Por qué el notebook sigue siendo la fuente de verdad

El notebook está pensado para ejecutarse en Google Colab por personas sin
perfil técnico (carga de PDFs vía `google.colab.files`, sin necesidad de
clonar el repositorio). Para no duplicar el mantenimiento, `src/` se
**genera** desde el notebook con `scripts/build_src_from_notebook.py` en
vez de mantenerse a mano — así las pruebas corren sobre exactamente el
mismo código que se ejecuta en Colab.

## Cómo correr las pruebas

```bash
pip install -r requirements.txt
python scripts/build_src_from_notebook.py   # regenerar src/ desde el notebook
python -m pytest
```

## Reproducir la evaluación

`python scripts/evaluacion/reproducir_todo.py` regenera desde una copia limpia el kit de la medición, la extracción de la versión 1 y
los resultados que no necesitan datos de fuera del repositorio, y dice si alguno cambia. La guía paso a paso, con lo que sí necesita
datos de fuera y la huella de cada entrada, está en `docs/reproducir-la-evaluacion.md`; el significado de cada campo, en
`docs/diccionario-campos.md`, y un trámite sintético de punta a punta, en `docs/ejemplos/`. La tesis se sostiene solo con la
versión 1 del prototipo (etiqueta `evaluacion-congelada`, la de la medición de tiempos); `src/` conserva la versión 2, que no se
evalúa, y todo script que usa el prototipo se corre con `python scripts/evaluacion/con_version_1.py SCRIPT.py ...`.

## Evaluación del OE4 (calidad de la extracción y comparación con lo manual)

`scripts/evaluar_oe4.py` calcula Precision, Recall, F1, CER y WER por campo crítico, la captura de
representantes y socios, los tiempos por trámite (con diferencia pareada manual vs. asistido) y la
puntuación de la escala SUS, comparando el prototipo y lo digitado a mano contra los valores
verificados contra el documento:

```bash
python scripts/evaluar_oe4.py plantilla verificacion.xlsx                     # crea la plantilla de Excel
python scripts/evaluar_oe4.py extraer verificacion.xlsx carpeta_pdfs carpeta_json   # corre los extractores
python scripts/evaluar_oe4.py evaluar verificacion.xlsx carpeta_json          # imprime las métricas
```

Se trabaja con códigos (D001, D002...) y documentos anonimizados; los PDF reales nunca se versionan.

La plantilla trae la hoja `Parametros`: `fecha_referencia` (AAAA-MM-DD) fija la fecha contra la que se evalúa la vigencia, y sin ella
`extraer` no corre. Cada corrida deja `entorno.json` (versiones de Python, paquetes y Tesseract) junto a las salidas.

Para preparar y controlar la verdad de referencia de los documentos reservados (`docs/manejo-de-documentos-autorizados.md`):

```bash
python scripts/evaluacion/preparar_verificacion.py ../privado/verificacion.xlsx --conjunto reservado --fecha-referencia AAAA-MM-DD
python scripts/evaluacion/validar_verificacion.py ../privado/verificacion.xlsx --inventario docs/inventario.yaml --originales ../privado/originales.txt
python scripts/evaluacion/acuerdo_anotadores.py transcripciones persona_a.xlsx persona_b.xlsx
python scripts/privacidad/revisar_carpeta_de_originales.py ../privado/originales
```

La evaluación sobre el conjunto reservado, con intervalos de confianza y con el código congelado (`docs/protocolo-evaluacion.md`):

```bash
python scripts/evaluacion/con_version_1.py scripts/evaluacion/verificar_congelamiento.py   # la copia evaluada es evaluacion-congelada
python scripts/evaluacion/evaluar_extraccion.py verificacion.xlsx carpeta_json   # resultados/oe4_extraccion.md
python scripts/evaluacion/calibrar_umbral.py tramites.csv                  # resultados/oe4_calibracion.md
python scripts/evaluacion/analizar_tiempos.py verificacion.xlsx --declarado 14 16   # resultados/oe4_tiempos_sus.md
python scripts/evaluacion/analizar_concentracion.py inicios.csv --filtro flujo=gestion_interna   # resultados/oe1_concentracion.md
```

### Muestreo del formato de los documentos

`scripts/muestreo_formato.py` cuenta cuántos archivos de una carpeta son PDF con texto, PDF escaneado,
PDF mixto, imagen, protegido o ilegible, y da la proporción de PDF con texto con su intervalo de
confianza. Solo imprime conteos: no muestra nombres, rutas ni contenido, y no envía nada fuera del equipo.

```bash
python scripts/muestreo_formato.py carpeta --n 50 --semilla 1
```

### Documentos sintéticos y verificación de la anonimización

`scripts/generar_documentos_sinteticos.py` crea RUT, certificados de cámara de comercio y certificaciones bancarias
ficticios (con la verdad conocida) para probar el prototipo, por ejemplo en Colab, sin usar un documento real.
`scripts/verificar_anonimizacion.py` comprueba que un archivo anonimizado ya no contiene los identificadores originales,
sin imprimirlos. `scripts/estructura_sin_datos.py` muestra el diseño de un PDF real enmascarando los datos, para depurar un
extractor sin compartir información, y `scripts/sustituir_en_origen.py` reemplaza los datos de un documento real por
valores sintéticos, en el equipo de quien lo tiene, antes de usarlo en un servicio en línea. Detalle y límites en
`docs/pruebas-con-documentos-sinteticos.md` y `docs/protocolo-prueba-real.md`.

```bash
python scripts/generar_documentos_sinteticos.py --semilla 7 --cantidad 10 --salida sinteticos --verificar
python scripts/verificar_anonimizacion.py --identificadores ../privado/originales.txt carpeta_anonimizada/
```

## Cómo correr el notebook

Abrir `Pipeline_IDP_Terceros.ipynb` en Google Colab (o Jupyter local) y
ejecutar las celdas en orden. La primera celda de cada sección instala las
dependencias necesarias (`pdfplumber`, `pytesseract`, `gradio`).

Con documentos que no pueden salir del equipo no se usa Colab: la guía
[`docs/ejecucion-local.md`](docs/ejecucion-local.md) explica cómo correr el cuaderno en Jupyter local.

## Reglas de negocio clave (resumen — el detalle vive en la ficha)

- Alcance solo Colombia: documentos de otros países se rechazan.
- Persona natural: RUT obligatorio, Cámara de Comercio opcional.
- Persona jurídica: RUT y Cámara de Comercio ambos obligatorios (salvo
  exención declarada manualmente y siempre con revisión humana).
- Medio de pago transferencia → certificación bancaria obligatoria.
- Medio de pago tarjeta de crédito → no requiere certificación bancaria.
- Flujo del canal del gestor: lo carga el solicitante
  interno, sin correo de invitación; exige RUT (natural) o RUT + Cámara de
  Comercio (jurídica), y certificación bancaria solo si el pago se pacta por transferencia; paga con tarjeta débito,
  crédito o link de pago. Ningún documento vencido se acepta en ningún flujo
  (RUT, Cámara de Comercio o certificación bancaria): ambos rechazan. La política
  de vigencia vive en un diccionario de configuración por flujo. Para cerrar se
  declara la autorización de datos del titular (Ley 1581) y se registra el
  tiempo de cada trámite (OE4).
- El NIT del RUT y el de la Cámara de Comercio deben coincidir, o el
  trámite se rechaza (evidencia de documentos de dos empresas distintas).
