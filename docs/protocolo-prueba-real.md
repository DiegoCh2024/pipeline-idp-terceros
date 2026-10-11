# Protocolo de la prueba en vivo con documentos de participantes

Prueba que pidió la asesora: verificar el funcionamiento del prototipo con documentos reales, en una sesión en vivo con
cada participante, con consentimiento informado. Está descrita en el Apéndice N de la tesis. Este archivo es la lista de
verificación operativa.

**Decisión de diseño (11 de octubre de 2026): los datos reales se sustituyen en origen, en el equipo del autor.** Como
Google Colab ejecuta el código en servidores de Google, a Colab solo se suben documentos **ya sustituidos**: los valores
que identifican a personas o empresas se reemplazan por valores sintéticos del mismo formato, con
`scripts/sustituir_en_origen.py`. Los originales no salen del equipo del autor y se eliminan al terminar.

## Qué hace y qué no hace la sustitución

- Sustituye NIT (con dígito de verificación válido, el mismo en los tres documentos), cédulas, cuentas, teléfonos,
  matrícula, número de formulario, nombres y razones sociales (palabra por palabra), correos, dirección y código de
  verificación. Conserva fechas, códigos de actividad y de responsabilidad y las etiquetas del formulario.
- Genera un **PDF nuevo a partir del texto** del original: conserva el orden y el contenido de las líneas, pero no el
  diseño visual, y no incluye imágenes, códigos QR ni de barras ni metadatos. Por eso la prueba verifica la **lectura del
  texto**, no la del aspecto del documento.
- Solo funciona con **PDF con texto**. Un PDF escaneado o una fotografía se rechazan: hay que enmascararlos a mano.
- Solo sustituye lo que los extractores leen. Los datos de páginas que no se extraen (por ejemplo, el contador o los
  establecimientos del RUT) **no se sustituyen**: la herramienta marca las líneas con palabras que no son etiquetas y las
  secuencias largas de dígitos, y hay que revisarlas en el PDF de salida antes de subirlo.

## Decisiones que hay que tomar antes de la primera sesión

| Decisión | Recomendación |
|---|---|
| Tamaño de la muestra | Lo fija la asesora. Es una prueba de funcionamiento, no de potencia estadística. Conviene cubrir persona natural y persona jurídica, y, si se consigue, un RUT parcial. Con pocos participantes, reportar caso por caso |
| Personas jurídicas | Los documentos traen datos de representantes y socios, que no firman. Quien firma declara contar con su autorización; si no, esas personas se enmascaran antes (la herramienta sustituye sus nombres y cédulas igual) |
| Texto del consentimiento | Plantilla en `docs/consentimiento-informado-prueba-real.docx`. **La asesora (y, si es posible, el área jurídica de la universidad) debe revisarla.** Es una plantilla, no asesoría legal |
| Verdad de referencia | La del documento sustituido: el participante confirma, viendo el documento sustituido, que cada valor extraído coincide con lo que dice. Es la misma regla que la tesis usa para los documentos sustituidos (Apéndice C) |

## Antes de cada sesión

- [ ] Código congelado: anotar la etiqueta y el identificador de la versión del prototipo (`git log -1`).
- [ ] Consentimiento firmado y guardado **por separado** de los documentos, fuera del repositorio.
- [ ] Documentos originales recibidos por un medio que el participante autorice, en una carpeta de trabajo **fuera del
      repositorio y fuera de Drive**.
- [ ] Sustituir (un participante por ejecución, para que los tres documentos compartan los mismos reemplazos):
      `python scripts/sustituir_en_origen.py P01 rut.pdf camara.pdf banco.pdf --salida sustituidos --comprobar-lectura`
- [ ] Revisar el resultado: debe decir «SIN valores originales en las salidas». Abrir cada PDF de salida y mirar las
      posiciones marcadas con «REVISAR A MANO». Si el extractor no leyó un dato (contador, establecimientos), se agrega a
      una lista (`--extra lista.txt`, un valor por línea, fuera del repositorio) y se vuelve a ejecutar.
- [ ] `--comprobar-lectura` debe decir que los extractores leen lo mismo en el original y en el sustituido. Si un campo
      difiere, la sustitución cambió la estructura: anotarlo, no se puede usar ese documento para esa prueba.
- [ ] Comprobación independiente (opcional): `python scripts/verificar_anonimizacion.py --identificadores
      lista_de_originales.txt sustituidos/` con una lista que el participante o el autor escriban a mano.
- [ ] Solo entonces, subir a Colab **los PDF de la carpeta `sustituidos/`** (`P01_RUT.pdf`, `P01_CAMARA.pdf`,
      `P01_BANCO.pdf`). Los nombres no llevan NIT ni nombre.
- [ ] Entorno limpio: en Colab, *Desconectar y eliminar entorno* y abrir el cuaderno limpio (sin salidas).

## Durante la sesión (con el participante presente)

- [ ] Ejecutar el cuaderno celda por celda hacia abajo. No montar Drive. No compartir el enlace temporal de la interfaz.
- [ ] Mostrar el documento sustituido y el valor extraído de **cada campo**; el participante dice si coincide con lo que
      se ve. Anotar en una hoja con el código del participante: campo y si coincide.
- [ ] Anotar: estado de los dos paquetes, decisión de aprobación y su motivo, cualquier error del sistema (texto exacto
      del mensaje) y la duración de la ejecución.
- [ ] Cuestionario de usabilidad (Apéndice B).

## Después de cada sesión

- [ ] **Eliminar los PDF originales** de todos los lugares donde estén (descargas, carpeta de trabajo, correo, papelera)
      y el archivo de equivalencias, si se guardó (`--mapa-salida`): contiene datos reales.
- [ ] En Colab: *Desconectar y eliminar entorno*. No guardar el cuaderno con las salidas.
- [ ] Los PDF sustituidos son sintéticos: pueden conservarse en el equipo de trabajo (nunca en el repositorio).
- [ ] Conservar solo: código del participante y cifras de la sesión.

## Qué reportar (Tabla G13 de la tesis)

Por participante (código): campos que coinciden frente a los comparados, estado de los paquetes, decisión de aprobación,
defectos hallados. Los defectos se documentan y se corrigen en una versión posterior; esa corrección **no** se evalúa con
los mismos participantes.

## Límites que hay que declarar

- La sustitución regenera el PDF desde su texto: no se prueba el diseño visual ni el OCR.
- La verdad de referencia es lo que se ve en el documento sustituido. Si el extractor leyó mal un dato del original, la
  herramienta no lo sustituye bien: por eso se revisan las líneas marcadas y se usa el verificador.
- La fecha de ingreso de un socio en la misma línea que su porcentaje (hoja 4 del RUT) rompería la lectura del
  porcentaje; está documentado en `docs/pruebas-con-documentos-sinteticos.md`.
