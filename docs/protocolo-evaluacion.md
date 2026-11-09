# Protocolo de evaluación

Define cómo se mide el prototipo para que el resultado diga qué tan bien funciona con documentos que no conoce y no cuánto
recuerda de los que ya vio (C4 del plan de cierre de brechas). Todo lo que se mide sale de aquí; ninguna medida se agrega
después de ver un resultado.

## 1. Los dos conjuntos

| Conjunto | Qué es | Para qué se usa |
|---|---|---|
| **Desarrollo** | Los documentos reales con los que se escribieron y corrigieron las reglas, más los documentos sintéticos y los casos con defectos sembrados | Escribir reglas, ajustar los modelos, analizar la relación entre puntaje y error y elegir el umbral |
| **Reservado** | Documentos reales que nunca pasaron por el prototipo, de bancos y cámaras variados (idealmente de 20 a 30) | Reportar el desempeño, una sola vez, con el código congelado |

Un documento del conjunto reservado que se abre con el prototipo antes de la evaluación deja de ser reservado. Un documento que
se usó para ajustar el prototipo no pasa nunca al conjunto reservado.

El inventario de cada documento (`docs/inventario.yaml`) dice a qué conjunto pertenece y si motivó una regla nueva. Las cifras de
documentos del informe salen de ahí: `python scripts/inventario_resumen.py`.

## 2. Antes de abrir el conjunto reservado

1. Registrar cada documento reservado en `docs/inventario.yaml` con `conjunto: reservado`.
2. Etiquetar el valor verdadero de cada campo crítico **directamente del documento**, en la plantilla de verificación, que se prepara
   desde el inventario (`python scripts/evaluacion/preparar_verificacion.py verificacion.xlsx --conjunto reservado`) y se revisa con
   `python scripts/evaluacion/validar_verificacion.py` (formatos, DV, campos pendientes y valores reales que no deben estar). Nunca se usa la salida del prototipo como punto de partida:
   sesga el resultado hacia el sistema. Si es posible, una segunda persona revisa una muestra y se reporta el acuerdo entre
   anotadores (kappa de Cohen: `python scripts/evaluacion/acuerdo_anotadores.py`).
   Los documentos son datos de terceros: ver `docs/manejo-de-documentos-autorizados.md` (carpeta cifrada, enmascarado antes de Colab,
   y la sustitución sin pasar el documento por el prototipo).
   **Reglas de escritura** (Tabla C1 de la tesis), más esta, fijada el 8 de noviembre de 2026, antes de abrir el conjunto:
   - `camara_comercio_emisora` se escribe como la **ciudad que identifica a la cámara** («Bogotá», no «Cámara de Comercio de
     Bogotá»). La regla no existía y el campo quedaba sin definir.
   - El NIT de una persona natural es su número de cédula y puede tener menos de 9 dígitos; el validador lo acepta.
   - Las identificaciones se escriben con los dígitos tal como aparecen: si la certificación bancaria pega el DV al NIT del
     titular, el DV va incluido. Los socios del RUT se escriben sin el DV, que el RUT trae en una casilla aparte.
3. Diligenciar la hoja `Parametros` de esa plantilla: `fecha_referencia` (la fecha de carga de los documentos), para que la
   vigencia no dependa del día en que se corra la evaluación.
4. Dejar el código en el estado que se va a evaluar (todas las pruebas en verde, `python scripts/verificar_consistencia.py` sin
   diferencias, el escáner de privacidad sin hallazgos) y crear la etiqueta:
   ```bash
   git tag evaluacion-congelada
   ```
5. Desde ese momento no cambia nada en `src/`, en el cuaderno ni en `config/`. Solo se trabaja en `scripts/evaluacion/`, en
   `docs/` y en el informe. `python scripts/evaluacion/verificar_congelamiento.py` comprueba que el código coincide con la
   etiqueta, y toda corrida de evaluación lo llama primero y aborta si no coincide.

## 3. Regla de no corrección

Si un documento reservado rompe el extractor, **no se corrige**: se reporta como error, con su causa, y es un resultado válido.
Corregir el código con lo que muestra el conjunto reservado lo convierte en conjunto de desarrollo y obliga a conseguir otro.

Si un error de etiquetado se descubre después de abrir el conjunto, se corrige la etiqueta y se documenta el cambio, sin volver a
ajustar el prototipo.

## 4. Qué se mide

Con las medidas y los criterios fijados de antemano (Tabla 5 de la tesis):

- **Extracción** (`scripts/evaluacion/evaluar_extraccion.py`): exactitud exacta, Precision, Recall, F1, CER y WER por campo crítico y
  por estrato (PDF con texto y escaneado, tipo de documento), con intervalo de confianza del 95 % por bootstrap (2 000
  remuestreos, semilla fija) y de Wilson para las proporciones. Criterio: F1 de 0,90 o más en PDF con texto.
- **Calibración del puntaje** (`scripts/evaluacion/calibrar_umbral.py`): el umbral se elige en el conjunto de desarrollo con un
  criterio de costo explícito y se aplica una sola vez al conjunto reservado.
- **Tiempos y usabilidad** (`scripts/evaluacion/analizar_tiempos.py`): Wilcoxon pareado, mediana de la diferencia con intervalo,
  tamaño del efecto y SUS.
- **Concentración al cierre de mes** (`scripts/evaluacion/analizar_concentracion.py`): prueba binomial y chi-cuadrado.

## 5. OCR real

Ningún resultado depende de un OCR simulado. La extracción de los documentos escaneados se corre en Colab con Tesseract real, y
`resultados/entorno.json` (versión de Tesseract, idiomas, Python, paquetes) queda junto a las salidas. Los casos que antes se
probaron con OCR simulado se vuelven a correr con OCR real y se marcan así en el informe. Se reporta además la distribución de la
confianza media de los escaneados del conjunto reservado: si el umbral de 60 no separa bien los legibles de los ilegibles, se
dice; no se cambia en esa fase.

## 6. Documentos de desarrollo que motivaron una regla nueva

Cada documento de desarrollo que obligó a escribir o cambiar una regla queda marcado en el inventario con el commit de esa regla.
La proporción de esos documentos sobre el total de desarrollo (`python scripts/inventario_resumen.py`, tabla «Documentos de
desarrollo que motivaron una regla nueva») es la medida del sobreajuste: cuanto mayor, menos se puede esperar que las reglas
generalicen.

## 7. Qué se publica

Los resultados (`resultados/*.md`) y los archivos `entorno.json` y de parámetros que los acompañan. Nunca los documentos, los
valores verificados ni la tabla que relaciona un código con su documento original.
