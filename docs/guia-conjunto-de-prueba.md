# Guía para evaluar la exactitud con el conjunto de prueba sin revelar ningún dato

> **Estado (30 de noviembre de 2026, R20): no se ejecuta.** La asesora decidió que no se hacen mediciones nuevas y que la tesis
> se sostiene con los datos ya recogidos y con la versión 1 del prototipo. La guía se conserva como registro del procedimiento
> previsto; su paso 1 se refiere a la versión 2, que no se evalúa.

Complementa `docs/protocolo-evaluacion.md` y `docs/manejo-de-documentos-autorizados.md`. La usa el autor, en su equipo. Toda la
cadena de comandos se ensayó con documentos sintéticos el 15 de noviembre de 2026.

**Principio.** La organización y la asesora no permiten revelar ni publicar información de empresas o personas. La evaluación no lo
necesita: corre entera en el equipo del autor y de ella solo salen cifras agregadas.

| | Qué es | Dónde queda |
|---|---|---|
| Nunca sale del equipo | Los documentos, la hoja con el valor correcto de cada campo, lo que extrae el prototipo, lo que digitan los gestores | Carpeta cifrada `../privado/`, fuera del repositorio y de OneDrive, Drive o similares |
| Va al repositorio y a la tesis | Precision, Recall, F1, CER y WER por campo y por tipo de documento; conteos; códigos de documento (D101); la constancia de que los consentimientos existen | `resultados/`, `docs/inventario.yaml`, el informe |
| Lo que recibe el asistente de programación | Códigos de documento y resultados agregados | Nunca un documento, la hoja de verificación ni un JSON de extracción |

El informe de la evaluación no imprime valores ni códigos de documento: de un error dice el tipo de documento, el campo y la clase
de error. Tampoco van a la tesis imágenes ni fragmentos de un documento real.

## 1. Elegir los documentos (antes de mirar qué extrae el prototipo)

- Documentos de participantes (personas naturales y jurídicas, incluido el autor) que firmaron el consentimiento informado;
  la organización participante no aporta documentos de sus proveedores.
- Solo documentos que **nunca** pasaron por el prototipo. Los que se usaron para escribir o corregir reglas son del conjunto de
  desarrollo.
- De cada tipo (RUT, certificado de cámara, certificación bancaria), personas naturales y jurídicas, y bancos y cámaras variados.
  El número mínimo de documentos para que el intervalo de la exactitud tenga una semiamplitud de 0,05 está en
  `resultados/tamano_conjunto_prueba.md` (`python scripts/evaluacion/tamano_conjunto_prueba.py`); si hay más documentos de los que se alcanza a etiquetar, se eligen **al
  azar con una semilla anotada**, no a ojo. Con los documentos de un tipo numerados de 1 a N, para elegir K:

  ```bash
  python -c "import random; print(sorted(random.Random(2026).sample(range(1, N + 1), K)))"
  ```

  (reemplazar `N` y `K` por los números; anotar la semilla y el resultado en el registro de custodia).
- Un documento vencido sirve: la vigencia se evalúa contra `fecha_referencia`, y el prototipo extrae los campos aunque lo rechace
  por vigencia.
- Solo PDF con texto (`formato: nativo`). Los PDF escaneados y las fotografías no entran: su lectura exige OCR, que se
  retiró del alcance del trabajo (borrador 56 de la tesis).

## 2. Guardar y nombrar

1. Copiar los elegidos a `../privado/originales/`, con el código como nombre: `D101.pdf`, `D102.pdf`… Nunca el NIT ni el nombre.
2. Comprobar la carpeta:

   ```bash
   python scripts/privacidad/revisar_carpeta_de_originales.py ../privado/originales
   ```

## 3. Registrar en el inventario (sin ningún dato real)

En `docs/inventario.yaml`, una entrada por documento. Las tres filas de ejemplo (D001 a D003) se borran.

```yaml
  - id: D101
    tipo: rut              # rut | cc | cb
    origen: real
    formato: nativo        # solo nativo (PDF con texto); los escaneados no entran al conjunto
    emisor: null           # banco o cámara de comercio; vacío para el RUT
    tipo_persona: juridica # natural | juridica
    vigencia_a_la_carga: vigente
    conjunto: reservado
    motivo_regla_nueva: no
    commit_regla: null
```

Conviene registrar también los documentos de desarrollo (`conjunto: desarrollo`), con su emisor: el informe usa esa lista para
decir si un error viene de una plantilla que el prototipo no conocía.

## 4. Preparar y transcribir la verdad de referencia

```bash
python scripts/evaluacion/preparar_verificacion.py ../privado/verificacion.xlsx --conjunto reservado --fecha-referencia AAAA-MM-DD
```

- En la hoja `Campos_verificados`, transcribir cada valor **leyéndolo del documento**, nunca de lo que extrae el prototipo, y
  poner `verificado`; si el documento no trae el campo, dejar el valor vacío y poner `ausente`.
- Reglas de escritura: las de la Tabla C1 de la tesis y las de `docs/protocolo-evaluacion.md` (la cámara emisora es la ciudad;
  el NIT de una persona natural es su cédula; las identificaciones, con los dígitos tal como aparecen).
- En `Personas_verificadas`, la identificación de todos los representantes y socios que trae cada documento.
- En `Responsabilidades_verificadas`, una fila por RUT: los códigos de la casilla 53 en una celda, separados por comas
  («05, 07, 14»), leídos del documento, y estado `verificado`; `ausente` si el RUT no trae la casilla. El orden no importa.
- La lista de campos quedó cerrada el 16 de noviembre de 2026 (Tablas 3 y C2 de la tesis): es la de `CAMPOS_CRITICOS` más las
  dos listas, y no cambia después de abrir el conjunto.
- Revisar la hoja:

  ```bash
  python scripts/evaluacion/validar_verificacion.py ../privado/verificacion.xlsx --inventario docs/inventario.yaml
  ```

- Si una segunda persona autorizada puede transcribir una muestra por su cuenta, se mide el acuerdo:

  ```bash
  python scripts/evaluacion/acuerdo_anotadores.py transcripciones ../privado/persona_a.xlsx ../privado/persona_b.xlsx
  ```

## 5. Lo que digitan los gestores (para comparar con el procesamiento manual)

Gestores de la organización digitan los documentos de los participantes en el equipo del autor, no en la plataforma: trabajan
sobre una copia del libro que solo trae la hoja `Digitacion_manual` (sin `Campos_verificados` ni las extracciones), de modo
que no ven la verdad de referencia ni lo que extrae el prototipo. En esa hoja va lo que digitaron: `doc_id`, `campo` y
`valor_digitado`, con los mismos nombres de campo de `Campos_verificados`; el autor la copia después al libro de verificación.
Ni la copia ni la hoja salen del equipo, y antes de digitar cada gestor firma el compromiso de confidencialidad (Apéndice Q de
la tesis).

## 6. Extraer y evaluar, en el equipo del autor (no en Colab)

Un solo comando hace todo, en orden, y se detiene en el primer paso que falle:

```bash
python scripts/evaluacion/evaluar_conjunto_de_prueba.py ../privado/verificacion.xlsx ../privado/originales ../privado/json --otros ../privado/otros
```

1. Confirma que el código es el de la etiqueta `evaluacion-congelada-v2` (la versión 1 más las correcciones C6 y T11).
2. Revisa la hoja de verificación contra el inventario.
3. Corre los extractores con Tesseract y poppler reales y deja un JSON por documento y `entorno.json` en `../privado/json`.
4. Escribe en `resultados/`: `oe4_extraccion.md` (Tablas G3 y G4, con el F1 global micro de los campos simples y, aparte,
   las listas de representantes y socios y de la casilla 53), `oe4_alertas.md` (G7), `oe4_clasificacion.md` (G2),
   `oe4_manual.md` (G5, con la prueba de McNemar, solo si la hoja `Digitacion_manual` tiene valores) e `inventario.md` (Tablas 4 y
   G1). Esos informes son lo único que se versiona y se comparte: ninguno trae valores ni códigos de documento.

`--otros` es una carpeta con algunos documentos que no son RUT, certificado de cámara ni certificación bancaria (por ejemplo, otros
certificados que llegan con los trámites), nombrados con un código (`X001.pdf`…). Sirven para medir si el prototipo distingue lo
que no es de ninguno de los tres tipos (Tabla G2). Se manejan igual que los demás documentos: no salen del equipo.

La clasificación se evalúa como una cascada de las validaciones de tipo de los extractores (RUT, luego cámara, luego
certificación), fijada el 16 de noviembre de 2026, antes de ver los documentos: el prototipo no tiene un clasificador aparte,
porque en la operación el tipo lo da la casilla en que se carga cada documento.
- **No se corrige nada después de ver el resultado.** Si el prototipo falla con un banco o una cámara que no conocía, el fallo se
  reporta. Si se descubre un error de transcripción, se corrige la etiqueta, se anota y se vuelve a correr la evaluación, sin tocar
  el código.

## 7. Entregar los resultados para la tesis (R-01)

**Estado.** El conjunto de prueba con documentos reales no se conformó: la exactitud de la tesis (borrador 84) se midió con el kit
de la medición de tiempos y con lo que los gestores guardaron en el ambiente de calidad (`docs/medicion-2026-11-16-exactitud.md`).
Esta guía y su paquete quedan para la validación posterior con documentos reales.

El paquete tiene tres partes, y todas quedan en el repositorio; nada sale de `../privado/`.

| Parte | Qué | Llena en la tesis |
|---|---|---|
| Informes del comando | `resultados/oe4_extraccion.md`, `oe4_clasificacion.md` y `.json`, `oe4_alertas.md` y `.json`, `oe4_manual.md` (si hubo digitación) e `inventario.md`; además, una copia de `../privado/json/entorno.json` como `resultados/entorno_conjunto_prueba.json` (solo trae versiones de programas) | Tablas G2, G3, G4, G5, G7, 4 y G1 |
| Inventario | `docs/inventario.yaml` con una entrada por documento del conjunto de prueba (sección 3), con `plantilla_en_kit` en cámaras y bancos y `participante` (P01, P02…) en todos; sin las filas de ejemplo | Tabla G1, filas de plantilla de la G4 y remuestreo por participante |
| Registro | `resultados/registro_conjunto_prueba.yaml`: commit y fecha de la corrida, participantes, fechas de recolección, transcripción, digitación y lo que no cubre el comando (G8, G9, G11 y la prueba en vivo), con el motivo de lo que no se hizo | Plan de recolección, registro previo frente a la corrida, Tabla N1 y G12, y las tablas que se declaran no medidas |

Antes del commit: `python scripts/privacidad/escanear_historial.py --arbol`. El commit lleva el formato `[R-01] Resultados del
conjunto de prueba`; a partir de él se arma el borrador siguiente y cada cifra se agrega a la auditoría.

## 8. Al terminar

- Correr `python scripts/privacidad/escanear_historial.py --arbol` antes de cada commit.
- Borrar los originales, la hoja de verificación y los JSON cuando la tesis esté sustentada, y dejar constancia de la fecha en el
  registro de custodia (Apéndice D de la tesis).
