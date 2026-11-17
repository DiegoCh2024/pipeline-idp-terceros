# CLAUDE.md — Pipeline IDP Terceros (proyecto de grado)

## Idioma y tono
- Responder, comentar código y documentar en español.
- No escribir en documentos del proyecto frases como "instrucción del usuario" o "confirmado con el usuario": redactar en
  voz del autor.

## Reglas inviolables
1. NUNCA leer, copiar, imprimir ni versionar documentos reales de proveedores. La carpeta `../privado/` y cualquier PDF
   fuera de `sinteticos*/` y de las carpetas temporales de las pruebas están fuera de alcance. Tampoco los reportes de
   la organización sin anonimizar.
2. NUNCA modificar una prueba existente para que pase. Si una prueba falla, corregir el código o explicar por qué la prueba
   está mal y esperar confirmación antes de tocarla.
3. Mientras exista la etiqueta git `evaluacion-congelada-v2`, no modificar nada en `src/` ni en el cuaderno. Solo se permite
   trabajar en `scripts/evaluacion/`, `docs/` y el informe. La etiqueta `evaluacion-congelada` marca la versión 1, con la que se
   midió el tiempo el 16 de noviembre de 2026; la v2 agrega C6 y T11 y es la que se evalúa con el conjunto de prueba.
4. No agregar funcionalidades nuevas. El alcance está congelado (ver `docs/plan-cierre-brechas.md`, «Alcance congelado»);
   solo correcciones de brechas identificadas con su código (C1..C5, M1..M7, T1..T10, D1..D7).
5. Toda cifra que aparezca en `docs/`, README o el informe debe salir de `docs/inventario.yaml` o de un archivo en
   `resultados/`. Nunca escribir un número de memoria.
6. Ninguna acción destructiva o hacia afuera sin que el autor la pida: reescribir el historial de git, `git push --force`,
   borrar archivos, publicar. Se prepara el procedimiento y lo ejecuta el autor.

## Flujo obligatorio por tarea
1. Leer la brecha en `docs/plan-cierre-brechas.md`.
2. Proponer un plan (modo plan) antes de editar.
3. Escribir primero la prueba que demuestra el defecto (debe fallar).
4. Corregir y correr: `python scripts/build_src_from_notebook.py && python -m pytest -q`.
5. Actualizar ficha, README y el cuaderno si el cambio los afecta.
6. Commit con el formato: `[T1] descripción corta`.

## Comandos
- Pruebas: `python -m pytest -q`
- Regenerar `src/`: `python scripts/build_src_from_notebook.py`
- Verificar consistencia documental: `python scripts/verificar_consistencia.py`
- Escáner de privacidad: `python scripts/privacidad/escanear_historial.py [--arbol]`
- Evaluación: `python scripts/evaluar_oe4.py evaluar ...`

## Arquitectura (resumen)
- El cuaderno `Pipeline_IDP_Terceros.ipynb` es la fuente de verdad (hasta que se resuelva T6); `src/idp_terceros/` se genera
  con `scripts/build_src_from_notebook.py` y no se edita a mano.
- Módulos: 1 portal, 2 extracción (rut, cámara de comercio, certificación bancaria), 3 cruce, 4 score y enrutamiento,
  5 ERP SQLite, 6 repositorio documental, 7 revisión manual, paquetes de salida.
- Umbrales y pesos viven en `config/parametros.yaml` (tras T9); hasta entonces, en las constantes del módulo 4.
- El cuaderno debe correr solo en Colab, sin el repositorio: lo que necesite de un archivo lleva una copia embebida.

## Trampas conocidas
- Al editar el cuaderno con scripts, conservar CRLF, `indent=1` y el `source` de un solo elemento de las celdas de código.
- Escribir los scripts de edición con la herramienta de archivos, no con heredocs de shell: los backslashes se desarman.
- `list(TRAMITES)[-1]` en las pruebas supone códigos de trámite únicos dentro de la sesión; `tests/conftest.py` usa una base
  del Módulo 5 por sesión por eso.
