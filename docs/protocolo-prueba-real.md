# Protocolo de la prueba en vivo con documentos reales

Prueba que pidió la asesora: verificar el funcionamiento del prototipo con documentos reales, en una sesión en vivo con
cada participante, con consentimiento informado. Está descrita en el Apéndice N de la tesis. Este archivo es la lista de
verificación operativa.

## Decisiones que hay que tomar antes de la primera sesión

| Decisión | Opciones | Recomendación |
|---|---|---|
| Dónde se ejecuta | A. En el equipo del autor (Jupyter local). B. En Google Colab | **A cuando sea posible**: el documento no sale del equipo. En Colab la interfaz se publica en un enlace temporal (`gradio.live`) que no se puede desactivar, y los archivos pasan por servidores de Google. Si se usa B, el consentimiento debe decirlo (ya lo prevé la casilla correspondiente) |
| Tamaño de la muestra | Lo fija la asesora | Es una prueba de funcionamiento, no de potencia estadística. Conviene cubrir persona natural y persona jurídica, y, si se consigue, un RUT parcial. Con pocos participantes, reportar caso por caso |
| Personas jurídicas | Los documentos traen datos de representantes y socios, que son personas naturales que no firman | Quien firma declara contar con su autorización; si no, esas personas se enmascaran antes de la sesión (el formato de consentimiento lo recoge) |
| Texto del consentimiento | Plantilla en `docs/consentimiento-informado-prueba-real.docx` | **La asesora (y, si es posible, el área jurídica de la universidad) debe revisarlo.** Es una plantilla, no asesoría legal. Debe confirmarse si el procesamiento en servidores en el exterior exige una autorización específica |

## Antes de cada sesión

- [ ] Código congelado: anotar la etiqueta y el identificador de la versión del prototipo (`git log -1`).
- [ ] Consentimiento firmado y guardado **por separado** de los documentos, fuera del repositorio.
- [ ] Si es persona jurídica: constancia de las facultades de quien firma y decisión sobre representantes y socios.
- [ ] Documentos recibidos por un medio que el participante autorice; renombrarlos con el código del participante
      (`P01_RUT.pdf`, `P01_CAMARA.pdf`, `P01_BANCO.pdf`). **El nombre del archivo no debe llevar NIT ni nombre.**
- [ ] Entorno limpio: en Colab, *Desconectar y eliminar entorno* y abrir el cuaderno limpio (sin salidas); en local,
      carpeta de trabajo vacía.

## Durante la sesión (con el participante presente)

- [ ] Ejecutar el cuaderno celda por celda hacia abajo. No montar Drive. No compartir el enlace temporal de la interfaz.
- [ ] Mostrar en pantalla el valor extraído de **cada campo**; el participante dice si es correcto o lo corrige. Anotar
      en una hoja con el código del participante (no con su nombre): campo, valor extraído correcto o no.
- [ ] Anotar: estado de los dos paquetes, decisión de aprobación y su motivo, cualquier error del sistema (texto exacto
      del mensaje, sin datos reales) y la duración de la ejecución.
- [ ] Cuestionario de usabilidad (Apéndice B).

## Después de cada sesión

- [ ] Eliminar los PDF de todos los lugares donde estén (descargas, carpeta de trabajo, correo, papelera).
- [ ] En Colab: *Desconectar y eliminar entorno*. No guardar el cuaderno con las salidas.
- [ ] Borrar las salidas JSON que se hayan descargado. Si se conserva algo, revisarlo con
      `scripts/verificar_anonimizacion.py` (lista de valores originales fuera del repositorio, y borrarla al terminar).
- [ ] Para depurar un fallo con el documento real sin mostrar datos: `scripts/estructura_sin_datos.py`.
- [ ] Conservar solo: código del participante y cifras de la sesión.

## Qué reportar (Tabla G13 de la tesis)

Por participante (código): campos correctos frente a los comparados, estado de los paquetes, decisión de aprobación,
defectos hallados. Los defectos se documentan y se corrigen en una versión posterior; esa corrección **no** se evalúa con
los mismos participantes.

## Lo que ya se sabe que puede fallar con documentos reales

- La fecha de ingreso de un socio en la misma línea que su porcentaje (hoja 4 del RUT): la lectura actual del
  porcentaje se rompería. Está documentado en `docs/pruebas-con-documentos-sinteticos.md`.
- Diseños de certificación bancaria que no coincidan con las tres plantillas conocidas.
- Cualquier documento escaneado o en fotografía: el OCR no se ha probado con documentos reales en Colab.
