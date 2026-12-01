# Prueba de desafío: protocolo prerregistrado

> **Estado (30 de noviembre de 2026): no se ejecutó.** Antes de generar ningún documento, la asesora decidió que no se hacen
> mediciones nuevas y que la tesis se sostiene con los datos actuales y con la versión 1 del prototipo (R20 en
> `docs/plan-cierre-brechas.md`). El generador no se terminó, no se eligió semilla y no se corrió el prototipo. El protocolo
> se conserva sin cambios como registro de lo previsto.

Revisión de la asesora del 27 de noviembre de 2026, tarea R05 (comentarios 48, 88 y 91). Este protocolo se versiona en un commit
propio antes de escribir el generador del desafío y antes de generar ningún documento. Lo que dice aquí no se cambia después de ver
resultados; si algo tuviera que cambiar, se agrega como desviación con su fecha y su motivo.

## 1. Objetivo

Medir la robustez de las reglas de la versión 2 del prototipo (`evaluacion-congelada-v2`) frente a formatos, redacciones y tipos de
documento que el generador del kit no produce. El resultado vale para documentos sintéticos diseñados por el autor; **no estima la
exactitud con documentos reales.**

## 2. Independencia

- El generador del desafío lo escribe un agente sin el contexto de las sesiones de trabajo en que se leyeron las reglas del
  prototipo. Mientras lo escribe **no abre** `src/`, el cuaderno `Pipeline_IDP_Terceros.ipynb`, `scripts/generar_documentos_sinteticos.py`,
  `scripts/casos_sembrados.py`, `scripts/evaluacion/armar_kit_medicion.py`, `scripts/evaluacion/verdad_desde_kit.py`, `docs/ejemplos/`,
  `docs/diccionario-campos.md` ni ninguna carpeta `sinteticos*/`, y no busca en el repositorio fuera de lo permitido.
- Puede leer: este protocolo; el instrumento de medida, que no son las reglas (`scripts/evaluar_oe4.py`,
  `scripts/evaluacion/evaluar_extraccion.py`, `scripts/evaluacion/evaluar_clasificacion.py`, `scripts/evaluacion/estadistica.py`);
  `requirements.lock`, y los archivos que él mismo escribe.
- No ejecuta el prototipo ni ningún extractor de `src/` sobre los documentos del desafío. Puede leer sus propios PDF con pdfplumber
  para comprobar que tienen texto.
- Deja en `docs/desafio/registro-del-generador.md` la lista de los archivos que consultó.
- Nadie que haya leído las reglas modifica el generador: si hay que corregirlo, lo corrige el mismo agente.

## 3. Composición (95 documentos, todos PDF con texto)

Datos ficticios; marca de agua «DOCUMENTO SINTÉTICO — SIN VALOR LEGAL» en cada página; sin logos, escudos, sellos ni códigos de
verificación que funcionen; cámaras de comercio y bancos ficticios.

| Tipo | Cantidad | Detalle |
|---|---|---|
| RUT | 30 | 15 de personas naturales y 15 de jurídicas; de las jurídicas, 5 parciales (solo la primera hoja) |
| Certificado de existencia y representación legal | 20 | Cinco cámaras ficticias, cuatro certificados por cámara, cada cámara con su redacción |
| Certificación bancaria | 30 | Seis bancos ficticios, cinco certificaciones por banco, cada banco con su plantilla |
| Otros | 15 | Facturas, cotizaciones, certificados de retención, cartas genéricas y certificados de otra naturaleza (clase «otro») |

Las fechas de expedición quedan dentro de la vigencia que declara la tesis respecto de la fecha de referencia del kit: hasta 90
días para el RUT y hasta 30 para el certificado y la certificación.

## 4. Factores de variación

Cada documento lleva en el manifiesto los factores que tiene, para atribuir los errores. Por documento, uno a tres factores; cada
factor presente en al menos 10 documentos.

1. Orden y disposición de los campos distintos; etiqueta y valor en líneas separadas.
2. Sinónimos de las etiquetas («Nit.», «Identificación tributaria», «No. de identificación»; «Cta.», «Producto»).
3. Formato de los números: NIT con puntos, guion o espacios, con y sin dígito de verificación; dígitos del NIT separados por
   espacios, como en las celdas del RUT; cuentas con guiones, espacios o ceros a la izquierda.
4. Formato de las fechas: «15/11/2026», «2026-11-15», «15-NOV-2026», «noviembre 15 de 2026» y en letras («quince (15) de noviembre
   de dos mil veintiséis»).
5. Nombres y direcciones partidos en dos líneas; nombres con tildes, eñe y apellidos compuestos; razón social con sigla.
6. Representantes en tabla con columnas en otro orden, en texto narrativo («por acta n.º … se designó …») y con suplentes.
7. Texto de ruido: encabezados y pies repetidos en cada página, avisos legales y otros números (oficina, radicado, saldo promedio)
   cerca de los campos.
8. Certificados de varias páginas con el campo partido entre páginas.
9. Plantillas de banco que el desarrollo no vio (todas lo son, por construcción).

## 5. Campos y verdad de referencia

Los campos son los de la evaluación (Tablas 3 y E2 de la tesis; nombres en `scripts/evaluar_oe4.py`, `CAMPOS_CRITICOS`), con sus
reglas de comparación (`normalizar` del mismo archivo):

| Documento | Campo | Tipo de persona | Comparación | Alto riesgo |
|---|---|---|---|---|
| RUT | NIT | Ambas | Solo los dígitos | Sí, con el DV |
| RUT | Dígito de verificación | Ambas | Solo los dígitos | Sí, con el NIT |
| RUT | Razón social | Jurídica | Texto normalizado | No |
| RUT | Nombre completo | Natural | Texto normalizado | No |
| RUT | Dirección principal | Ambas | Texto normalizado | No |
| RUT | Ciudad | Ambas | Texto normalizado | No |
| RUT | Correo electrónico | Ambas | En minúsculas | No |
| RUT | Teléfono | Ambas | Solo los dígitos | No |
| RUT | Código de la actividad principal | Ambas | Solo los dígitos | No |
| RUT | Fecha de generación del documento | Ambas | Fecha con guiones | No |
| RUT | Casilla 53 (lista de códigos) | Ambas | Conjunto de códigos de dos dígitos | No |
| RUT | Representantes legales y socios (lista) | Jurídica, si trae las hojas 3 y 4 | Conjunto de números de identificación | Sí, los representantes |
| Certificado de cámara | NIT | Jurídica | Solo los dígitos | Sí |
| Certificado de cámara | Razón social | Jurídica | Texto normalizado | No |
| Certificado de cámara | Cámara de comercio emisora | Jurídica | Ciudad, texto normalizado | No |
| Certificado de cámara | Número de matrícula | Jurídica | Solo los dígitos | No |
| Certificado de cámara | Fecha de expedición | Jurídica | Fecha con guiones | No |
| Certificado de cámara | Último año renovado | Jurídica | Solo los dígitos | No |
| Certificado de cámara | Código CIIU principal | Jurídica | Solo los dígitos | No |
| Certificado de cámara | Representantes legales (lista) | Jurídica | Conjunto de números de identificación | Sí |
| Certificación bancaria | Banco | Ambas | Texto normalizado | No |
| Certificación bancaria | Nombre del titular | Ambas | Texto normalizado | Sí |
| Certificación bancaria | Identificación del titular | Ambas | Solo los dígitos | Sí |
| Certificación bancaria | Tipo de cuenta | Ambas | Texto normalizado | No |
| Certificación bancaria | Número de cuenta | Ambas | Solo los dígitos | Sí |
| Certificación bancaria | Fecha de expedición | Ambas | Fecha con guiones | No |

La verdad de cada campo es el valor que el generador escribe en el documento, registrado en el formato que lee la evaluación
(`scripts/evaluar_oe4.py`, plantilla de verificación: hojas Documentos, Campos_verificados, Personas_verificadas y Parámetros, y
la hoja Responsabilidades_verificadas para la casilla 53), con «ausente» para lo que el documento no trae. La verdad y el manifiesto
SHA-256 de los documentos también se guardan como JSON y CSV, que son los que se versionan.

## 6. Prerregistro, semilla y congelamiento

1. Este protocolo se versiona en un commit propio.
2. El agente escribe el generador (`scripts/desafio/`), lo prueba con semillas de desarrollo en carpetas temporales y registra los
   archivos que consultó. Ningún documento de desarrollo se conserva ni se procesa con el prototipo.
3. El generador se congela con la etiqueta `desafio-congelado`.
4. La semilla la elige la asesora o un tercero (A8). Antes de generar, su huella SHA-256 se versiona en
   `docs/desafio/semilla.sha256`; la semilla se publica después, con el manifiesto, para que cualquiera regenere el kit.
5. Se genera el kit una sola vez, con esa semilla y el generador congelado, en `sinteticos_desafio/` (carpeta que git ignora). La
   verdad y el manifiesto SHA-256 quedan en un commit antes de correr el prototipo.
6. La verdad pasa por la auditoría independiente de R06 (`scripts/evaluacion/auditoria_verdad.py --kit`) antes de correr el
   prototipo. Una discrepancia de la verdad se corrige en la verdad, se documenta y no toca el prototipo ni el generador.
7. El autor revisa el kit antes de la corrida.

## 7. Corrida y medición

- Una sola corrida, con `evaluacion-congelada-v2` y el mismo programa de evaluación, sin revisión humana. Ningún error se corrige
  en las reglas.
- Clasificación: matriz de confusión con la clase «otro», F1 por clase y F1 macro (`evaluar_clasificacion.py --otros`).
- Extracción, separada en campos simples, personas y códigos de la casilla 53, cada grupo con su denominador: F1 micro con su
  intervalo bootstrap por documento y el intervalo de Wilson; CER y WER de los campos de texto.
- Errores por factor de variación y por tipo de documento, y los documentos que rompieron el extractor, con su causa probable.
- Criterio: el mismo del plan, F1 ≥ 0,90 en la clasificación (macro) y en la extracción (micro). No se fija una cifra objetivo
  nueva.
- Informe en `resultados/desafio/`. Si el resultado es 100 %, se informa así, con la conclusión de que el desafío no fue lo
  bastante exigente para mostrar los límites de las reglas.

## 8. Tamaño

Unos 95 documentos y del orden de 600 campos simples. Con una exactitud cercana a 0,85, un intervalo de Wilson sin agrupamiento
tendría una semiamplitud de unos ±3 puntos; con el agrupamiento por documento sería mayor. El tamaño se eligió por el plazo y por
esa precisión, no para inferir.
