# Ejecutar el prototipo en un equipo propio (sin Google Colab)

Sirve para la sustentación o para cualquier prueba en la que se carguen documentos que **no pueden salir del equipo**. Google Colab
ejecuta el código en servidores de Google: subir allí un documento con datos reales es enviarlo a un tercero. Con esta guía el
cuaderno corre en Jupyter, en el portátil, y los documentos no salen de él.

Esto no cambia el prototipo ni el código congelado (`evaluacion-congelada`): es el mismo cuaderno. Lo único que se agrega es un
sustituto de `google.colab.files` (`scripts/ejecucion_local/`) para que las dos celdas que cargan archivos funcionen fuera de Colab.

## Qué se probó y qué no

Probado en este equipo, con un entorno nuevo y documentos sintéticos:

- El cuaderno completo se ejecutó de principio a fin, desde una carpeta vacía, sin errores en ninguna celda.
- La extracción del RUT y de la cámara de comercio de dos terceros sintéticos coincidió con la verdad conocida en el NIT, el
  dígito de verificación y el número de representantes.
- La interfaz de Gradio abre en `127.0.0.1` (solo ese equipo) y no crea enlace público.
- Con Tesseract 5.5.3 (con español) y poppler 26.09.0 instalados, el cuaderno también corrió completo, sin errores, con dos RUT y
  dos cámaras sintéticos **escaneados** (sin texto, generados con `--degradar escaneo`). `entorno.json` registró ambas
  herramientas.

**Qué se vio con los escaneos sintéticos** (no es una medición de exactitud, solo lo que hay que esperar):

- El RUT escaneado se procesa con OCR (estado `OK_OCR`), pero con estos escaneos degradados el NIT leído no coincidió con la
  verdad conocida ni pasó la validación del dígito de verificación, y el prototipo lo advierte. Se leyeron pocos campos.
- La cámara de comercio escaneada queda en `PENDIENTE_OCR`: su lectura por OCR no está calibrada (limitación declarada en la
  ficha). Para esa demostración hay que usar un PDF con texto.
- En la sustentación, mostrar escaneos o fotografías en vivo es arriesgado. Con un PDF con texto, el resultado fue el esperado.

**No probado:**

- **La carga de archivos desde el navegador** dentro de la interfaz de Gradio: solo se verificó que abre.
- **La ventana para elegir archivos** de las celdas de carga (se probó con la lista de archivos por variable de entorno).

## 1. Preparar el entorno (una sola vez)

En PowerShell, en una carpeta de trabajo **fuera del repositorio y de cualquier carpeta sincronizada** (OneDrive, Drive):

```powershell
python -m venv entorno
```
```powershell
.\entorno\Scripts\Activate.ps1
```
```powershell
pip install -r C:\Users\pc\Documents\pipeline-idp-terceros\requirements.txt notebook
```

Siempre se abre Jupyter con el entorno activado. Las celdas `!pip install` del cuaderno instalan en el entorno que esté activo.

## 2. Instalar Tesseract y poppler (solo si habrá escaneos o fotografías)

| Programa | Qué es | De dónde |
|---|---|---|
| Tesseract | Lee el texto de una imagen (OCR) | Instalador de Windows de UB Mannheim: <https://github.com/UB-Mannheim/tesseract/wiki>. En el instalador, marcar **Spanish** en «Additional language data» |
| poppler | Convierte páginas de PDF en imagen | Versión para Windows: <https://github.com/oschwartz10612/poppler-windows/releases>. Descomprimir y agregar la carpeta `Library\bin` al `PATH` |

Agregar también la carpeta de Tesseract al `PATH` y abrir una terminal nueva. Comprobar:

```powershell
tesseract --list-langs
```
Debe incluir `spa`.
```powershell
pdftoppm -v
```
Debe mostrar la versión. El cuaderno registra ambas en `resultados/entorno.json`; si ahí aparecen vacías, el OCR no funcionará.

## 3. Ejecutar el cuaderno

1. Crear una carpeta de trabajo nueva y copiar allí solo `Pipeline_IDP_Terceros.ipynb`. Los archivos que se carguen y los que el
   cuaderno genere (repositorio documental, base del ERP simulado, resultados) quedan en esa carpeta.
2. Abrir Jupyter desde esa carpeta, con el entorno activado y el sustituto de Colab en el `PYTHONPATH`:
   ```powershell
   cd C:\ruta\a\la\carpeta-de-trabajo
   ```
   ```powershell
   $env:PYTHONPATH = "C:\Users\pc\Documents\pipeline-idp-terceros\scripts\ejecucion_local"
   ```
   ```powershell
   jupyter notebook
   ```
3. Abrir el cuaderno y elegir **Kernel → Restart Kernel and Run All Cells**. Al llegar a las dos celdas de carga se abre una
   ventana para elegir los PDF (primero los de RUT, después los de cámara de comercio). Si no hay documentos de ese tipo, cerrar la
   ventana sin elegir nada.
4. La última celda abre la interfaz de Gradio en `http://127.0.0.1:7860`. **No agregar `share=True`**: crea un enlace público.
5. Las celdas `!apt-get ...` fallan en Windows con un mensaje de que el comando no existe. No afecta: son solo para Colab.

Para una sesión en vivo conviene ejecutar todo **antes** de la sesión y dejar abierta la interfaz, para no esperar la instalación y
la carga del cuaderno delante del público.

## 4. Antes de la sesión

- [ ] Ejecutar el cuaderno completo una vez con documentos sintéticos (`python scripts/generar_documentos_sinteticos.py --semilla 7
      --cantidad 2 --salida sinteticos`).
- [ ] Si habrá escaneos: probar uno sintético con `--degradar escaneo` y confirmar que el OCR lee (paso 2).
- [ ] Anotar la etiqueta `evaluacion-congelada` y el commit: `git log -1`.
- [ ] Tener a mano los resultados ya guardados (`resultados/`) por si algo falla.
- [ ] Si la sesión es virtual: compartir pantalla muestra los valores a otro servicio. Pedir que los documentos del caso sean
      ficticios, o avisar a los asistentes.

## 5. Después de la sesión

- [ ] Cerrar la interfaz y Jupyter.
- [ ] Borrar la carpeta de trabajo completa: contiene los PDF cargados y la copia que guarda el repositorio documental del Módulo 6.
- [ ] Vaciar la papelera y revisar que los PDF no estén en Descargas ni en el correo.
- [ ] No guardar el cuaderno con las salidas.

## 6. Qué decir si algo falla

El código está congelado: no se cambia durante la sesión. Se anota el mensaje exacto, se explica que es una limitación declarada
(cada plantilla nueva de un banco o una cámara exige una regla) y que la corrección se haría en una versión posterior. Un fallo
reportado así es un resultado válido (`docs/protocolo-evaluacion.md`, sección 3).
