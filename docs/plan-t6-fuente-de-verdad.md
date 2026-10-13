# T6. ¿El cuaderno o `src/` como fuente de verdad? Plan para decidir

**Estado:** propuesta. No se implementa hasta que el autor la apruebe. Después de crear la etiqueta `evaluacion-congelada` ya no se
puede hacer, porque tocaría todo lo que la etiqueta congela.

## Cómo está hoy

El cuaderno `Pipeline_IDP_Terceros.ipynb` es la fuente de verdad y `src/idp_terceros/` se genera con
`scripts/build_src_from_notebook.py`, que toma celdas por su posición y su marcador. Esa elección tiene una razón: el cuaderno
corre en Colab por personas sin perfil técnico, sin clonar el repositorio ni instalar nada.

Lo que cuesta:

- Cada celda insertada o movida desplaza los índices del script (ya pasó varias veces; hoy son 43 entradas de 12 módulos que se
  corrigieron a mano o con un script de una sola vez).
- Un nombre que una celda usa y otra define funciona en el cuaderno por el estado del kernel y falla en `src/`. Fue la causa de T5;
  `tests/test_importacion.py` lo detecta, pero solo para lo que esa prueba llama.
- Editar un archivo `.py` es más fácil de revisar (diff, pruebas, herramientas) que editar JSON.

## Opciones

### A. Dejarlo como está (recomendada antes de congelar)

El cuaderno sigue siendo la fuente. Riesgo bajo, trabajo cero, y las pruebas de importación (T5) cubren el defecto que más dolía.
Se anota en el informe como limitación: «el paquete importable se genera del cuaderno». Es la opción que cabe en el tiempo que queda
si el objetivo es medir, no refactorizar.

### B. Invertir la dependencia

`src/idp_terceros/` pasa a ser la fuente y el cuaderno solo la usa.

1. **Cambios.** Los módulos de `src/` se editan a mano y se borra `build_src_from_notebook.py`. El cuaderno queda con unas pocas
   celdas: instalar el paquete, importarlo, cargar archivos con `google.colab.files` y lanzar la interfaz.
2. **Cómo llega el paquete a Colab.** El repositorio es privado, así que `pip install git+https://...` pide un token y deja una
   credencial en el cuaderno. Alternativas sin credencial:
   - construir una rueda (`python -m build`) y subirla con `files.upload()` antes de `pip install`;
   - subir un `.zip` de `src/` y agregarlo a `sys.path`.
   Cualquiera de las dos agrega un paso manual al flujo de quien corre el cuaderno.
3. **Celdas afectadas.** Las 43 celdas de código que hoy definen los 12 módulos (`rut`, `camara_comercio`, `certificacion_bancaria`,
   `modulo1` y `modulo3` a `modulo7`, `paquetes`, `parametros`, `entorno`) se reemplazan por importaciones. Las celdas de explicación (Markdown)
   se conservan, pero dejan de estar al lado del código que describen, y eso cuesta legibilidad: el cuaderno hoy se lee como el
   informe técnico del prototipo.
4. **La tabla del ICA de Bogotá** ya vive en `src/idp_terceros/datos/`; la copia embebida en una celda deja de hacer falta si el
   paquete la incluye como dato.
5. **La interfaz Gradio** (`modulo1.py` trae las funciones de la interfaz) se queda tal cual; solo cambia dónde se define.
6. **Autonomía.** El requisito de que el cuaderno corra solo, sin el repositorio, se reemplaza por «corre con la rueda o el zip».
   `tests/test_cuaderno_autonomo.py` cambia de sentido.

### Riesgos de B

| Riesgo | Por qué importa | Cómo se mitiga |
|---|---|---|
| Romper el flujo de Colab justo antes de medir | La prueba con participantes y la evaluación corren en Colab | Probar el cuaderno nuevo de punta a punta con documentos sintéticos antes de tocar nada más |
| Perder la lectura narrada del cuaderno | La asesora y el jurado leen el cuaderno como evidencia | Mantener las celdas Markdown y mostrar el código clave con `inspect.getsource` |
| Una rueda desactualizada en Colab | Se evaluaría un código que no es el de la etiqueta | La primera celda imprime el hash del paquete y `entorno.json` lo registra |
| Tiempo | Es un cambio de varios días con riesgo de regresión | Hacerlo solo si sobra tiempo antes de crear la etiqueta |

## Recomendación

**A**, salvo que haya más de una semana libre antes de crear la etiqueta `evaluacion-congelada`. El defecto concreto (nombres que
solo existen en el kernel) ya tiene su prueba; la inversión mejora el mantenimiento a largo plazo, no el resultado de la evaluación.

## Para decidir

1. ¿Cuántos días quedan antes de congelar el código?
2. ¿Quién va a correr el cuaderno en Colab (persona sin perfil técnico) y tolera un paso más de carga?
3. ¿La asesora o el jurado esperan leer el cuaderno como documento?

Si la respuesta es B, el siguiente paso es un plan de implementación celda por celda, que se aprueba antes de empezar.
