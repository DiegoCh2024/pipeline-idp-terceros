# Alternativas tecnológicas y justificación (M1)

Borrador para completar con las referencias. **Cada afirmación que necesita una referencia lleva la marca `[CITA]` y ninguna tiene
todavía una fuente:** el autor las completa con los artículos originales de los modelos y la documentación oficial de los
servicios, y verifica cada una antes de usarla. No se inventó ninguna referencia.

## La pregunta

La tesis evalúa un prototipo que clasifica tres documentos colombianos de vinculación (RUT, certificado de existencia y
representación legal, certificación bancaria) y extrae sus campos. El enfoque actual combina reglas y OCR. ¿Por qué ese y no otro?

## Las opciones

1. **Reglas más OCR** (el enfoque actual): lectura del texto con `pdfplumber` o Tesseract y extracción con expresiones regulares
   calibradas con documentos reales.
2. **Modelos de comprensión de documentos** que combinan texto, posición e imagen: LayoutLMv3 `[CITA: artículo original]` y Donut
   `[CITA: artículo original]`.
3. **Servicios gestionados de IDP:** AWS Textract `[CITA: documentación oficial]`, Google Document AI `[CITA: documentación oficial]` y
   Azure Document Intelligence `[CITA: documentación oficial]`.
4. **Modelos de lenguaje con salida estructurada:** se les da el texto o la imagen del documento y se les pide un JSON con los campos
   `[CITA: documentación del proveedor y literatura sobre extracción con LLM]`.

## Comparación

| Criterio | Reglas + OCR | LayoutLMv3 / Donut | Servicios gestionados | LLM con salida estructurada |
|---|---|---|---|---|
| **Datos etiquetados que necesita** | Ninguno para entrenar; los documentos se usan para escribir y calibrar las reglas | Un conjunto etiquetado para ajustar el modelo a documentos colombianos `[CITA]` | Los preentrenados no necesitan ajuste; los personalizables, un conjunto etiquetado `[CITA]` | Ninguno para empezar; ejemplos en el mensaje (few-shot) `[CITA]` |
| **Privacidad (Ley 1581 de 2012)** | Todo se procesa en el equipo o en el cuaderno del autor; el cuaderno corre en Colab, que es infraestructura remota de Google, y por eso a Colab solo llegan documentos sintéticos o sustituidos, nunca los reales | Se puede ejecutar en un equipo propio; el ajuste exige tener los documentos reales etiquetados | El documento sale a un tercero y puede cruzar la frontera: exige autorización del titular y revisar la regla de transferencia de datos a terceros países `[CITA: Ley 1581 de 2012, art. 26]` | Igual que los servicios si es una API externa; con un modelo local, como los modelos de comprensión |
| **Costo** | Horas de calibración; ejecución gratuita | Cómputo (GPU) para ajustar y para servir; licencias de cada modelo `[CITA]` | Pago por página `[CITA: tarifas vigentes]` | Pago por uso o cómputo propio `[CITA: tarifas vigentes]` |
| **Explicabilidad y auditoría** | Alta: cada campo sale de una regla que se puede leer y probar; el origen de cada valor queda registrado | Media a baja: una puntuación del modelo, sin regla que mostrar `[CITA]` | Baja a media: una confianza por campo, sin acceso al procedimiento `[CITA]` | Baja: el resultado puede variar entre ejecuciones y puede inventar valores `[CITA]` |
| **Desempeño esperado** | Alto en las plantillas que ya se vieron; frágil ante plantillas nuevas | Alto con datos suficientes `[CITA: resultados publicados]`; sin medir con estos documentos | Alto en documentos generales `[CITA]`; sin medir con RUT y cámaras colombianas | Alto en formatos variables `[CITA]`; sin medir y con riesgo de errores plausibles |

El desempeño de cada opción con **estos** documentos no está medido: la tabla dice qué esperar de la literatura y de la naturaleza
de cada enfoque, no cuál funciona mejor aquí.

## Por qué el enfoque actual

Los argumentos, de más a menos sólidos:

1. **Privacidad y autorización.** Los documentos traen identificaciones, direcciones y números de cuenta de terceros. Con reglas y
   OCR local no hay transmisión a un tercero, y la tesis puede afirmarlo. Con un servicio externo habría que resolver la
   autorización de cada titular y la transferencia internacional de datos `[CITA]`.
2. **Auditoría.** Un puntaje de extracción, un paquete que declara el origen de cada campo y una regla que se puede leer permiten
   explicar por qué un dato quedó como quedó. En el proceso hay controles posteriores (listas restrictivas, contabilidad) que
   dependen de saber de dónde salió cada valor.
3. **Pocos datos etiquetados.** El proyecto no tiene un conjunto grande de documentos reales etiquetados: un modelo que aprende
   los necesita `[CITA]`.
4. **Alcance acotado.** Son tres tipos de documento, con formatos muy regulares en dos de ellos (RUT, certificado) y una plantilla
   distinta por banco en el tercero.

## Lo que el enfoque no resuelve

- Una plantilla nueva (otro banco, otro formato de cámara) exige escribir una regla. Es el costo de no aprender de ejemplos, y es
  lo que mide el conjunto reservado (C4): cuántas plantillas no vistas rompen el extractor.
- El OCR de documentos escaneados o fotografiados pierde calidad, y el número de cuenta es el campo más frágil.
- Un modelo de comprensión de documentos o un LLM podrían leer mejor documentos de baja calidad; no se probaron.

## Experimento propuesto (no se ejecuta)

Comparar el extractor actual con un LLM con salida JSON sobre **documentos sintéticos**, con las mismas métricas de la evaluación
de la extracción (exactitud exacta, Precision, Recall, F1, CER y WER por campo), el mismo conjunto y los mismos intervalos:

1. Generar con `scripts/generar_documentos_sinteticos.py` un conjunto con la verdad conocida, con y sin degradación.
2. Pedirle a un modelo local (para no sacar nada) un JSON con los campos definidos y un mensaje fijo, con temperatura 0.
3. Medir con `scripts/evaluacion/evaluar_extraccion.py` ambos extractores sobre los mismos documentos y comparar con McNemar sobre
   aciertos y fallos por campo.
4. Reportar también el tiempo y la proporción de valores inventados (campos que el documento no trae y el modelo devuelve).

Limitación: con documentos sintéticos construidos por los mismos extractores que se evalúan, el resultado de las reglas sale
optimista; sirve para comparar enfoques entre sí, no para estimar el desempeño real.

## Referencias por completar

| Marca | Qué hay que citar |
|---|---|
| LayoutLMv3 | El artículo original del modelo |
| Donut | El artículo original del modelo |
| Textract, Document AI, Document Intelligence | La documentación oficial de cada servicio, con fecha de consulta |
| Extracción con LLM | La documentación del proveedor del modelo y un estudio de la literatura que respalde cada afirmación |
| Ley 1581 de 2012, art. 26 | El texto oficial (ya está en la lista de referencias de la tesis la Ley 1581 completa) |
| Tarifas | Las páginas de precios, con fecha de consulta |
