# Exactitud de la digitación en la medición del 16 de noviembre de 2026: regla fijada antes de ver los datos

Se escribió el 22 de noviembre de 2026, antes de descargar del ambiente de calidad lo que digitaron los gestores y antes de
comparar con la verdad del kit lo que extrae el prototipo de esos documentos. Lo que dice aquí no se cambia después de ver los
resultados; si algo tuviera que cambiar, se agrega como desviación con su fecha y su motivo.

## Pregunta

Qué tan exacta fue la digitación de los gestores en la vía manual de la medición de tiempos y cómo se compara con lo que extrae
el prototipo de esos mismos documentos.

## Documentos y verdad de referencia

- Kit de la medición: `sinteticos_kit_medicion_2026-11-15_4gestores` (semilla 3104), solo documentos sintéticos.
- La verdad de cada campo es la del generador (`4_verdad_y_manifiesto/verdad_kit.json`), conocida por construcción; ya está en
  las hojas `Campos_verificados` y `Personas_verificadas` del libro del kit (`scripts/evaluacion/verdad_desde_kit.py`).

## Qué trámites entran

- Los de la vía manual de los 39 pares que entraron al análisis de tiempos.
- El par que salió de ese análisis (S03, trámite 18, por secciones de tiempo sin anotar) se informa aparte si quedó guardado:
  su exclusión fue por el tiempo, no por la digitación.
- La sesión S01 entra: su desviación (el gestor dejó de revisar los campos señalados) afectó solo la vía asistida.

## Qué se toma como digitado

- Lo que quedó guardado en el ambiente de calidad, que es de entrenamiento y pruebas, solo tiene datos sintéticos y en el que
  nadie modificó esos trámites después de las sesiones. La fuente son los formularios en PDF que genera la plataforma.
- Los valores pasan a las hojas `Digitacion_manual` y `Personas_manual` del libro del kit por lectura automática de esos PDF, no
  por una nueva transcripción, que sumaría los errores de quien transcribe a los del gestor. Lo que la lectura no resuelva se
  transcribe a mano, se cuenta y se revisa dos veces.
- Ni los formularios ni sus valores entran al repositorio; solo los informes agregados.

## Campos

- RUT: dirección principal, ciudad, correo electrónico, teléfono 1 y código de la actividad principal.
- Certificación bancaria: banco, nombre del titular, identificación del titular, tipo de cuenta y número de cuenta.
- Personas relacionadas: número de identificación de los representantes y socios, comparado en el nivel del trámite con todas las
  personas que traen sus documentos.
- No entran el NIT ni la razón social, que dejó el observador al crear el trámite. El certificado de la cámara no tiene campos
  que digite el gestor.

## Reglas de comparación

- Las de la evaluación: `evaluar_oe4.normalizar` (mayúsculas, tildes, puntuación y, en identificaciones, solo dígitos).
- Un campo que el documento trae y quedó vacío es un fallo; un campo sin fila no se compara y se cuenta.

## Prototipo

- Código de la etiqueta `evaluacion-congelada-v2`. En estos documentos su salida es igual a la de la versión 1, la usada en la
  medición (`resultados/medicion_2026-11-16/equivalencia_v1_v2.md`).
- Nota del 30 de noviembre de 2026 (R20): la tesis se sostiene solo con la versión 1. La comparación se regeneró con el código de
  la etiqueta `evaluacion-congelada` (`scripts/evaluacion/con_version_1.py`); sus 180 salidas son idénticas, byte a byte, a las
  de la versión 2, y los resultados no cambiaron. La regla de esta ficha no se modificó.
- Extracción sin revisión humana: sobre los documentos de la vía manual, para la comparación pareada, y sobre los 180 documentos
  del kit, para las Tablas G2, G3, G4 y G7.

## Análisis

- Exactitud por campo y global de cada vía, con intervalo de Wilson.
- Diferencia pareada (prototipo frente a gestor en el mismo campo del mismo documento), con intervalo bootstrap por documento, y
  McNemar exacto como contraste complementario.
- Los errores de digitación se agrupan en cuatro gestores: se informan por sesión, de forma descriptiva, sin inferencia en el nivel
  del gestor.

## Desviación y precisiones registradas el 22 de noviembre de 2026, antes de comparar

Se registraron después de leer un formulario de ejemplo para escribir el lector y de emparejar los 40 formularios con los kits por
el NIT, y antes de comparar cualquier valor digitado o extraído con la verdad. Prevalecen sobre lo dicho arriba.

- **Kit.** Los documentos de la medición fueron los del kit del 8 de noviembre (`sinteticos_kit_medicion_2026-11-08`, semilla
  3102), no los del kit de cuatro gestores (semilla 3104). Del kit 3104 salieron la hoja de apuntes y el orden de las sesiones
  (las 80 filas de la hoja coinciden con su asignación). Los dos kits tienen la misma estructura por par: en cada par, el mismo
  tipo de persona y los mismos documentos, y los estratos se cumplen en los 80 terceros de ambos (E3 con 1 a 2 personas
  relacionadas y E4 con 4 a 6); cambia el número exacto de personas dentro del estrato. La verdad de referencia es la del kit 3102.
- **Gemelos.** La vía manual se hizo siempre sobre el gemelo «a» y la asistida siempre sobre el «b», y no con el reparto de la
  hoja (20 y 20). Ningún gestor procesó el mismo documento en las dos vías.
- **Trámites.** Los 40 de la vía manual están en el ambiente de calidad con los números 327847 a 327886, uno por par; cada uno se
  empareja con su par por el NIT. El par que salió del análisis de tiempos (S03, trámite 18) es el PAR-19.
- **Identificación del titular de la cuenta.** El formulario no tiene ese campo: no se compara.
- **Fechas de los documentos.** El gestor digita la fecha del RUT, la del certificado de la cámara y la de la certificación
  bancaria al adjuntarlos: se comparan con `fecha_generacion_documento` del RUT y `fecha_expedicion` de los otros dos.
- **Campos de lista.** La ciudad, el banco, el tipo de cuenta y el código de la actividad se eligen de una lista de la plataforma;
  se comparan con las mismas reglas, y en el informe se separan de los campos escritos. La opción elegida se lleva al nombre del
  kit que contiene como palabras completas («07 - BANCO X S.A.» cuenta como «BANCO X»), sin mirar la verdad de ese documento; el
  tipo de cuenta, por «corriente» o «ahorro», y la actividad, por su código de cuatro dígitos.
- **Lo que no quedó guardado.** En el ambiente de calidad no aparecen, en parte de los trámites, las opciones de lista ni las
  filas de suplentes, junta y socios (se comprobó en pantalla con el trámite 327886). Según la regla, un campo vacío es un fallo; el
  informe separa las omisiones (campo vacío) de los valores distintos, porque no significan lo mismo.
- **Fecha del RUT.** La plataforma no acepta un RUT con más de 30 días. Donde el RUT del kit tenía más de 30 días el día de la
  sesión, el gestor no podía registrar su fecha: ahí no se compara y el informe dice en cuántos trámites pasó.

## Ajuste posterior a ver los resultados (22 de noviembre de 2026)

- **Ciudad.** La lista de la plataforma nombra la ciudad sin su designación («Bogotá») y el kit la escribe «Bogotá, D.C.». Con la
  lectura registrada, esas selecciones contarían como valores distintos sin serlo. Se agregó un segundo paso: si la opción no
  contiene el nombre del kit, se compara la ciudad de la opción («CO-11-Bogotá-BOGOTÁ») con el nombre del kit antes de la coma.
  El informe dice cuántas ciudades se reconocieron así.
- **Lector.** Se corrigieron dos lecturas del formulario: el teléfono y la identificación del representante quedan una línea
  más abajo cuando no se eligió la opción de la lista anterior (tipo de sociedad y tipo de documento). No cambia la regla:
  corrige la lectura de lo que sí quedó guardado.

## Lo que esta evaluación no mide

- La exactitud con documentos reales: los documentos del kit imitan el texto que leen los extractores, no el aspecto de los
  formularios oficiales, de modo que la exactitud del prototipo sobre ellos se espera alta por construcción.
- La tasa de error de digitación de la operación: la sesión fue observada, con documentos de texto plano y en un ambiente de
  pruebas.
