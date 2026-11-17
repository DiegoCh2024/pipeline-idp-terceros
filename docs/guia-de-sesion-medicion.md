# Guía de la sesión de medición (vía manual y vía asistida)

Complementa `docs/protocolo-evaluacion.md` y el protocolo de medición de tiempos. La usa quien observa la sesión. Cubre lo que el
cuaderno congelado exige y que el protocolo no dice: cómo preparar Colab, qué escribir en los campos de la interfaz para que no quede
ningún dato de un gestor, y cómo cerrar la sesión sin dejar rastro.

Reglas que mandan sobre todo lo demás:
- **Ningún nombre, cargo, hora del día ni foto de un gestor** en el cuaderno, en la hoja de captura ni en las notas.
- **Los tiempos salen solo del cronómetro y de los apuntes manuscritos**; ningún tiempo se corrige por cálculo.
- **El código del cuaderno no se cambia** durante la sesión: está congelado (etiqueta `evaluacion-congelada`).

## 1. Antes del día

- [ ] En el repositorio: `python scripts/evaluacion/verificar_congelamiento.py` debe decir que el código coincide con la etiqueta.
- [ ] El kit vale hasta la fecha de `registro_del_kit.json` (la cámara y la certificación tienen hasta 20 días al generarse y el
      prototipo las rechaza a los 30). **No medir en los últimos siete días del mes.**
- [ ] La plataforma rechaza la fecha de un RUT de más de 30 días. El armador del kit acota la fecha del RUT para que eso no ocurra
      dentro de la vigencia (`EDAD_MAXIMA_RUT_AL_GENERAR` en `scripts/evaluacion/armar_kit_medicion.py`). Un kit generado antes de
      esa corrección no sirve para la vía manual.
- [ ] Si un kit anterior ya se cargó en el ambiente de calidad, el kit nuevo se arma con `--excluir-nits` y el archivo
      `nits_a_verificar.csv` del anterior, para que el control de duplicidad no convierta una creación en una actualización.
- [ ] Los NIT de `4_verdad_y_manifiesto/nits_a_verificar.csv` se buscaron en la copia del maestro del ambiente de calidad y ninguno existe.
- [ ] Imprimir `5_hojas_de_asignacion/hojas_de_asignacion.html` (una hoja por sesión, sin espacio para nombres).
- [ ] Preparar un sobre con un papel por cada código de sesión del kit (S01, S02…). El gestor saca uno al azar al empezar; **nadie anota
      quién recibió cuál**.
- [ ] Copia de trabajo de la hoja de captura (`3_hoja_de_captura.xlsx`) y cronómetro con vueltas. La hoja ya trae la verdad de
      referencia (`Documentos`, `Campos_verificados`, `Personas_verificadas`), llenada desde el kit con
      `python scripts/evaluacion/verdad_desde_kit.py KIT --pdfs KIT/6_pdfs_por_doc_id`, y el esqueleto de `Digitacion_manual`.
- [ ] **Digitacion_manual:** después de cada trámite manual, transcribir en `valor_digitado` lo que el gestor guardó en el
      formulario (exportación o captura sin datos del gestor). Una celda vacía significa que el gestor dejó el campo vacío. El
      esqueleto trae solo los campos que el gestor digita (dirección, ciudad, correo, teléfono, actividad y datos bancarios); si el
      formulario no pide alguno, borrar su fila y anotarlo.
- [ ] Equipo de la vía asistida con el navegador limpio: sin sesiones abiertas de otras cuentas y con la carpeta de descargas vacía.

## 2. Preparar Colab (una vez por sesión)

1. Abrir una sesión nueva de Colab y **subir** el archivo `Pipeline_IDP_Terceros.ipynb` desde Archivo → Subir cuaderno. **No abrirlo
   desde Drive ni guardar una copia en Drive**: Colab guarda las salidas con el cuaderno.
2. **No montar Drive.** No compartir ningún enlace de la interfaz.
3. Agregar una celda **temporal** al principio y ejecutarla (mientras no se corrija la instalación, brecha T11):

   ```
   !apt-get update -qq
   !apt-get install -y -qq tesseract-ocr tesseract-ocr-spa poppler-utils
   !pip install -q pdfplumber pdf2image pytesseract "pillow<13" gradio rapidfuzz jsonschema
   !tesseract --version | head -1
   !pdftoppm -v 2>&1 | head -1
   ```

   Las dos últimas líneas muestran las versiones de Tesseract y de poppler: se anotan (no son datos personales).

   Sin el `apt-get update`, poppler falla con un error 404; sin `pillow<13`, gradio avisa de un conflicto.
4. Ejecutar todo: Entorno de ejecución → Ejecutar todo.
5. El cuaderno se detiene dos veces pidiendo subir archivos (secciones «Cargar tus RUT» y «Cargar tus Cámara de Comercio»). Son
   demostraciones del extractor y no parte del trámite: **pulsar «Cancel upload» en las dos**. Si el navegador ofrece descargar
   archivos JSON vacíos, bloquearlos o cancelarlos.
6. Al final aparece la interfaz de Gradio. Anotar las versiones de Tesseract y de poppler del paso 3 en `observaciones` de la primera
   fila de la sesión. El cuaderno también las guarda en `resultados/entorno.json` dentro del entorno de Colab, que se elimina al terminar.

## 3. Preparar cada trámite (antes de arrancar el cronómetro)

El observador crea el trámite y deja listo el punto de partida. La vía asistida empieza cuando el gestor carga el primer PDF.

1. Primera pestaña (generar invitación). Tipo de flujo: el del canal de excepción, en el que carga el solicitante interno.
2. NIT, tipo de persona y razón social: los del tercero sintético de ese trámite (están en `verdad_kit.json`; son ficticios).
3. Tipo de relación: «proveedor». **Solicitante interno: el código de sesión** (nunca un nombre).
4. Generar, copiar el código de trámite y pegarlo en la pestaña **Portal del proveedor**; «Abrir enlace».
5. Medio de pago según el estrato: **E1, tarjeta** (débito o crédito); **E2, E3 y E4, transferencia bancaria**. En transferencia la
   certificación bancaria es obligatoria.

## 4. Vía asistida (el gestor trabaja; el observador cronometra)

- **Inicio:** el gestor carga el primer PDF. Vueltas: al terminar la extracción y al terminar la revisión de alertas. Anotar el
  número de alertas y los campos que el gestor corrigió.
- **Cierre del trámite (fase 6).** El cuaderno **exige** estos campos y los guarda en el payload y en la base simulada del ERP, así que se
  llenan así:
  - «Nombre de quien diligencia»: **el código de sesión**.
  - «Cargo de quien diligencia»: **gestor**.
  - Casilla de veracidad: marcada.
  - Autorización del titular: marcada, con medio **«Otro»** y el texto **«documento sintético de la medición»**. Es lo que
    corresponde: con documentos sintéticos no hay titular real.
- **Fin:** el prototipo entregó los paquetes. Si un documento se rechaza por vigencia, no se corrige el código: el par se marca incompleto.
- **No se usa** la pestaña «Revisión manual»: es de otro rol (compliance) y está fuera del alcance de la medición. Si alguien la abre,
  «Nombre de quien revisa» también lleva el código de sesión.

## 5. Vía manual (plataforma, ambiente de calidad)

Se hace como indica el protocolo (sección «Qué se mide en cada vía»): trámite ya creado, PDF a la mano, una vuelta al cerrar cada
sección, la carga de documentos como vuelta propia, las secciones sin soporte con la ficha del proveedor del canal de excepción, y todos los
representantes. **Antes de detener el cronómetro, el observador comprueba que el formulario coincida con los documentos**; si falta algo, el
trámite se marca incompleto.

## 6. Durante la sesión

- Sin ayuda: el observador no responde preguntas sobre el contenido de los documentos.
- Respetar la secuencia de la hoja de asignación (MA o AM) y el gemelo de cada vía.
- Al menos cinco minutos de pausa entre los dos trámites de un par. Sesiones de ocho trámites como máximo.
- **Kit de una sola sesión por gestor** (`--gestores 4`: cuatro sesiones de 10 pares, 20 trámites cada una). Se usa cuando los
  gestores solo tienen un día. Pasa de los ocho trámites del protocolo y se declara como desviación. Hacer una pausa de 15 minutos
  después del quinto par (marcada como PAUSA en la hoja de asignación) y anotar su duración en `interrupciones_min` del trámite
  siguiente. La posición del trámite en la sesión, que ya trae la hoja, permite ver el efecto de la fatiga.
- Cada interrupción se anota solo con su duración y su causa, nunca con la hora.
- Un par que se aparte de la asignación o deba excluirse se anota en `observaciones` con la palabra «excluido» y el motivo.
- Capturas de pantalla solo si no muestran nada de la persona; sin grabación de pantalla, voz ni imagen.

## 7. Al terminar la sesión

- [ ] Colab: **Entorno de ejecución → Desconectar y eliminar entorno**. Cerrar la pestaña sin guardar el cuaderno. No exportar el payload.
- [ ] Vaciar la carpeta de descargas del navegador y la papelera.
- [ ] En el ambiente de calidad, al cerrar la **última** sesión: pedir que se borre lo cargado y dejar constancia de la fecha.
- [ ] Guardar los apuntes manuscritos del cronómetro fuera del repositorio.
- [ ] La hoja de captura lleva solo duraciones, códigos y observaciones; revisar que no tenga horas del día ni nombres.
- [ ] Después de la última sesión: `python scripts/evaluacion/preparar_tiempos.py` y luego `analizar_tiempos.py`. La copia de análisis
      descarta la hoja con columnas de hora.

## 8. Si algo falla

| Situación | Qué hacer |
|---|---|
| poppler o tesseract no aparecen | Repetir la celda temporal de instalación y volver a ejecutar todo |
| Gradio se desconecta | Reiniciar la interfaz; el trámite en curso se pierde: marcar el par incompleto y repetirlo con el gemelo según la asignación |
| Un documento se rechaza por vigencia | Revisar la fecha del kit; si venció, el par se marca incompleto. No se cambia el código |
| El cronómetro se detuvo tarde o temprano | Se anota en `observaciones`; el tiempo no se corrige por cálculo |
| Alguien escribió un nombre en la interfaz | Eliminar el entorno de Colab sin exportar nada y repetir esa parte con el código de sesión |

## 9. Qué no hacer

- No escribir nombres, cargos reales ni horas del día en ninguna parte.
- No guardar el cuaderno con salidas ni mover los PDF de la medición fuera del equipo de trabajo.
- No usar un documento del piloto ni de la familiarización.
- No cambiar el código del cuaderno para que el prototipo «salga mejor».
