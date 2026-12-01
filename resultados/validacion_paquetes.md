# Paquetes de salida del kit frente al esquema, con sintéticos

Kit sinteticos_kit_medicion_2026-11-08: 80 terceros (40 jurídicas y 40 naturales; 60 con certificación bancaria). Paquetes construidos con la versión 1 (código igual a la etiqueta evaluacion-congelada: sí) a partir de lo que el prototipo extrajo de los documentos. Medio de pago: transferencia si hay certificación bancaria, tarjeta de crédito si no. Son documentos sintéticos del generador: la verificación muestra que las comprobaciones funcionan, no con qué frecuencia fallan en la operación.

Los esquemas publicados en docs/esquemas/ son los mismos que usa el código: sí.

## Esquema y trazabilidad

| Paquete | Válidos frente al esquema publicado | Válidos según el prototipo | Trazables | Listo | Listo con alertas | No listo |
|---|---|---|---|---|---|---|
| Para listas restrictivas | 80 de 80 | 80 de 80 | 80 de 80 | 80 | 0 | 0 |
| Para el ERP | 80 de 80 | 80 de 80 | 80 de 80 | 20 | 60 | 0 |

Trazable: el paquete trae el código del trámite, la versión y la hora de generación, y su huella SHA-256 se recalcula igual fuera del prototipo.

Alertas (paquetes que traen cada código):

- Paquete para listas, por tipo de persona: ninguna.
- Paquete para el ERP, por tipo de persona: juridica CAMPO_CRITICO_CONFIANZA_BAJA 40, natural CAMPO_CRITICO_CONFIANZA_BAJA 20, natural TITULAR_CUENTA_NOMBRE_DISTINTO 20.

De los paquetes con TITULAR_CUENTA_NOMBRE_DISTINTO, 20 son el mismo nombre con las palabras en otro orden en la certificación bancaria: la alerta pide una revisión que no corresponde a un error. Es una alerta y no un bloqueo, y esos paquetes ya salían con alertas por la confianza del número de cuenta.

## Personas, origen y omisiones

- Jurídicas con todas sus personas (representantes y socios de la verdad, con su número): 40 de 40; personas: 128 de 128.
- Campos del paquete para el ERP con su origen registrado (extraído, manual o interpretado): 1080 de 1120 (96,4 %). Figuran como «ausente»: natural tamano_empresa 40. El tamaño de la empresa sale del certificado de cámara, que no se exige a las personas naturales.
- Omisiones silenciosas (un campo o una persona de la verdad que el paquete no trae ni declara): ninguna; terceros con alguna: 0 de 80.
