# Diccionario de campos

Generado por scripts/evaluacion/diccionario_campos.py (revisión de la asesora, R16). Cada campo de las Tablas 3 y E2 de la tesis con su nombre en el código, la regla de comparación de la evaluación, la categoría y la confianza que le asigna el extractor de la versión 1 (leídas de documentos sintéticos; la confianza es fija por campo, no se mide), si es de alto riesgo y dónde sale en los paquetes (docs/esquemas). La categoría A pesa el doble que la B en el puntaje de extracción.

## RUT

| Campo | Nombre en el código | Comparación | Categoría y confianza | Alto riesgo | Sale en el paquete | Nota |
|---|---|---|---|---|---|---|
| NIT | `nit` | solo los dígitos | A, 0,98 | Sí, con el dígito de verificación | listas: `tercero.nit`; ERP: `tercero.nit` |  |
| Dígito de verificación | `dv` | solo los dígitos | A, 0,98 | Sí, con el NIT | listas: `tercero.dv`; ERP: `tercero.dv` |  |
| Razón social | `razon_social` | texto normalizado (sin tildes, mayúsculas, sin signos) | A, 0,95 | No | listas: `tercero.razon_social_o_nombre`; ERP: `tercero.razon_social_o_nombre` | Persona jurídica |
| Nombre completo | `nombre_completo` | texto normalizado (sin tildes, mayúsculas, sin signos) | A, 0,9 | No | listas: `tercero.razon_social_o_nombre`; ERP: `tercero.razon_social_o_nombre` | Persona natural |
| Dirección principal | `direccion_principal` | texto normalizado (sin tildes, mayúsculas, sin signos) | B, 0,85 | No | ERP: `tercero.direccion` |  |
| Ciudad | `ciudad` | texto normalizado (sin tildes, mayúsculas, sin signos) | B, 0,85 | No | ERP: `tercero.ciudad` |  |
| Correo electrónico | `correo_electronico` | en minúsculas | B, 0,9 | No | ERP: `tercero.correo_electronico` |  |
| Teléfono | `telefono_1` | solo los dígitos | B, 0,85 | No | ERP: `tercero.telefono` |  |
| Código de la actividad principal | `actividad_principal_codigo` | solo los dígitos | B, 0,9 | No | ERP: `tercero.actividad_economica_principal_ciiu` |  |
| Fecha de generación del documento | `fecha_generacion_documento` | fecha con guiones | A, 0,98 | No | — | No sale en los paquetes: sirve para la vigencia del documento |
| Casilla 53 (lista de códigos) | `responsabilidades` | conjunto | — | No | ERP: `tributario.responsabilidades` | Lista; se compara como conjunto de códigos de dos dígitos |
| Representantes legales y socios (lista) | `representantes, socios` | conjunto | — | Sí, los representantes | listas: `personas_relacionadas` | Lista, hojas 3 y 4 del RUT; se compara como conjunto de números de identificación |

## Certificado de cámara

| Campo | Nombre en el código | Comparación | Categoría y confianza | Alto riesgo | Sale en el paquete | Nota |
|---|---|---|---|---|---|---|
| NIT | `nit` | solo los dígitos | A, 0,95 | Sí | — | No sale: el portal lo compara con el del RUT al cargar el certificado |
| Razón social | `razon_social` | texto normalizado (sin tildes, mayúsculas, sin signos) | A, 0,95 | No | — | No sale: entra al cruce con el RUT (módulo 3) |
| Cámara de comercio emisora | `camara_comercio_emisora` | texto normalizado (sin tildes, mayúsculas, sin signos) | A, 0,95 | No | — |  |
| Número de matrícula | `matricula_no` | solo los dígitos | A, 0,95 | No | — |  |
| Fecha de expedición | `fecha_expedicion` | fecha con guiones | A, 0,95 | No | — | No sale: sirve para la vigencia |
| Último año renovado | `ultimo_ano_renovado` | solo los dígitos | A, 0,95 | No | — | No sale: sirve para la renovación |
| Código CIIU principal | `ciiu_principal` | solo los dígitos | B, 0,85 | No | — |  |
| Representantes legales (lista) | `representantes` | conjunto | — | Sí | listas: `personas_relacionadas` | Lista; se compara como conjunto de números de identificación |
| Tamaño de la empresa | `tamano_empresa` | texto normalizado (sin tildes, mayúsculas, sin signos) | B, 0,85 | No | ERP: `tercero.tamano_empresa` | Fuera de la Tabla E2: no se evalúa |

## Certificación bancaria

| Campo | Nombre en el código | Comparación | Categoría y confianza | Alto riesgo | Sale en el paquete | Nota |
|---|---|---|---|---|---|---|
| Banco | `banco` | texto normalizado (sin tildes, mayúsculas, sin signos) | A, 0,85 | No | ERP: `pago.certificacion_bancaria.banco` |  |
| Nombre del titular | `nombre_titular` | texto normalizado (sin tildes, mayúsculas, sin signos) | A, 0,85 | Sí | ERP: `pago.certificacion_bancaria.nombre_titular` |  |
| Identificación del titular | `numero_identificacion_titular` | solo los dígitos | A, 0,85 | Sí | — | No sale: se compara con el NIT del RUT (alertas del titular de la cuenta) |
| Tipo de cuenta | `tipo_cuenta` | texto normalizado (sin tildes, mayúsculas, sin signos) | B, 0,75 | No | ERP: `pago.certificacion_bancaria.tipo_cuenta` |  |
| Número de cuenta | `numero_cuenta` | solo los dígitos | B, 0,65 | Sí | ERP: `pago.certificacion_bancaria.numero_cuenta` |  |
| Fecha de expedición | `fecha_expedicion` | fecha con guiones | A, 0,85 | No | — | No sale: sirve para la vigencia |

Las personas de las listas (representantes y socios) llevan su propia confianza en el extractor; el paquete para listas marca para revisión a la persona leída con una confianza menor que el umbral de config/parametros.yaml.
