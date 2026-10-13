# Pruebas con documentos sintéticos y verificación de la anonimización

Dos herramientas para probar el prototipo (por ejemplo, en Colab) sin usar un documento real sin anonimizar.

- `scripts/generar_documentos_sinteticos.py`: genera RUT, certificados de cámara de comercio y certificaciones
  bancarias **ficticios**, con la verdad conocida.
- `scripts/verificar_anonimizacion.py`: comprueba que un archivo anonimizado **ya no contiene** los datos reales que se
  sustituyeron.

## 1. Por qué no se sube un documento real a Colab

Colab ejecuta el código en una máquina de Google. Subir un documento real es tratar los datos de un tercero fuera del
equipo propio, y borrarlo después no lo deshace. La regla del proyecto es anonimizar **en origen**, antes de subir
cualquier cosa, y confirmar con la empresa el alcance del acuerdo de confidencialidad antes de usar documentos reales.

## 2. Generador de documentos sintéticos

```bash
python scripts/generar_documentos_sinteticos.py --semilla 7 --cantidad 10 --salida sinteticos
python scripts/generar_documentos_sinteticos.py --semilla 7 --cantidad 10 --salida sinteticos --verificar
python scripts/generar_documentos_sinteticos.py --semilla 7 --cantidad 5 --salida sinteticos --degradar escaneo
```

Por cada tercero crea `SYN-0001_RUT.pdf`, `SYN-0001_CAMARA.pdf` (solo personas jurídicas) y `SYN-0001_BANCO.pdf`, y un
`verdad.json` con los valores que el prototipo debería extraer. Los nombres salen de listas genéricas, los números son
aleatorios, los correos son del dominio reservado `ejemplo.test` y los NIT tienen un dígito de verificación válido solo
para que el caso sea consistente. Cada página lleva al pie «Documento sintético de prueba, sin valor legal».

| Opción | Efecto |
|---|---|
| `--semilla` | Hace reproducible el conjunto: la misma semilla da los mismos documentos |
| `--tipo juridica\|natural` | Por defecto, 80 % jurídicas |
| `--degradar escaneo\|foto` | Además crea versiones sin texto (imagen con giro, desenfoque, ruido y compresión), para probar la ruta de OCR |
| `--verificar` | Extrae los PDF con texto con los extractores del proyecto y los compara con `verdad.json` |

Variantes que incluye: tres plantillas de certificación bancaria (estilo Bancolombia, Davivienda y Banco de Bogotá,
con distinto conector, orden y formato de fecha), dos formatos de fecha de expedición de la cámara de comercio,
cédulas con y sin puntos, NIT con y sin dígito de verificación en el banco, representantes principales y suplentes,
socios personas naturales y jurídicas.

### Qué demuestra y qué no

- **Sí:** que el flujo corre de punta a punta y que, con texto limpio, los extractores recuperan lo que se escribió.
  Con 60 terceros mixtos y 15 personas naturales, la ida y vuelta no tuvo ningún fallo.
- **No:** que el prototipo funcione con los documentos reales. Los documentos imitan el **texto** que leen los
  extractores, no el aspecto de los formularios oficiales, y se construyeron leyendo los propios extractores: un
  extractor y un generador escritos por la misma persona tienden a coincidir. La medida válida de exactitud es la del
  conjunto de prueba con documentos reales anonimizados.
- Las versiones degradadas no se probaron con OCR en este equipo (no hay Tesseract instalado); sí se comprobó que no
  tienen capa de texto y que el prototipo las enruta a la ruta de OCR.

### Observaciones sobre los extractores (halladas al construir el generador)

1. El extractor de la certificación bancaria recorta el punto final del nombre del titular (`S.A.S.` queda `S.A.S`).
   Es inocuo para la comparación por similitud, pero el valor extraído no es idéntico al del documento.
2. Si en la hoja 4 del RUT la línea del porcentaje de participación trae a continuación la fecha de ingreso, el
   porcentaje se lee mal (`60.00` + `20240101` queda `60.0020240101`) y la fecha se pierde. **No se sabe si los RUT
   reales traen esa fecha en esa línea**: hay que comprobarlo con el conjunto de desarrollo. El generador no la escribe.
3. La casilla 89 (estado actual) no se genera: el catálogo local no tiene un código de «activo». El extractor emite
   la advertencia «No se pudo extraer Estado actual», que en estos documentos es esperada.

## 3. Cómo probar en Colab con documentos sintéticos

1. Comprimir el proyecto **sin PDF ni datos reales** (el `.gitignore` ya excluye los PDF) y subir el `.zip` a Colab, o
   abrir el cuaderno `Pipeline_IDP_Terceros.ipynb` y subir los PDF sintéticos con la celda de carga.
2. En una celda: `!unzip -q proyecto.zip && pip install -q -r requirements.txt`.
3. Para el OCR (solo si se usan las versiones degradadas): `!apt-get -qq install tesseract-ocr tesseract-ocr-spa`.
4. Generar y verificar: `!python scripts/generar_documentos_sinteticos.py --semilla 7 --cantidad 5 --salida sinteticos --verificar`.
5. Cargar los PDF de `sinteticos/` en el cuaderno y ejecutarlo.
6. No montar Drive, no guardar el cuaderno con las salidas (*Editar → Borrar todas las salidas*) y al terminar
   *Entorno de ejecución → Desconectar y eliminar entorno*.

## 4. Verificación de la anonimización

Cuando se use un documento real anonimizado a mano, antes de subirlo:

1. Crear una **lista de los identificadores originales** (NIT, cédulas, nombres, correo, teléfono, número de cuenta),
   un valor por línea, **fuera del repositorio**. El script se niega a leer una lista que esté dentro del repositorio y
   no esté ignorada por git.
2. Ejecutar:

```bash
python scripts/verificar_anonimizacion.py --identificadores ../privado/originales.txt carpeta_anonimizada/
python scripts/verificar_anonimizacion.py --identificadores ../privado/originales.txt rut_anonimizado.pdf --ocr
```

Busca cada identificador en el nombre del archivo y de sus carpetas, en el texto de cada página, en los metadatos, las
anotaciones y los campos de formulario, en los bytes sin comprimir del archivo y, con `--ocr`, en el texto que se lee de
las imágenes. Los números se encuentran con cualquier separador (`900.150.015-8`, `900 150 015`, `9001500158`) y el NIT
también sin dígito de verificación; los nombres, en cualquier orden de las palabras (el RUT los escribe «apellidos
nombres» y la cámara «nombres apellidos»).

**No imprime los identificadores.** Dice el número de orden, el tipo y dónde apareció. Si el nombre del archivo es el
hallazgo, tampoco imprime el nombre.

| Salida | Significa |
|---|---|
| 0 | Sin hallazgos y todo verificado |
| 1 | Hay hallazgos: el archivo aún contiene datos reales; no usarlo |
| 2 | Sin hallazgos, pero hay partes que no se pudieron verificar (imágenes sin `--ocr`, formatos desconocidos) |
| 3 | Error de uso (lista dentro del repositorio, rutas que no existen) |

### Límites

- Solo busca lo que está en la lista: un dato real que se olvidó de incluir no se encuentra. Incluya todos los
  identificadores del documento, también los de los representantes y los socios.
- Una persona que escribió el dato **de forma distinta** (con un error de digitación, por ejemplo) puede no coincidir.
- Un PDF o una foto que es solo imagen no se puede verificar sin OCR, y el OCR no es perfecto: un resultado «limpio» en
  una imagen es una señal, no una prueba.
- Los códigos QR y de barras de los documentos reales pueden contener el NIT o el número de formulario; si el
  documento los tiene, hay que revisarlos a mano.
- Borre la lista de identificadores originales cuando termine: es la lista de los datos que se quería proteger.

## 5. Estructura de un documento real sin mostrar sus datos

Cuando un extractor falla con un documento real (por ejemplo, la hoja 4 del RUT no recupera el nombre ni el
porcentaje de los socios), el diseño del documento es lo que hay que ver, no sus datos.
`scripts/estructura_sin_datos.py` lee el texto de cada página como lo reciben los extractores y lo enmascara:

```bash
python scripts/estructura_sin_datos.py rut.pdf --paginas 4
python scripts/estructura_sin_datos.py rut.pdf --paginas 4 --etiquetas-por-forma --salida estructura_hoja4.txt
```

Cada dígito pasa a `9` y cada letra a `X` o `x`; se conservan los números de casilla (`98.`), el número de hoja, las
palabras del vocabulario de etiquetas del formulario (y las descripciones públicas de los catálogos del proyecto) y
algunas palabras de enlace. Un nombre, una razón social, una dirección, un correo o un número no aparecen.

```
42. Correo electrónico xxxxxxxx9xxxxx9x@xxxxxxx.xxxx
104. Primer apellido 105. Segundo apellido 106. Primer nombre 107. Otros nombres
XXXXXX XXXXXX XXXXX XXXXXXX
```

Al final lista las **palabras conservadas**. Revíselas antes de compartir el resultado: si alguna es un dato personal
(una palabra del vocabulario que en ese documento sea un apellido, por ejemplo), no lo comparta. Si el formulario trae
etiquetas que el vocabulario no conoce y salen enmascaradas, se agregan con `--conservar palabra1,palabra2`;
`--etiquetas-por-forma` conserva además las líneas de casilla que no tienen valores (es más legible y menos estricto).

Límites: el enmascarado protege el texto, no la imagen; un PDF escaneado sale sin capa de texto. Con un documento real,
el resultado es una señal para depurar, no una certificación de anonimato: conviene que quien lo comparte lo lea antes.

## 6. Sustitución en origen de un documento real

Cuando hay que usar un documento real en un servicio en línea (por ejemplo, Colab), los datos se sustituyen **antes, en
el equipo de quien tiene el documento**: `scripts/sustituir_en_origen.py`. Sirve para PDF con texto.

```bash
python scripts/sustituir_en_origen.py P01 rut.pdf camara.pdf banco.pdf --salida sustituidos --comprobar-lectura
```

**Ojo con el conjunto reservado:** leer los campos con los extractores es pasar el documento por el prototipo. Para los documentos que deben llegar vírgenes a la evaluación, use `--sin-extractores` junto con `--extra` (la lista de valores la escribe la persona, y el NIT con DV se sustituye conservando un DV válido), o haga la sustitución con extractores solo después de crear la etiqueta `evaluacion-congelada` y sin corregir el código por lo que se vea (`docs/manejo-de-documentos-autorizados.md`).

Lee los campos con los extractores del proyecto y reemplaza los valores que identifican a alguien por valores sintéticos
del mismo formato (NIT con dígito de verificación válido, igual en los tres documentos; cédulas, cuentas y teléfonos con la
misma longitud y separadores; nombres palabra por palabra; correos y dirección genéricos). Conserva fechas, códigos de
actividad y de responsabilidad y las etiquetas. **No imprime ningún valor**, ni los reales ni los sintéticos.

Al terminar comprueba con el verificador de anonimización que no quedó ningún valor original, y con `--comprobar-lectura`
que los extractores leen lo mismo en el original y en el sustituido (por nombre de campo, sin valores).

Límites:

- El PDF de salida se **regenera desde el texto**: conserva el orden y el contenido de las líneas, pero no el diseño visual,
  y no trae imágenes, códigos QR ni de barras ni metadatos. No sirve para PDF escaneados ni fotografías (se rechazan).
- Solo sustituye lo que los extractores leen. Los datos de páginas que no se extraen (contador, establecimientos) quedan
  sin tocar: la herramienta marca las **líneas con palabras que no son etiquetas** y las **secuencias largas de
  dígitos** para revisarlas en el PDF de salida, y se pueden agregar valores con `--extra`.
- La tabla de equivalencias vive solo en memoria. Con `--mapa-salida` se guarda en un archivo que contiene datos reales:
  la herramienta se niega a guardarlo dentro del repositorio y debe borrarse al terminar.
- Un participante por ejecución, para que los tres documentos compartan los mismos reemplazos.

Protocolo completo de la prueba con documentos de participantes: `docs/protocolo-prueba-real.md`.

