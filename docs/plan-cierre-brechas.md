# Plan de cierre de brechas

Origen: el «Plan de cierre de brechas — Pipeline IDP Terceros» del 12 de octubre de 2026. Este documento es la copia de trabajo
dentro del repositorio: dice qué es cada brecha, en qué estado está y dónde está la evidencia. `CLAUDE.md` manda leer aquí la
brecha antes de tocarla.

**Premisa.** El proyecto no necesita más funcionalidades: necesita evidencia, correcciones puntuales y coherencia documental. El
orden importa: primero se corrige el código, después se congela y solo entonces se mide. Medir con código que sigue cambiando
repetiría el sobreajuste señalado en C4.

**Qué no se delega.** Etiquetar el valor verdadero de cada campo, cronometrar los trámites, conseguir los consentimientos,
reescribir el historial de git del repositorio real, escribir la declaración de uso de IA y las conclusiones, y defender las
decisiones ante el jurado. Si lo hace la herramienta, la evaluación pierde validez.

## Alcance congelado (M6)

Lo que existe hoy es todo el alcance. No se agrega ninguna funcionalidad nueva; solo se cierran las brechas de esta lista.

| Componente | Qué hace | Dónde |
|---|---|---|
| Extracción de RUT | PDF con texto y PDF escaneado o fotografía (OCR), hojas 1 a 4 | `rut.py` |
| Extracción de cámara de comercio | PDF con texto; escaneado queda en revisión manual | `camara_comercio.py` |
| Extracción de certificación bancaria | PDF con texto y OCR dirigido al membrete | `certificacion_bancaria.py` |
| Portal de carga y módulo administrativo | Flujos del canal del proveedor y del canal del gestor, invitaciones, consentimiento | `modulo1.py` |
| Cruce entre documentos | Consolidación de representantes y socios, comparación difusa | `modulo3.py` |
| Puntaje y enrutamiento | Puntaje de extracción, compliance simulado, regla de aprobación automática | `modulo4.py` |
| ERP simulado y trazabilidad | SQLite: maestro de terceros, auditoría, consecutivo de trámites | `modulo5.py` |
| Repositorio documental | Archivos versionados por NIT y trámite | `modulo6.py` |
| Revisión manual | Tipificación, decisión, mejora continua | `modulo7.py` |
| Paquetes de salida | Listas restrictivas y ERP, estados, alertas, esquema JSON | `paquetes.py` |
| Parámetros y entorno | `config/parametros.yaml`, registro del entorno | `parametros.py`, `entorno.py` |
| Herramientas de datos | Generador de documentos sintéticos, verificador de anonimización, sustitución en origen, escáner de privacidad | `scripts/` |

**Fuera de alcance, por decisión:** conexión con servicios externos, consulta real en listas, actualización de un ERP real,
proveedores extranjeros, la cédula de ciudadanía, un modelo de comprensión de documentos o un servicio gestionado de IDP
(se justifican en M1).

## Estado de las brechas (12 de octubre de 2026)

**Cerradas por código y pruebas (552 pruebas):**

| Código | Qué se hizo | Evidencia |
|---|---|---|
| T1 | La detección de país mira solo las zonas del titular | `tests/test_pais.py` |
| T2 | Banco por límites de palabra y por posición; «Confiar» solo como nombre propio | `tests/test_banco.py` |
| T3 | El número de cuenta no se toma como identificación; «número» a secas sin sufijo societario queda AMBIGUO | `tests/test_cb_identificacion.py` |
| T4 | El consecutivo de trámites sale de SQLite | `tests/test_consecutivo_tramites.py` |
| T5 | El cierre llama a `construir_paquetes` sin `globals()`; prueba de importación de cada módulo | `tests/test_importacion.py`, `tests/test_aprobacion_y_paquetes.py` |
| T7 | La vigencia se evalúa contra `fecha_referencia` (fecha de carga del trámite; en la evaluación, la hoja Parametros) | `tests/test_fecha_referencia.py` |
| T8 | `requirements.lock`, `registrar_entorno.py`, primera celda del cuaderno | `tests/test_entorno.py` |
| T9 | Parámetros en `config/parametros.yaml`, sin cambiar ningún valor; hash en cada resultado | `tests/test_parametros.py` |
| T10 | Sin funciones duplicadas, imports repetidos ni numeración rota; cuaderno renombrado `Pipeline_IDP_Terceros.ipynb` | `tests/test_cuaderno_autonomo.py` |
| D1–D7 | Textos desactualizados corregidos; `verificar_consistencia.py` en las pruebas | `tests/test_consistencia.py` |
| M2 | Estructura del inventario único, resumen y auditoría de cifras | `docs/inventario.yaml`, `docs/auditoria-cifras.md` |
| M6 | Esta sección | — |
| C5 (herramienta) | Escáner, procedimiento y reemplazo de los identificadores del árbol | `docs/privacidad/`, `tests/test_privacidad.py` |

**Pendientes del autor:**

| Código | Qué falta | Quién |
|---|---|---|
| C5 | Reescribir el historial con `git filter-repo` y publicar | Autor (`docs/privacidad/procedimiento-limpieza-historial.md`) |
| M2 | Diligenciar `docs/inventario.yaml` con los documentos reales | Autor |
| T6 | Decidir si `src/` pasa a ser la fuente de verdad (`docs/plan-t6-fuente-de-verdad.md`) | Autor |
| D6 | Verificar si el RUT vencido tenía 96 o 106 días (marcas `[VERIFICAR D6]` en el cuaderno) | Autor |
| C4 | Reunir 20 a 30 documentos reservados, etiquetarlos, crear la etiqueta `evaluacion-congelada` | Autor |
| C1, M3 | Correr la evaluación en Colab con Tesseract real | Autor + `scripts/evaluacion/evaluar_extraccion.py` |
| C2, C3 | Elegir el criterio de costo y aprobar el umbral | Autor + `scripts/evaluacion/calibrar_umbral.py` |
| M4 | Cronometrar los mismos trámites en modalidad manual y asistida, y aplicar el SUS | Autor + `scripts/evaluacion/analizar_tiempos.py` |
| M5 | Entregar el archivo de fechas del diagnóstico del OE1 | Autor + `scripts/evaluacion/analizar_concentracion.py` |
| M1 | Completar las citas de `docs/alternativas-tecnologicas.md` con fuentes reales | Autor |
| M7 | Confirmar con la organización las vigencias de 90 y 30 días | Autor |
| Informe | Reestructuración CRISP-DM, declaración de uso de IA, conclusiones | Autor |

## Brechas

### Críticas

- **C1. No hay resultados del OE4.** F1, CER, WER, tiempos y SUS con intervalos de confianza. Se cierra con
  `scripts/evaluacion/evaluar_extraccion.py` sobre el conjunto reservado, corrido en Colab con OCR real.
- **C2. El puntaje usa confianzas fijas del extractor;** los pesos y la penalización son arbitrarios. Se cierra con la curva de
  confiabilidad y el Brier score en `scripts/evaluacion/calibrar_umbral.py`.
- **C3. El umbral bajó de 95 % a 92 % después de ver los resultados.** Se cierra con un umbral elegido en desarrollo con un criterio
  de costo explícito, medido una sola vez en el conjunto reservado, y con la secuencia completa (95 → 92 → derivado) en
  `docs/umbral-aprobacion-automatica.md`.
- **C4. El analizador se corrigió con cada documento nuevo; no hay conjunto reservado.** Protocolo en
  `docs/protocolo-evaluacion.md`; `scripts/evaluacion/verificar_congelamiento.py` aborta si el código cambió.
- **C5. Datos personales en el historial de git.** Ver `docs/privacidad/procedimiento-limpieza-historial.md`.

### Mayores

- **M1.** Falta la justificación frente al estado del arte → `docs/alternativas-tecnologicas.md`.
- **M2.** Cifras de la muestra inconsistentes y n muy pequeña → `docs/inventario.yaml`.
- **M3.** Validaciones con OCR simulado y umbral de OCR con 3 documentos → corridas en Colab con `entorno.json`.
- **M4.** La línea base de tiempos era autodeclarada → medida con observación presencial (Apéndice O de la tesis); falta el diseño
  pareado manual y asistido (`analizar_tiempos.py`).
- **M5.** La concentración al cierre de mes no tiene prueba estadística → `analizar_concentracion.py`.
- **M6.** Alcance creciente con el núcleo evaluable abierto → «Alcance congelado», arriba.
- **M7.** Las vigencias de 90 y 30 días se presentaban como normativa → son política de la organización.

### Técnicas (T1 a T10) y documentales (D1 a D7)

Ver la tabla de brechas cerradas. T6 es una decisión del autor: `docs/plan-t6-fuente-de-verdad.md`.

## Trazabilidad

| Brecha | Evidencia que la cierra | Sección del informe |
|---|---|---|
| C1 | `resultados/oe4_extraccion.md` | Evaluación |
| C2 | `resultados/oe4_calibracion.md` | Modelado, Evaluación |
| C3 | `docs/umbral-aprobacion-automatica.md` | Evaluación |
| C4 | Etiqueta `evaluacion-congelada` y `docs/protocolo-evaluacion.md` | Datos, Evaluación |
| C5 | Escáner sin hallazgos sobre el historial reescrito | Datos (gobierno) |
| M1 | `docs/alternativas-tecnologicas.md` | Marco teórico |
| M2 | `docs/inventario.yaml` | Datos |
| M3 | Corridas en Colab con `resultados/entorno.json` | Evaluación |
| M4 | `resultados/oe4_tiempos_sus.md` | Evaluación |
| M5 | `resultados/oe1_concentracion.md` | Negocio |
| M6 | Esta página | Trabajo futuro |
| M7 | Ficha, README y mensajes corregidos | Negocio |
| T1–T10 | Pruebas nuevas en verde | Modelado, anexo técnico |
| D1–D7 | `verificar_consistencia.py` sin diferencias | Todo el informe |

## Correcciones tras la revisión del 16 de octubre de 2026

Antes de crear la etiqueta `evaluacion-congelada` se corrigió lo que la revisión del repositorio encontró en textos y mensajes,
sin cambiar ninguna regla de decisión:

- **SAGRILAFT.** La empresa del estudio está sujeta a la Superintendencia de Sociedades; el régimen es el SAGRILAFT. El
  SARLAFT, propio de las entidades de la Superintendencia Financiera, se reemplazó en el cuaderno, `src/` y la ficha, y `tests/test_terminologia.py` impide que vuelva.
- **Regla de enrutamiento de la ficha (4.2).** Ahora incluye los motivos de revisión obligatoria y la condición de paquetes
  `LISTO`, y declara que la consulta a listas es una entrada simulada.
- **Ley 2024 de 2020.** Redacción del artículo 3 y del parágrafo 1; el cálculo del plazo de pago queda fuera del alcance.
- **Privacidad y Colab.** `docs/alternativas-tecnologicas.md` dice que a Colab solo llegan documentos sintéticos o sustituidos.
- **Modelos de regresión del borrador 28.** No existen en el código y no hay brecha que los construya: se retiran de la tesis
  (borrador 34) y pasan a trabajos futuros.

## Diagnóstico del OCR con documentos sintéticos (C1/M3, avance)

`scripts/evaluacion/diagnostico_ocr_sintetico.py` corre los extractores de RUT, cámara de comercio y certificación bancaria sobre
escaneos y fotografías simulados, con Tesseract y poppler reales, y escribe `resultados/diagnostico_ocr_sintetico.md` junto a
`resultados/entorno.json`. **No calibra nada:** no cambia parámetros ni reglas, y el informe declara sus límites (el RUT sintético
no tiene la plantilla que usa el recorte del NIT; la cámara no tiene camino OCR; no hay casos suficientes para ajustar el umbral;
la degradación es elegida por el autor). La calibración real del OCR exige escaneos reales y, según `docs/protocolo-evaluacion.md`,
en la evaluación se reporta la distribución de la confianza y no se cambia el umbral. Las cifras salen del archivo de resultados.

## M4: medición de tiempos, manual frente a asistida (avance)

- **Diseño:** pares de trámites gemelos, uno por vía y con el mismo gestor; orden de las vías sorteado y contrabalanceado;
  familiarización previa. La medición sin aviso se descartó.
- **Alcance de lo medido:** del envío de la invitación hasta el formulario guardado, en las dos vías. Quedan fuera la revisión en
  listas restrictivas, el oficial de cumplimiento, contabilidad y la entrega al ERP.
- **Análisis:** Wilcoxon sobre los pares como resultado principal y, como sensibilidad, cuántos gestores ahorran tiempo, el rango de
  sus medianas y un intervalo que remuestrea gestores. Solo agregados: nunca una tabla por gestor.
- **Datos de los gestores:** un código al azar por sesión y duraciones en minutos, sin horas del día ni atributos del gestor.
- **Herramientas** (`scripts/evaluacion/`): `preparar_tiempos.py` arma la hoja `Tiempos` con un identificador único por par y gestor
  (con el código del par solo, el tiempo de un gestor pisaba el de otro) y descarta en la copia de análisis la hoja con horas;
  `analizar_tiempos.py` falla con un mensaje claro si hay identificadores repetidos; `armar_kit_medicion.py` (M4-c) arma el kit de
  la medición con una semilla registrada: documentos sintéticos de texto plano, asignación balanceada por sesión y por estrato,
  códigos de tercero únicos, ningún NIT del piloto, hoja de captura ya asignada, manifiesto SHA-256 y hojas imprimibles.
- **Piloto:** hecho con documentos de texto plano y sin balancear el orden; no entra al análisis. La medición real mantiene el
  esquema con una muestra mayor de documentos sintéticos.
- **Verdad de referencia del kit (D-7, 8 nov 2026):** `scripts/evaluacion/verdad_desde_kit.py` llena `Documentos`,
  `Campos_verificados`, `Personas_verificadas` y el esqueleto de `Digitacion_manual` desde la verdad del generador, y copia los PDF
  como `<doc_id>.pdf`. Con el kit del 8 de noviembre (semilla 3102), el prototipo acierta todos los campos críticos y todas las
  personas: la correspondencia entre la verdad y los campos es exacta. El resultado no mide exactitud (los sintéticos imitan lo que
  leen los extractores). La revisión fijó la regla de escritura de la cámara emisora y corrigió dos defectos de las herramientas: el
  validador rechazaba el NIT de 8 dígitos de una persona natural y `evaluar_oe4.py` no contaba a los socios del RUT.
- **Kit del 15 de noviembre de 2026 (semilla 3103):** una carga técnica del kit anterior en el ambiente de calidad mostró que la
  plataforma rechaza la fecha de un RUT de más de 30 días, y el generador lo fechaba hasta 60 días atrás. El armador acota ahora la
  fecha del RUT a la vigencia del kit y admite `--excluir-nits` para no repetir los NIT de un kit ya cargado. La misma carga mostró
  que el formulario de la plataforma no tiene sección de socios. Los tiempos de esa carga son de un modelo de referencia y de una
  ejecución automática, y no se usan como vía manual ni asistida.
- **La medición de 40 pares del protocolo no se ejecutó (decisión del 15 nov 2026):** no hubo acceso a los gestores dentro del
  plazo. Es una desviación del protocolo. La parte de tiempo del objetivo 4 se sostiene con la línea base de la organización y con
  el piloto del 18 y 19 de octubre, que es la única medición con gestores y cronómetro, reportado como evidencia exploratoria.
- **Resumen del piloto (D14):** `python scripts/evaluacion/resumir_piloto.py <libro del piloto>` escribe
  `resultados/piloto/resumen_piloto.md` y su JSON, solo con agregados. El libro del piloto no se versiona, porque trae el puesto de
  cada trámite; queda su huella SHA-256 en el resumen. `analizar_tiempos.py` excluye ahora los pares anotados con «excluido» en
  las observaciones y los cuenta (M4-a, punto 3).
- **Excepciones a la regla 3 de `CLAUDE.md`** (cambios fuera de `scripts/evaluacion/`, `docs/` y el informe con la etiqueta
  `evaluacion-congelada` puesta): `scripts/evaluar_oe4.py` (socios del RUT, autorizada el 8 nov 2026) y el escáner de privacidad
  con su lista blanca (commits 78890a2, 970102f y 98d194a, mantenidos con autorización del 8 nov 2026). Son herramientas de
  evaluación y de privacidad; `src/` y el cuaderno no cambiaron.
- **Términos neutros (17 nov 2026).** A pedido de la asesora, los nombres internos que la organización da a sus canales de entrada, a una campaña y a su área administrativa, que permiten rastrearla, se reemplazan en la tesis (borradores 44 y 45) y en la prosa del repositorio por canal del gestor, canal del proveedor, campaña de actualización documental y módulo administrativo. No se cambian los identificadores del código y de las pruebas (`FLUJO_GESTION_INTERNA`, `gestion_interna`, claves de `docs/inventario.yaml`, `tests/test_flujo_exentos.py`, hoja `Ficha_proveedor_exento`): el código está congelado y las pruebas existentes no se modifican. El historial de git conserva los términos anteriores.
- **Congelamiento levantado para dos defectos (decisión del autor, 16 nov 2026).** Antes de abrir el conjunto de prueba se
  corrigen en el cuaderno, con su prueba primero, solo estos dos defectos, que tienen evidencia y no salen de mirar ese conjunto:
  - **C6. Validación de la certificación bancaria:** el extractor acepta un RUT, un certificado de cámara y documentos de otro
    tipo como certificación bancaria (Tabla G10: un certificado de cámara en esa casilla pasó en 6 de 8 casos; ensayo de la
    Tabla G2: los documentos de otro tipo terminan clasificados como certificación). Se corrige con una regla general, igual a la
    de la cámara: el documento se rechaza si trae los encabezados de otro tipo, y en PDF con texto también si no trae el
    vocabulario de una cuenta bancaria.
  - **T11. Instalación en Colab:** `apt-get update` antes de instalar Tesseract y poppler, sin ocultar los errores, y
    `pillow<13` en la instalación de gradio.
  La versión corregida se congela con una etiqueta nueva, `evaluacion-congelada-v2`; la etiqueta `evaluacion-congelada` se
  conserva porque está publicada y marca la versión con que se hizo la medición de tiempos del 16 de noviembre. El conjunto de
  prueba se evalúa una sola vez, con la versión 2. Las funcionalidades que pidieron los gestores (mensaje de cierre, panel de
  trámites) no entran: son recomendaciones.
  Tabla G10 en las dos versiones: `resultados/causales_sembradas_v1.md` (versión 1, commit cd70193: un documento de otro tipo
  se detectó en 18 de 25 casos) y `resultados/causales_sembradas_v2.md` (versión 2: 25 de 25); las demás causales y el
  control no cambiaron. Etiqueta `evaluacion-congelada-v2` en el commit fe7608d.
- **Pendiente:** el protocolo versión 2 en `docs/protocolo-medicion-tiempos.md` (con su registro de desviaciones), y la confirmación de
  la consulta de ética con la asesora.

## Revisión de la asesora del 27 de noviembre de 2026

Los 47 comentarios de la asesora sobre el borrador 104 se ordenan en tres pedidos: delimitar las afirmaciones, consolidar el rigor
metodológico y aportar evidencia reproducible. El plan detallado está en el archivo del autor «plan-correcciones-asesora-2026-11-29.md»
(sección indicada entre paréntesis). Ninguna tarea toca `src/` ni el cuaderno ni agrega funcionalidad al prototipo; las nuevas
herramientas van en `scripts/evaluacion/` y solo publican agregados.

| Código | Tarea | Sección del plan |
|---|---|---|
| R01 | Registro de desviaciones, análisis según su origen y estado de cada criterio | B11, 7 |
| R02 | Conciliación de los kits 3102 y 3104 y carga de los gemelos de cada par | B11, 7 |
| R03 | Proporción esperada de trámites en los últimos siete días del mes, con días hábiles y festivos | B4, 7 |
| R04 | Tamaño de muestra del seguimiento (Tabla C2) con proporción combinada, agrupamiento y pérdidas | B19, 7 |
| R05 | Prueba de desafío prerregistrada (generador escrito sin consultar las reglas; una sola corrida con la versión 2). **Cancelada el 30 nov (R20)**: el protocolo queda como registro de lo que no se ejecutó | A9, B12, 7 |
| R06 | Auditoría independiente de la verdad de referencia del kit | A8, 7 |
| R07 | Auditoría del lector de formularios y origen de los 92 vacíos (con la prueba de persistencia del autor) | B13, 7, 9 |
| R08 | Sensibilidades y denominadores de la exactitud | B10, B13, 7 |
| R09 | Sensibilidades del tiempo, método de los intervalos y flujo de inclusión | B11, B14, 7 |
| R10 | Matriz de confusión e intervalo de Wilson de la clasificación | B12, 7 |
| R11 | Extracción por grupo (campos simples, personas, códigos) con denominadores e intervalos de Wilson | B12, 7 |
| R12 | Escenarios de alerta y de aprobación con casos sembrados | B9, B15, 7 |
| R13 | Validación de los paquetes frente al esquema y trazabilidad, con sintéticos | B15, 7 |
| R14 | Casos sembrados: denominadores y el caso del dígito de verificación no detectado | B15, 7 |
| R15 | Línea base: nueve registros faltantes y conciliación de 1 869 con 2 230 (lo corre el autor). **Sin los registros de la plataforma (R20)**: queda como limitación documentada | B3, B19, 7 |
| R16 | Paquete de reproducibilidad (guía, diccionario de campos, ejemplos y script de reproducción) | B8, 7 |
| R17 | Referencias y normas (Circular Externa 100-000020 de 2026, Decreto 1625 de 2016, Fleiss et al., 2003) | 8 |
| R18 | Edición del informe (borrador nuevo con los bloques A y B) | 5, 6 |
| R19 | Respuesta a la asesora | 11 |
| R20 | Solo la versión 1 y los datos actuales: los resultados obtenidos con la versión 2 se regeneran con la versión 1 (`scripts/evaluacion/con_version_1.py`), sin tocar `src/`; no se hacen mediciones ni recolecciones nuevas | decisión del 30 nov |

### Decisiones del autor ante la revisión (plan de correcciones, sección 3)

| Tema | Decisión | Fecha |
|---|---|---|
| Exactitud del 100 % | Se mantiene como verificación interna y se agrega una prueba de desafío prerregistrada, corrida una sola vez con la versión 2, sin cifra objetivo (R05) | 29-nov-2026 |
| Objetivos específicos | Se mantienen; la Tabla 2 agrega estado, evidencia verificable y limitación por objetivo | 29-nov-2026 |
| Nueva medición con gestores | No es posible. El tiempo se presenta como comparación parcial y descriptiva, con análisis de sensibilidad sobre los datos existentes | 29-nov-2026 |
| Lenguaje inferencial | McNemar, Wilcoxon e intervalos se conservan, porque estaban en el plan y omitirlos sería informar de forma selectiva, pero se rotulan como descriptivos y condicionados a la muestra; el texto no habla de generalizar ni de significancia | 29-nov-2026 |
| Plazo | Una a dos semanas; la sección 10 del plan de correcciones ordena el trabajo | 29-nov-2026 |
| Mediciones nuevas | La asesora decidió que no es momento de medir: se trabaja con los datos actuales. Se cancelan la prueba de desafío (R05), la prueba controlada con un cierre común, el censo en pantalla de 23 trámites (A1b), la transcripción a mano de los formularios (A5) y la conciliación con los registros de la plataforma (R15); cada una pasa a limitación documentada. Reemplaza la decisión del 29 nov sobre la exactitud del 100 %: se mantiene como verificación interna, delimitada en toda la tesis | 30-nov-2026 |
| Versión evaluada | La tesis se sostiene solo con la versión 1 (`evaluacion-congelada`), la de la medición de tiempos. Lo que se había corrido con la versión 2 se regenera con la versión 1 desde una copia de su etiqueta: las 180 salidas del kit son idénticas byte a byte; en los casos sembrados, el documento de otro tipo en la casilla de la certificación bancaria se detecta en 18 de 25 casos (`resultados/causales_sembradas_v1.md`). La corrección C6 de la versión 2 queda como mejora identificada, sin evaluar. `src/` conserva la versión 2 y no se modifica | 30-nov-2026 |

## Criterio de «listo para sustentación»

- Las cinco observaciones críticas están cerradas con evidencia en el repositorio.
- Todas las cifras del informe salen de un único inventario versionado.
- El código evaluado corresponde a una etiqueta de git congelada.
- Cada número del informe se puede regenerar con un comando documentado.
