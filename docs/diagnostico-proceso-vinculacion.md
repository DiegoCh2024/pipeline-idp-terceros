# Diagnóstico del proceso actual de vinculación de proveedores nacionales

Oct 6, 2026 · @Diego · Versión 2 (incorpora la propuesta To-Be y el límite del proyecto acordado con la asesora)

## Propósito y alcance

Este documento establece la línea base (As-Is) del proceso manual de vinculación y actualización de proveedores nacionales, sobre la cual se medirá el impacto del pipeline del proyecto de grado, y define la propuesta (To-Be) y el límite exacto del proyecto. Es el insumo de referencia para la construcción del prototipo.

- **Objeto:** describir pasos, campos, roles, puntos de error y reprocesos del proceso actual, tal como opera hoy en la empresa de donde se tomó la muestra, y la forma en que el pipeline los transforma.

- **Cobertura:** proveedor nacional, persona natural y persona jurídica, en los dos canales de entrada (canal del proveedor y canal del gestor).

- **Fuente:** levantamiento directo del autor del proyecto, quien participa en el proceso. Está pendiente la validación del flujo por al menos un actor distinto (revisor u oficial de cumplimiento). Donde un dato no fue confirmado, se registra como pendiente en la última sección.

- **Límite del proyecto:** el pipeline inicia con la apertura del enlace y termina cuando el caso queda estructurado en los paquetes de salida, listos para la consulta en listas restrictivas y para la carga al ERP. La consulta en listas y la carga al ERP no se construyen ni se emulan; por indicación de la asesora, constituirían otro trabajo de grado (ver Propuesta To-Be).

- **Ventana de medición principal:** desde que se abre el enlace de vinculación hasta que el formulario se envía a revisión. Se complementa con indicadores fuera de esa ventana (revisión documental, contabilidad, calidad del insumo para cumplimiento), descritos en Diseño de la comparativa.

**Confidencialidad.** El proceso se observa en vivo con datos reales. Este documento y los reportes derivados registran solo nombres de campos, nunca valores reales de proveedores. Cualquier ejemplo usa datos ficticios (p. ej., NIT 900.000.000-1). Las cláusulas legales del formulario pueden citarse literalmente, porque son textos estándar sugeridos por los entes reguladores. La observación y el cronometraje requieren autorización escrita de la empresa, y las personas cronometradas deben estar informadas de la medición (pendiente).

## Actores y roles

Seis actores intervienen; el revisor es el punto central por donde pasan todas las devoluciones.

| **Actor**                | **Responsabilidad en el proceso actual**                                                                                                                                                         |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Gestor / analista        | Consulta previa manual en el ERP, genera la invitación, diligencia el formulario en el canal del gestor y hace la primera revisión documental. Puede ser la misma persona en los tres papeles. |
| Proveedor                | Diligencia el formulario y carga los documentos a través del enlace recibido por correo (canal del proveedor).                                                                                        |
| Revisor                  | Persona distinta al gestor. Verifica documentos (carga correcta, calidad del PDF, homogeneidad), pulsa la consulta en listas restrictivas y devuelve las correcciones a quien diligenció.        |
| Oficial de cumplimiento  | Atiende los casos con reporte en listas o que requieren debida diligencia intensificada; puede solicitar corrección.                                                                                         |
| Contabilidad e impuestos | Verifica la parametrización fiscal y da el aval en todos los casos; puede rechazar y devolver al revisor.                                                                                        |
| ERP                      | Recibe un XML generado al aprobar contabilidad y registra el proveedor automáticamente.                                                                                                          |

El control del revisor existe porque los gestores con frecuencia son contratados para un proyecto específico y no siempre siguen las indicaciones de carga. El cambio de rol de cada actor en la propuesta se describe en Propuesta To-Be.

## Vista general del proceso actual

El proceso tiene cinco etapas y dos canales de entrada que comparten el mismo formulario: el proveedor diligencia desde el enlace (canal del proveedor) o el gestor lo hace en su nombre (canal del gestor).

```mermaid
flowchart TD
  E1["1. Invitación y consulta ERP<br/>Gestor · fuera de la medición"] --> E2["2. Diligenciamiento y carga<br/>Proveedor o gestor · se mide"]
  E2 --> D1{"¿Documentos OK?<br/>Revisor verifica carga y calidad"}
  D1 -- no --> E2
  D1 -- sí --> E3["3. Consulta en listas<br/>Revisor la lanza · 1 a 10 min"]
  E3 --> D2{"¿Hay reporte?"}
  D2 -- sí --> OC["Oficial de cumplimiento<br/>Debida diligencia intensificada"]
  OC -- aprueba --> E4
  OC -- corrección vía revisor --> E2
  D2 -- no --> E4["4. Contabilidad e impuestos<br/>Aval fiscal"]
  E4 -- rechazo vía revisor --> E2
  E4 -- aval --> E5["5. Registro en el ERP<br/>XML automático"]
```

Proceso As-Is · 5 etapas, 2 decisiones, devoluciones

Las secciones siguientes siguen esta numeración: Etapa 1 (invitación), Etapa 2 (diligenciamiento y carga, con los formularios de persona natural y jurídica y el canal del gestor) y Etapas 3 a 5 (revisión, listas, contabilidad y ERP). La ventana de medición principal es la Etapa 2. Las devoluciones de revisión, cumplimiento o contabilidad regresan a quien diligenció y el caso recorre de nuevo la revisión y la consulta en listas.

## Etapa 1. Generación de la invitación

Esta etapa se mantiene igual en la propuesta y queda fuera de la ventana de medición y del alcance del proyecto.

- **Identificador del tercero.** Todo tercero, persona natural o jurídica, se registra con su Número de Identificación Tributaria (NIT) y dígito de verificación (DV). En persona natural, el NIT corresponde al número de cédula más el DV.

- **Consulta previa (manual).** El gestor consulta en el ERP si el proveedor existe y si está activo. El sistema no impide generar el trámite para un proveedor ya activo que no lo requiere; hacerlo es una omisión del gestor.

- **Selección inicial.** Tipo de vinculación: Proveedor. Siempre se selecciona "Creación".

- **NIT con dígito de verificación.** Se digita siempre con DV. El sistema lo contrasta contra el ERP (aprox. 1 s): si el proveedor ya existe, cambia automáticamente a "Actualización" y precarga los datos.

- **Datos base.** Se digitan en creación y se precargan en actualización (aprox. 1 s):

  - Tipo de persona (natural o jurídica)

  - Nombres y apellidos (natural) o razón social (jurídica)

  - Clasificación: solo Proveedor Nacional

  - Organización a la que pertenece

  - Grupo de cuentas

  - Selección del idioma

  - Valor estimado de contratación (rangos de SMMLV)

  - Fecha de actualización (automática)

- **Destino del formulario.** Al proveedor (uno o varios correos) o al gestor. Si es al gestor, se selecciona la causal del canal del gestor en una lista desplegable. En este segundo caso el sistema identifica al gestor por su usuario en el portal y le envía el correo automáticamente.

- **Guardar.** Se genera un consecutivo y el correo llega en 1 a 2 minutos. El enlace del correo es la única vía de acceso; el trámite no se puede buscar manualmente en la plataforma.

En actualización los campos precargados se pueden ajustar solo por cambios de forma, no de fondo. El formulario es el mismo para creación y actualización.

## Etapa 2. Formulario de persona natural

Al abrir el enlace se muestra el número de solicitud y los datos de la Etapa 1 bloqueados (NIT, tipo de persona, clasificación, nombres, apellidos, fecha de actualización). El resto se diligencia en este orden:

| **\#** | **Sección**                            | **Campos**                                                                                                                                                                                              | **Acción**            |
|--------|----------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------|
| 1      | Ubicación y contacto                   | Dirección, País, Ciudad, Región, Teléfono, Teléfono alternativo (opcional), Correo electrónico                                                                                                          | Digitar / seleccionar |
| 2      | Activos virtuales                      | ¿Realiza actividades con activos virtuales?                                                                                                                                                             | Sí / No               |
| 3      | PEP                                    | 5 preguntas: PEP actual; manejo de recursos públicos en los últimos 2 años; vínculo o parentesco con PEP; representante, directivo o accionista PEP de organización internacional; PEP en el extranjero | Sí / No               |
| 4      | Información financiera                 | Ingresos anuales, Egresos anuales, Otros ingresos anuales, Activos, Pasivos, Patrimonio                                                                                                                 | Digitar cifras        |
| 4      | Información financiera                 | Concepto de otros ingresos                                                                                                                                                                              | Texto libre           |
| 5      | Información tributaria                 | Código CIIU, Correo para factura electrónica                                                                                                                                                            | Digitar               |
| 5      | Información tributaria                 | Gran contribuyente, Autorretenedor de renta, Contribuyente de renta y complementarios, Responsable de IVA, Responsable de ICA, Obligado a factura electrónica, Agente retenedor de IVA, Régimen SIMPLE  | Sí / No               |
| 5      | Información tributaria                 | Código ICA, Tarifa ICA, Ciudad donde presenta ICA                                                                                                                                                       | Digitar               |
| 6      | Tipo de pago                           | Cuenta bancaria, o tarjeta débito / crédito / link de pago                                                                                                                                              | Seleccionar           |
| 6      | Datos bancarios (solo cuenta bancaria) | País del banco, Banco, Número de cuenta, Titular, Tipo de cuenta, Correo de notificación de pagos                                                                                                       | Digitar / seleccionar |
| 7      | Origen de fondos                       | Origen de los fondos, más literales LA/FT                                                                                                                                                               | Texto libre + Acepto  |
| 8      | Veracidad de la información            | Declaración de veracidad                                                                                                                                                                                | Acepto                |
| 9      | Datos personales (Ley 1581 de 2012)    | Autorización de tratamiento                                                                                                                                                                             | Acepto                |
| 10     | Documentos soporte                     | Cámara de Comercio (opcional), RUT (obligatorio), Certificación bancaria (obligatoria solo con cuenta bancaria)                                                                                         | Cargar PDF            |
| 11     | Envío                                  | Botón Grabar / Enviar                                                                                                                                                                                   | Clic                  |

La persona natural no tiene números de resolución tributaria ni la sección de políticas de ética LA/FT. Con pago por datáfono o tarjeta no se pide certificación bancaria porque no habrá transferencia. La autorización de tratamiento de datos (sección 9) se otorga después de que el titular ya diligenció la información; ver Puntos de dolor.

## Etapa 2. Formulario de persona jurídica

La persona jurídica comparte PEP, información financiera, tipo de pago, origen de fondos, veracidad y datos personales con la persona natural, y agrega cinco bloques repetitivos o normativos. Precargados: NIT con DV, razón social, tipo de persona, clasificación, fecha de actualización.

| **\#** | **Sección**                                 | **Campos**                                                                                                                                                                                                             | **Acción**                 |
|--------|---------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------|
| 1      | Ubicación y contacto                        | Dirección, País, Ciudad, Región, Tipo de sociedad (pública, privada, mixta…), Teléfono principal, Código postal, Celular, Correo, Correo alternativo, Página web                                                       | Digitar / seleccionar      |
| 2      | Criptoactivos                               | ¿Realiza actividades con criptoactivos virtuales?                                                                                                                                                                      | Sí / No                    |
| 3      | Representante legal principal               | Nombres, Apellidos, Tipo de documento, Número, Lugar de expedición                                                                                                                                                     | Digitar / seleccionar      |
| 4      | Representantes suplentes                    | ¿Tiene suplentes? Si sí, los 5 campos anteriores **por cada suplente**                                                                                                                                                 | Sí / No + ciclo repetitivo |
| 5      | Persona de contacto                         | Nombre, Apellidos, Teléfono de oficina, Celular, Correo corporativo, Cargo                                                                                                                                             | Digitar                    |
| 6      | Junta directiva                             | ¿Tiene junta? Si sí, Nombres, Apellidos, Tipo y número de documento **por cada miembro**                                                                                                                               | Sí / No + ciclo repetitivo |
| 7      | PEP                                         | Las mismas 5 preguntas de persona natural                                                                                                                                                                              | Sí / No                    |
| 8      | Información financiera                      | Igual a persona natural                                                                                                                                                                                                | Digitar                    |
| 9      | Información tributaria                      | Igual a persona natural, más Gran contribuyente de ICA y número de resolución (si es gran contribuyente o autorretenedor de renta)                                                                                     | Digitar / Sí / No          |
| 10     | Tipo de pago y datos bancarios              | Igual a persona natural                                                                                                                                                                                                | Seleccionar / digitar      |
| 11     | Socios, accionistas y beneficiarios finales | **Por cada uno** con participación ≥ 5 %: Tipo, Tipo de persona, Nombres y apellidos o Razón social, Tipo y número de identificación, Nacionalidad, % de participación, Sociedad controlante o de la que es accionista | Ciclo repetitivo           |
| 12     | Certificación accionaria                    | Documento de composición accionaria o beneficiario final                                                                                                                                                               | Cargar PDF (opcional)      |
| 13     | Origen de fondos                            | Igual a persona natural                                                                                                                                                                                                | Texto libre + Acepto       |
| 14     | Certificado de medidas LA/FT                | 4 preguntas: obligación o implementación voluntaria de un sistema LA/FT; políticas y manuales; debida diligencia; Oficial de Cumplimiento designado                                                                    | Sí / No                    |
| 15     | Políticas de ética y prevención LA/FT       | 5 literales: lectura del Código de Ética y del Manual LA/FT, compromiso de cumplimiento, medidas de prevención, ausencia de vínculos ilícitos, reporte de alertas                                                      | Acepto                     |
| 16     | Veracidad y datos personales                | Igual a persona natural                                                                                                                                                                                                | Acepto                     |
| 17     | Documentos soporte                          | Cámara de Comercio, RUT y Certificación bancaria, todos obligatorios (la bancaria solo con cuenta bancaria)                                                                                                            | Cargar PDF                 |
| 18     | Envío                                       | Botón Grabar / Enviar                                                                                                                                                                                                  | Clic                       |

**Tipos de socio:** Socio, Accionista, Fundador, Asociado, Aportante, Representante legal, Otro. El sistema exige al menos una persona natural como beneficiario final. El umbral de 5 % coincide con el criterio de beneficiario final del artículo 631-5 del Estatuto Tributario y la Resolución DIAN 000164 de 2021; si ninguna persona natural lo alcanza, se reporta como beneficiario final al representante legal o a quien ejerza la mayor autoridad de dirección.

Las secciones 4, 6 y 11 son ciclos: el tiempo crece con el número de personas registradas, y es donde se reporta la omisión de representantes y miembros de junta por volumen.

## Etapa 2. Canal del gestor

El gestor diligencia el mismo formulario en nombre del proveedor cuando este no puede autogestionarse o no se cuenta con toda la información. Es el flujo del canal del gestor del proyecto. Se maneja una estimación inicial de 14 a 16 minutos por formulario, que debe verificarse con la medición y cuya fuente debe precisarse.

**Diferencias frente al canal del proveedor:**

- La causal del canal del gestor se selecciona en la invitación (Etapa 1) desde una lista desplegable.

- Es el único canal que acepta un RUT incompleto; por eso existe como flujo aparte.

- Es el único canal habilitado para marcar campos como "S/I" (sin información). Por ejemplo, en una plataforma de comercio electrónico no hay estados financieros, representantes ni socios.

- Las etiquetas de carga son las mismas (Cámara de Comercio y RUT).

- La Cámara de Comercio vigente se descarga mediante una licencia de la empresa, por ser un documento autorizado; llega vigente y en formato estándar.

- Del RUT a menudo solo se tiene una foto de la página 1, porque muchos comercios solo están obligados a esa hoja.

**Causales del canal del gestor:**

- Arriendo de oficinas

- Entes gubernamentales

- Notarías

- Aerolíneas

- Plataformas e-commerce

- Proveedores del exterior (fuera del alcance del proyecto)

- Licencias / derechos

- Proveedores creados por legalizaciones de producción

## Etapas 3 a 5. Revisión, listas restrictivas, cumplimiento y ERP

Después del envío, el caso pasa por dos controles documentales manuales y una consulta lanzada por el revisor antes de llegar a cumplimiento o contabilidad.

- **Primera revisión documental.** La puede hacer el mismo gestor que creó la invitación.

- **Verificación del revisor.** Revisa que no se haya cargado documentación equivocada, la calidad del PDF y la homogeneidad exigida. Hoy el sistema no valida vigencias ni fechas de expedición, por lo que el revisor debe abrir o descargar los documentos en todos los casos.

- **Consulta en listas restrictivas (Etapa 3).** El revisor pulsa el botón de búsqueda. La respuesta tarda de 1 a 10 minutos, según el número de personas consultadas (representantes, suplentes, junta, socios).

- **Ruta según el resultado:**

  - Con reporte o necesidad de debida diligencia intensificada → oficial de cumplimiento, que aprueba (pasa a contabilidad) o solicita corrección.

  - Sin reporte → contabilidad e impuestos.

- **Aval fiscal (Etapa 4).** Contabilidad verifica la parametrización tributaria en todos los casos; aprueba o rechaza y devuelve al revisor.

- **Registro en el ERP (Etapa 5).** Al aprobar contabilidad se genera un XML que registra el proveedor automáticamente, sin digitación.

## Devoluciones y reproceso

Toda corrección vuelve al revisor, que la devuelve a quien diligenció (proveedor o gestor). Después de corregir se repite el proceso completo: revisión documental, verificación, nueva consulta en listas y ruta siguiente.

| **Punto de detección** | **Quién detecta**        | **Ejemplo de causa**                                          | **Ruta de devolución**                      |
|------------------------|--------------------------|---------------------------------------------------------------|---------------------------------------------|
| Revisión documental    | Revisor                  | Documento equivocado, PDF de mala calidad, fuera del estándar | Revisor → proveedor o gestor                |
| Debida diligencia intensificada | Oficial de cumplimiento | Cédula mal digitada que genera una coincidencia               | Oficial → revisor → proveedor o gestor      |
| Aval fiscal            | Contabilidad e impuestos | Parametrización tributaria incorrecta                         | Contabilidad → revisor → proveedor o gestor |

Un error de digitación detectado en contabilidad implica que el caso ya pasó la revisión y la consulta en listas, y que ambas se repetirán después de la corrección.

## Tiempos registrados

Hasta ahora solo hay tiempos de sistema; el tiempo de diligenciamiento se cronometrará al terminar el mapeo del proceso.

| **Evento**                                      | **Tiempo**                                          | **Estado**                                          |
|-------------------------------------------------|-----------------------------------------------------|-----------------------------------------------------|
| Consulta del NIT contra el ERP y precarga       | aprox. 1 s                                          | Reportado                                           |
| Envío del correo con el enlace                  | 1 a 2 min                                           | Reportado                                           |
| Diligenciamiento del formulario (canal del gestor) | 14 a 16 min                                         | Estimación inicial; por verificar y precisar fuente |
| Consulta en listas restrictivas                 | 1 a 10 min, según el número de personas consultadas | Reportado                                           |

## Puntos de dolor identificados

Se listan los problemas descritos en el levantamiento; su magnitud se cuantificará con la medición.

| **Punto de dolor**                                                        | **Dónde ocurre**                          | **Consecuencia**                                                                            |
|---------------------------------------------------------------------------|-------------------------------------------|---------------------------------------------------------------------------------------------|
| Transcripción manual de datos que ya están en los documentos              | Formulario, ambos canales                 | Tiempo de diligenciamiento y errores de digitación                                          |
| Omisión de representantes, suplentes o miembros de junta por volumen      | Secciones repetitivas de persona jurídica | Información incompleta para la consulta en listas                                           |
| Sin validación automática de vigencia de documentos                       | Carga de documentos                       | Errores por fechas de expedición                                                            |
| El revisor abre o descarga cada documento para verificar fechas y calidad | Revisión documental                       | Tiempo del revisor en todos los casos, incluidos los limpios                                |
| Gestores que no siguen el estándar de carga                               | Canal gestor                              | Documentos equivocados o heterogéneos                                                       |
| Falta de estandarización de los datos ingresados                          | Formulario                                | Datos inconsistentes entre trámites                                                         |
| Errores detectados tarde (cumplimiento o contabilidad)                    | Etapas 3 a 5                              | Repetición del proceso completo, incluida la consulta en listas                             |
| Consulta en listas lanzada manualmente                                    | Revisión                                  | Espera hasta que el revisor pulsa el botón                                                  |
| Contabilidad revisa la parametrización de todos los casos                 | Aval fiscal                               | Tiempo contable en casos que no presentan novedad                                           |
| La autorización de tratamiento de datos se otorga al final del formulario | Formulario, ambos canales                 | La Ley 1581 de 2012 exige autorización previa; hoy los datos se capturan antes de obtenerla |
| Envío a un proveedor ya activo                                            | Etapa 1                                   | Trámite innecesario por omisión del gestor (fuera del alcance)                              |

## Propuesta To-Be y límite del proyecto

### Límite del proyecto

La automatización actúa desde la apertura del enlace hasta la generación de los paquetes de salida. Por indicación de la asesora, la consulta en listas restrictivas y la carga al ERP no se construyen ni se emulan: el proyecto entrega la información estructurada y lista para ambos destinos, y su uso posterior se documenta como contexto. La Etapa 1 (invitación) se mantiene sin cambios.

| **Dentro del alcance**                                                          | **Fuera del alcance (se documenta como uso previsto)**           |
|---------------------------------------------------------------------------------|------------------------------------------------------------------|
| Autorización de tratamiento de datos al inicio, con registro de marca de tiempo | Etapa 1: consulta previa en el ERP y generación de la invitación |
| Validaciones de carga (formato, contraseña, vigencia, NIT, calidad)             | Ejecución de la consulta en listas restrictivas y su resultado   |
| Extracción OCR/NLP y precarga del formulario                                    | Debida diligencia intensificada del oficial de cumplimiento           |
| Cruce entre documentos y consolidación de personas relacionadas                 | Generación y carga del XML al ERP                                |
| Score de calidad documental y compuertas de la ruta automática                  | Proveedores del exterior                                         |
| Validación tributaria contra el catálogo de la casilla 53                       | Conexión en vivo a portales DIAN o Cámara de Comercio            |
| Generación de los paquetes de salida y del estado del caso                      |                                                                  |

### Objetivos frente a puntos de dolor

| **Objetivo**                                                                                         | **Punto de dolor que atiende**                       |
|------------------------------------------------------------------------------------------------------|------------------------------------------------------|
| Extraer de los documentos la mayor cantidad de información confiable y precargarla en el formulario  | Transcripción manual                                 |
| Capturar todos los representantes, suplentes, miembros de junta y socios presentes en los documentos | Omisión por volumen                                  |
| Estandarizar los datos ingresados                                                                    | Datos inconsistentes                                 |
| Validar automáticamente fechas de expedición y vigencia                                              | Errores por fechas; revisión documento por documento |
| Reducir al mínimo los campos que quedan manuales (algunos seguirán siéndolo)                         | Tiempo de diligenciamiento                           |
| Limitar la revisión documental a los casos que no superan las compuertas de calidad                  | Revisor abre todos los documentos                    |
| Dejar el paquete para listas listo sin esperar al revisor cuando el caso supera las compuertas       | Espera por lanzamiento manual                        |
| Limitar la intervención de contabilidad a los casos con códigos no parametrizados o en conflicto     | Contabilidad revisa todos los casos                  |
| Obtener la autorización de tratamiento antes de cargar documentos                                    | Autorización al final del formulario                 |

### Flujo propuesto

1.  **Autorización.** Al abrir el enlace, lo primero es la autorización de tratamiento de datos (Ley 1581 de 2012). Sin aceptación no se cargan documentos. Se registra con marca de tiempo, porque el responsable debe conservar prueba de la autorización.

2.  **Carga y validaciones bloqueantes.** Cada documento pasa por la tabla de calidad de carga. Si no cumple, no se autollena y se pide reemplazo (salvo en el canal del gestor, como indica la tabla).

3.  **Extracción y precarga.** El sistema determina el tipo de persona y aplica la plantilla de extracción correspondiente; precarga los campos soportados en documentos.

4.  **Cruce y consolidación.** Se cruzan NIT, razón social y personas entre RUT y Cámara de Comercio, y entre el titular de la cuenta y el tercero. Se consolida una lista única de personas relacionadas, con su documento fuente.

5.  **Compuertas de la ruta automática.** El caso entra a la ruta automática solo si cumple las tres compuertas descritas abajo. Si no, pasa a revisión documental focalizada: el revisor verifica únicamente los campos o documentos señalados.

6.  **Campos manuales y envío.** Quien diligencia completa los campos que no tienen soporte documental y envía.

7.  **Validación tributaria.** Los códigos de la casilla 53 del RUT se contrastan contra el catálogo de escenarios tributarios parametrizados.

8.  **Paquetes de salida y estado.** Se generan el paquete para listas, el paquete para ERP y el registro de trazabilidad, con el estado del caso.

**Compuertas de la ruta automática** (funcionan como condiciones, no como pesos del score; un buen promedio general no compensa una compuerta no cumplida):

- **Calidad documental:** extracción correcta y completa (PDF estructurado o lectura OCR de alta calidad).

- **NIT del tercero:** el DV calculado con el algoritmo de la DIAN a partir del número extraído coincide con el DV extraído, y el NIT coincide con el del formulario y entre documentos.

- **Identificación de personas relacionadas:** cada número de identificación de representantes, suplentes, miembros de junta y socios tiene confianza alta individual y, cuando aparece en ambos documentos, coincide entre el RUT y la Cámara de Comercio. Las cédulas no tienen DV, por lo que el cruce entre fuentes es la principal validación disponible; un error aquí puede producir un falso negativo en la consulta en listas.

**Estados del caso** (pueden combinarse):

| **Estado**                   | **Condición**                                                                               | **Destino previsto (fuera de alcance)**                          |
|------------------------------|---------------------------------------------------------------------------------------------|------------------------------------------------------------------|
| Listo sin revisión           | Cumple las tres compuertas y la validación tributaria                                       | Consulta en listas inmediata; sin reporte, carga al ERP          |
| Requiere revisión documental | No cumple alguna compuerta                                                                  | Revisor confirma los campos señalados; luego, consulta en listas |
| Requiere contabilidad        | Algún código de la casilla 53 no está parametrizado, o la combinación presenta un conflicto | Contabilidad resuelve; el escenario se incorpora al catálogo     |

**Uso previsto de los paquetes (documentado, no construido).** La consulta en listas aplica a todos los casos; el estado solo determina si se hace de inmediato o después de la revisión. El resultado de listas define la ruta de forma independiente a la calidad documental: con reporte, el caso pasa obligatoriamente al oficial de cumplimiento para debida diligencia intensificada; sin reporte, el paquete para ERP se convierte en el XML de carga. La calidad documental y el riesgo de cumplimiento son dimensiones separadas y nunca se combinan en un solo indicador.

### Fuentes de extracción por documento

| **Documento**          | **Qué se verifica**                                                              | **Qué se extrae**                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
|------------------------|----------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| RUT                    | NIT y DV (cálculo de DV), coincidencia con el formulario, fecha de generación    | La mayor parte de la información, según las casillas definidas. La estructura es similar para ambos tipos de persona, con casillas que se habilitan o deshabilitan según sea natural o jurídica; la lista exacta por tipo está por definir. Las responsabilidades tributarias se extraen de la casilla 53 (Responsabilidades, Calidades y Atributos), conservando su codificación. Persona jurídica: representantes (hoja 3) y socios o miembros de junta (hoja 4). En el canal del gestor, a menudo solo la página 1 en foto. |
| Cámara de Comercio     | Que corresponda al NIT del formulario, fecha de expedición y último año renovado | NIT, fecha del documento, último año renovado, representante legal principal y suplentes, miembros de junta directiva, y socios cuando el certificado los incluya. En sociedades por acciones simplificadas (SAS) el certificado normalmente no lista accionistas; en ese caso los socios provienen de la hoja 4 del RUT o de la certificación accionaria. Tamaño empresarial (Ley 2024 de 2020): por decidir si se extrae.                                                                                        |
| Certificación bancaria | NIT del titular y fecha de expedición                                            | Datos bancarios (canal del proveedor con pago por cuenta bancaria). El titular se cruza contra el nombre o razón social del tercero.                                                                                                                                                                                                                                                                                                                                                                                    |

**Socios y beneficiarios finales.** Se extraen todos los socios presentes en los documentos; el filtro de participación ≥ 5 % y la regla de respaldo del representante legal se aplican en la consolidación, no en la extracción.

### Tabla de calidad para la carga

| **Criterio**              | **Cómo se mide**                                | **Umbral de aceptación**                                                                                                                                                     | **Acción si no cumple**                                                                                            |
|---------------------------|-------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------|
| Formato                   | Tipo de archivo                                 | PDF                                                                                                                                                                          | Bloquear y pedir PDF. Pendiente: tratamiento de la foto del RUT en el canal del gestor                                         |
| Protección con contraseña | Apertura del archivo                            | Sin contraseña                                                                                                                                                               | Bloquear y pedir reemplazo                                                                                         |
| Correspondencia de NIT    | NIT extraído frente al NIT del formulario       | Coincidencia exacta                                                                                                                                                          | Bloquear y pedir reemplazo                                                                                         |
| Dígito de verificación    | DV calculado frente a DV extraído               | Coincidencia exacta                                                                                                                                                          | Revisión documental del campo                                                                                      |
| Vigencia del documento    | Fecha extraída frente a la política de vigencia | Propuesta (política de la organización, no norma): RUT ≤ 90 días; Cámara de Comercio y certificación bancaria ≤ 30 días; Cámara de Comercio renovada en el año en curso. Por confirmar con la política de la empresa | Bloquear y pedir reemplazo                                                                                         |
| Tipo de lectura           | PDF estructurado u OCR                          | PDF estructurado acepta directo                                                                                                                                              | OCR: aplicar criterio siguiente                                                                                    |
| Calidad del OCR           | Confianza de lectura del OCR                    | Por definir                                                                                                                                                                  | Canal del proveedor: bloquear y pedir reemplazo. Canal del gestor: revisión documental (no hay mejor documento disponible) |

### Validación tributaria: catálogo de la casilla 53

Contabilidad e impuestos interviene solo por excepción. El catálogo de escenarios tributarios vive como configuración, fuera del código, y tiene dos niveles. Los escenarios se recrearán con contabilidad.

- **Mapeo de códigos a campos del formulario:** cada respuesta Sí/No de la sección tributaria se deriva de la presencia de ciertos códigos.

- **Reglas de conflicto:** combinaciones de códigos que no deberían coexistir (por ejemplo, responsable de IVA y no responsable de IVA). Un caso con todos los códigos conocidos pero en conflicto también va a contabilidad.

Borrador del mapeo. **Debe validarse contra la lista oficial vigente de la DIAN y con contabilidad antes de implementarlo:**

| **Campo del formulario**                                              | **Código(s) de la casilla 53 (borrador)**             |
|-----------------------------------------------------------------------|-------------------------------------------------------|
| Contribuyente de renta y complementarios                              | 05                                                    |
| Gran contribuyente                                                    | 13                                                    |
| Autorretenedor de renta                                               | 15                                                    |
| Agente retenedor de IVA                                               | 09                                                    |
| Responsable de IVA                                                    | 48 (49 = no responsable)                              |
| Obligado a factura electrónica                                        | 52                                                    |
| Régimen SIMPLE                                                        | 47                                                    |
| Responsable de ICA, código, tarifa, ciudad, gran contribuyente de ICA | No están en el RUT (impuesto municipal); son manuales |

Cada escenario que contabilidad resuelva se incorpora al catálogo, de modo que la proporción de casos automáticos crece con el uso. Pendiente: definir si los campos manuales de ICA requieren alguna regla de validación antes de incluirse en el paquete para ERP.

### Estructura de los paquetes de salida

| **Paquete**                      | **Contenido mínimo**                                                                                                                                                                                                                                                                                                                            |
|----------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Paquete para listas restrictivas | NIT y DV del tercero; razón social o nombre; lista consolidada de personas relacionadas con tipo de relación (representante principal, suplente, miembro de junta, socio, beneficiario final), tipo y número de documento, nombre completo, nacionalidad (si aplica), % de participación (si aplica), documento(s) fuente y nivel de confianza. |
| Paquete para ERP                 | Datos del tercero extraídos y manuales, códigos de la casilla 53 con su mapeo a los campos del formulario, datos bancarios, y marca de origen de cada campo (extraído automáticamente, ajustado manualmente o manual por diseño).                                                                                                               |
| Registro de trazabilidad         | Consecutivo del trámite, versión, canal y causal del canal del gestor, autorización de tratamiento con marca de tiempo, declaración de veracidad, quién diligenció, resultado de cada validación y compuerta, estado del caso y motivo, y referencia a los documentos fuente.                                                                           |

El campo de resultado de la consulta en listas queda previsto en la estructura, para que lo diligencie el sistema receptor; el proyecto no lo produce.

### Campos que permanecen manuales

Regla general: todo dato que no esté soportado en el RUT, la Cámara de Comercio o la certificación bancaria se diligencia a mano.

| **Tipo de campo**             | **Campos**                                                                                                                                                                                                 | **Aplica a**                                                 |
|-------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------|
| Marcación Sí / No             | Activos o criptoactivos virtuales, preguntas PEP, ¿tiene suplentes?, ¿tiene junta directiva?, certificado de medidas LA/FT. No incluye las responsabilidades tributarias, que se derivan de la casilla 53. | Natural y jurídica (suplentes, junta y LA/FT solo jurídica)  |
| Persona de contacto           | Nombre, apellidos, teléfonos, celular, correo corporativo, cargo                                                                                                                                           | Jurídica                                                     |
| Información financiera        | Ingresos, egresos, otros ingresos y su concepto, activos, pasivos, patrimonio                                                                                                                              | Natural y jurídica                                           |
| ICA                           | Responsable de ICA, código ICA, tarifa ICA, ciudad donde declara, gran contribuyente de ICA                                                                                                                | Natural y jurídica (gran contribuyente de ICA solo jurídica) |
| Resoluciones tributarias      | Número de resolución de gran contribuyente o autorretenedor                                                                                                                                                | Jurídica                                                     |
| Identificación complementaria | Lugar de expedición del documento del representante legal y suplentes                                                                                                                                      | Jurídica                                                     |
| Contacto tributario           | Correo para factura electrónica, si difiere del correo del RUT                                                                                                                                             | Natural y jurídica                                           |
| Declaraciones                 | Origen de fondos, veracidad, políticas LA/FT, autorización de datos                                                                                                                                        | Natural y jurídica (políticas LA/FT solo jurídica)           |
| Otros                         | Cualquier dato no soportado en los documentos                                                                                                                                                              | Natural y jurídica                                           |

### Cambio de rol por actor

| **Actor**                | **Hoy**                                                                     | **Con la propuesta**                                                                      |
|--------------------------|-----------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| Gestor / proveedor       | Transcribe toda la información y carga documentos                           | Carga documentos, confirma lo precargado y diligencia solo los campos manuales            |
| Revisor                  | Abre y verifica todos los documentos                                        | Revisa solo los casos y campos que no superan las compuertas                              |
| Oficial de cumplimiento  | Recibe datos digitados, con riesgo de omisiones y errores de identificación | Recibe (fuera de alcance) una lista de personas completa y trazable a su documento fuente |
| Contabilidad e impuestos | Da el aval en todos los casos                                               | Interviene solo en códigos no parametrizados o en conflicto                               |

## Diseño de la comparativa As-Is frente a To-Be

La comparación no mide la integración con listas o ERP, sino la calidad y el esfuerzo de lo que llega a cada actor. Se usan los mismos casos en ambos escenarios (diseño pareado), con sus documentos anonimizados y un valor real conocido (ground truth) por campo.

| **Indicador**                          | **Medida As-Is**                                                                                                       | **Medida To-Be**                                                                              |
|----------------------------------------|------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| Tiempo del gestor o proveedor          | Cronometraje del diligenciamiento completo, por sección                                                                | Cronometraje de confirmar lo precargado más diligenciar lo manual, por sección (mismos casos) |
| Reenfoque del revisor                  | 100 % de casos con revisión documental                                                                                 | % de casos en estado "Requiere revisión documental"                                           |
| Precisión del insumo para cumplimiento | Tasa de omisión de personas: personas en la Cámara de Comercio frente a personas registradas en formularios históricos | Completitud de personas extraídas y exactitud de sus números de identificación (F1 / CER)     |
| Menor incidencia de digitación         | Campos digitados por tipo de persona                                                                                   | Campos que siguen siendo manuales y exactitud de los extraídos                                |
| Optimización para contabilidad         | 100 % de casos con aval fiscal                                                                                         | % de casos en estado "Requiere contabilidad" y exactitud de la extracción de la casilla 53    |

**Variables a registrar en cada medición:**

- Canal (proveedor o gestor) y causal del canal del gestor, si aplica.

- Tipo de persona y creación o actualización.

- Número de representantes suplentes, miembros de junta y socios registrados.

- Campos marcados como S/I.

- Tiempo total y tiempo por sección.

- Errores detectados después (en revisión, cumplimiento o contabilidad) y número de devoluciones, si el historial lo permite.

Con una muestra de 10 a 15 trámites se reportan mediana y rango por estrato (canal y tipo de persona), no solo el promedio. El conteo de campos digitados se puede calcular desde las tablas de este documento sin cronometrar.

## Referentes normativos del diagnóstico

- **Ley 1581 de 2012:** la autorización del titular debe ser previa, expresa e informada, y el responsable debe conservar prueba de ella. Sustenta mover la autorización al inicio y registrarla en la trazabilidad. Los datos de representantes, junta y socios son de terceros; está pendiente verificar si el formulario contempla que el declarante manifieste contar con su autorización.

- **Beneficiario final:** artículo 631-5 del Estatuto Tributario y Resolución DIAN 000164 de 2021 (umbral de 5 % y regla de respaldo del representante legal).

- **Régimen LA/FT aplicable:** la empresa del estudio está sujeta a la Superintendencia de Sociedades, de modo que el régimen es el SAGRILAFT (Capítulo X de la Circular Básica Jurídica, con las modificaciones posteriores a la Circular Externa 100-000016 de 2020). El SARLAFT corresponde a las entidades vigiladas por la Superintendencia Financiera y no aplica aquí. [VERIFICAR: el texto vigente del Capítulo X en la Circular Externa 100-000020 de 2026, y que la empresa cumpla las condiciones de aplicación que fija el capítulo.]

- **Ley 2024 de 2020 (pagos en plazos justos):** el artículo 3 fija un plazo máximo general de pago (60 días el primer año y 45 desde el segundo); el parágrafo 1 excluye las operaciones entre grandes empresas, y por eso el tamaño empresarial importa. El cálculo del plazo de pago queda fuera del alcance del prototipo; el tamaño se extrae y se entrega en los paquetes de salida. [VERIFICAR contra el texto oficial y la Sentencia C-258 de 2023.]

## Limitaciones y exclusiones

- **Solo proveedor nacional.** Los proveedores del exterior existen como causal del canal del gestor en el proceso real, pero se excluyen porque sus documentos no están estandarizados a nivel mundial.

- **Etapa 1 sin cambios.** La consulta previa en el ERP y la generación de la invitación no se automatizan; el envío a un proveedor ya activo sigue dependiendo del gestor.

- **Listas restrictivas y ERP fuera del alcance.** No se construyen ni se emulan; el proyecto entrega los paquetes estructurados para ambos destinos.

- **RUT parcial en el canal del gestor.** Con solo la página 1 no se extraen representantes ni socios (hojas 3 y 4); esos campos quedan como S/I o se toman de la Cámara de Comercio cuando exista.

- **OCR sobre fotos.** La extracción del RUT en foto depende de la calidad de la imagen y debe validarse con OCR real (prueba pendiente en Colab).

- **Campos que siguen siendo manuales.** Ver la tabla correspondiente en Propuesta To-Be.

## Reglas para la implementación

- Los puntos pendientes no se resuelven con supuestos dentro del código: umbrales, vigencias, catálogo tributario y listas de casillas se implementan como parámetros de configuración.

- El borrador del mapeo de la casilla 53 no se usa como definitivo hasta su validación con la DIAN y contabilidad.

- Ningún dato real de proveedores se guarda en el repositorio de código ni en los reportes; los ejemplos usan datos ficticios y los resultados se muestran con enmascaramiento parcial.

- No se construyen conectores a listas restrictivas ni al ERP; el resultado de listas es un campo previsto en el paquete, no una salida del pipeline.

## Puntos pendientes de validación

☒ Campo de causal del gestor: lista desplegable de causales en la invitación (Etapa 1).

☒ Particularidad documental del canal del gestor: acepta RUT incompleto y la marca S/I.

☒ Definición de confiabilidad alta: PDF estructurado u OCR de alta calidad; lo deficiente va a revisión humana.

☒ Campos manuales: ver tabla actualizada en Propuesta To-Be.

☒ Responsabilidades tributarias: se extraen de la casilla 53 del RUT con su codificación; contabilidad interviene solo por excepción.

☒ Cláusulas legales: pueden citarse literalmente por ser textos estándar sugeridos por los entes reguladores.

☒ Identificador del tercero: NIT con DV para persona natural y jurídica.

☒ Límite del proyecto: termina en los paquetes de salida; listas y ERP fuera del alcance (indicación de la asesora).

☒ Compuertas de la ruta automática: calidad documental, DV del NIT e identificación de personas relacionadas.

☐ Definir las casillas del RUT que se extraen por tipo de persona.

☐ Definir los umbrales de la tabla de calidad, en especial la confianza mínima de OCR, y confirmar las vigencias con la política de la empresa.

☐ Recrear con contabilidad los escenarios tributarios: mapeo de códigos de la casilla 53 y reglas de conflicto; validar el borrador contra la lista oficial de la DIAN.

☐ Definir si los campos manuales de ICA requieren regla de validación.

☐ Definir el tratamiento de la foto del RUT en el canal del gestor (conversión a PDF o otra regla de formato).

☑ Tamaño empresarial (Ley 2024 de 2020): se extrae y se entrega en los paquetes; el cálculo del plazo de pago queda fuera del alcance.

☑ Régimen LA/FT de la empresa: SAGRILAFT (vigilada por la Superintendencia de Sociedades). Falta confirmar con la empresa que cumple las condiciones de aplicación del Capítulo X.

☐ Verificar si el formulario contempla la autorización de los datos de representantes, junta y socios.

☐ Obtener la autorización escrita de la empresa para la observación y el cronometraje.

☐ Validar este levantamiento con al menos un actor distinto al autor (revisor u oficial de cumplimiento).

☐ Precisar la fuente de la estimación de 14 a 16 minutos.

☐ Cronometrar entre 10 y 15 trámites al cerrar el mapeo y verificar la estimación.
