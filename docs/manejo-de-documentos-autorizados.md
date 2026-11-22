# Manejo de los documentos donados por los participantes

Aplica a los documentos reales que los participantes **donan** con un consentimiento informado (Apéndice Q de la tesis) para los
conjuntos de prueba y de sustentación; la organización participante no aporta documentos de sus proveedores. El consentimiento
permite usarlos; no quita el deber de protegerlos: traen identificaciones, direcciones y números de cuenta (Ley 1581 de 2012:
finalidad, acceso y circulación restringida, seguridad y confidencialidad).

## Reglas

| Dónde | Qué puede estar | Qué no |
|---|---|---|
| El equipo del autor, en una carpeta cifrada y sin sincronización | Los originales | Una carpeta de OneDrive, Drive, Dropbox o similar; el repositorio |
| Colab, el repositorio, la tesis | Solo documentos **enmascarados** (con los identificadores sustituidos por valores sintéticos) y resultados agregados | Un original; un valor real; la tabla que relaciona un valor real con su sustituto |
| El ambiente de calidad de la empresa | Solo documentos sintéticos del kit, para medir tiempos. Los documentos donados no se cargan: los gestores los digitan en el equipo del autor (`docs/guia-conjunto-de-prueba.md`, sección 5) | Un documento donado, original o enmascarado; datos que persistan después de la prueba |
| El asistente de programación | Códigos de documento y resultados agregados | El contenido de un documento o de un archivo de verdad de referencia |

El ambiente de calidad tiene acceso restringido por perfil (solo administradores tienen acceso total) y se usa para pruebas de
desarrollo: es un lugar controlado, no un lugar sin riesgo. Antes de cargar algo, confirmar con quien lo administra si los datos
persisten en respaldos y quién puede verlos, y borrar lo cargado al terminar el ejercicio.

## Flujo

En este trabajo los documentos donados no se enmascaran ni se suben a Colab: la evaluación corre entera en el equipo del autor. Los
pasos 5, 6, 7 y 9 solo aplican si alguna vez hiciera falta usar uno de ellos fuera de ese equipo.

1. **Antes de empezar.** Leer cada autorización: fin, si cubre servicios en línea, si cubre publicar valores o solo resultados,
   conservación y revocación. Archivar las autorizaciones fuera del repositorio; en el informe se documenta que existen y cuántas son.
2. **Almacenar.** Crear una carpeta cifrada fuera del repositorio y de cualquier carpeta sincronizada; nombrar los archivos con su
   código (D001, P01), nunca con el NIT o el nombre. Comprobarlo:
   ```bash
   python scripts/privacidad/revisar_carpeta_de_originales.py D:/privado/originales
   ```
3. **Registrar** cada documento en `docs/inventario.yaml` con su código y su conjunto (desarrollo o reservado), sin ningún dato real.
4. **Preparar la verdad** (solo para el conjunto reservado; ver `docs/protocolo-evaluacion.md`):
   ```bash
   python scripts/evaluacion/preparar_verificacion.py ../privado/verificacion.xlsx --conjunto reservado --fecha-referencia AAAA-MM-DD
   ```
   Transcribir cada campo **del documento**, nunca de lo que extrae el prototipo, o marcarlo como ausente.
5. **Enmascarar.** La sustitución usa por defecto los extractores del prototipo para encontrar qué sustituir, y eso es pasar el
   documento por el prototipo. Para los documentos reservados hay dos caminos:
   - **Sin extractores** (recomendado): se sustituye solo lo que el autor escribe en la lista de valores.
     ```bash
     python scripts/sustituir_en_origen.py D101 original_rut.pdf original_cc.pdf --extra ../privado/valores.txt --sin-extractores --salida ../privado/enmascarados
     ```
   - **Con extractores**, pero solo después de crear la etiqueta `evaluacion-congelada` y sin corregir nunca el código por lo que se vea:
     una falla del extractor es un resultado, no un defecto por arreglar.
   Los escaneos y las fotografías no se enmascaran con esta herramienta (no tienen capa de texto): se enmascaran a mano.
6. **Verificar** que no quedó ningún valor real, con la lista de originales guardada fuera del repositorio:
   ```bash
   python scripts/verificar_anonimizacion.py --identificadores ../privado/originales.txt ../privado/enmascarados/
   ```
7. **Validar la verdad de referencia.** En un documento enmascarado, la verdad de un campo que identifica es el valor sintético que
   quedó en el documento, no el real. El validador lo comprueba contra la lista de originales y nunca imprime un valor:
   ```bash
   python scripts/evaluacion/validar_verificacion.py ../privado/verificacion.xlsx --inventario docs/inventario.yaml --originales ../privado/originales.txt
   ```
8. **Segunda persona.** Una segunda persona transcribe de forma independiente una muestra de los mismos documentos y se mide el
   acuerdo (criterio: kappa de 0,80 o más):
   ```bash
   python scripts/evaluacion/acuerdo_anotadores.py transcripciones persona_a.xlsx persona_b.xlsx
   ```
9. **Subir** a Colab solo la carpeta de enmascarados.
10. **Al terminar.** Borrar los originales, la lista de valores y la tabla de equivalencias, y dejar constancia de la fecha.

## Ejercicio en el ambiente de calidad

Sirve para medir el tiempo y los errores de la vía manual sobre documentos conocidos, sin divulgar nada:

1. Cargar en calidad solo documentos sintéticos del kit (`scripts/evaluacion/armar_kit_medicion.py`), que traen la verdad conocida.
2. Los gestores diligencian el formulario como lo hacen hoy; el autor cronometra (hoja `Tiempos`, vía manual, con el orden) y
   registra lo que cada gestor digitó (hoja `Digitacion_manual`), con códigos de documento y de sesión, nunca nombres.
3. El prototipo procesa los mismos documentos y el autor cronometra la vía asistida alternando cuál se hace primero.
4. Borrar lo cargado en calidad al terminar.

Límite que debe constar en el informe: con documentos sintéticos o enmascarados por los extractores, la exactitud del prototipo sale
optimista; el ejercicio compara el tiempo y los errores manuales frente a los asistidos, no estima la exactitud general.

## Si algo se expone

Si un original llega a un servicio en línea o a un lugar no previsto: dejarlo por escrito (qué, cuándo, dónde), borrarlo si es
posible, avisar a la asesora e informar al participante que lo donó.
