# Escenarios de alerta y de aprobación con casos sembrados

Versión 1 del prototipo (código igual a la etiqueta evaluacion-congelada: sí), sin cambiar reglas. Documentos sintéticos del generador (semilla 41, 30 personas jurídicas y 30 naturales), flujo de gestión interna; cada trámite recorre el portal y el cierre completos y el defecto se aplica a la salida del extractor. **Es una tasa por escenario construido, no una tasa de la operación**: muestra qué decide la regla ante cada error, no con qué frecuencia ocurren esos errores.

Regla de aprobación automática: sin coincidencia en la lista simulada, sin motivo de revisión obligatoria, puntaje de extracción mayor o igual a 92 % y los dos paquetes en estado LISTO. Pesos del puntaje: 0,5 para la confianza de los campos, 0,3 para la completitud y 0,2 para el cruce entre documentos (config/parametros.yaml; registrados en docs/inventario.yaml).

## Cómo se simula la lista restrictiva

El módulo 4 consulta una lista fija de prueba con 1 NIT y 1 nombre ficticios (LISTA_RESTRICTIVA_SIMULADA_NIT y LISTA_RESTRICTIVA_SIMULADA_NOMBRES): compara el NIT del RUT y el nombre del tercero y de sus representantes. Ningún NIT sintético de estos escenarios está en la lista (0 coincidencias), así que «sin coincidencia en listas» se cumple por construcción; el escenario de control muestra que la regla sí actúa cuando el nombre coincide.

## Resultados por escenario

| Escenario | Confianza | Persona | Pago | n | Alerta de confianza | Paquete para listas | Paquete para el ERP | Puntaje (mediana) | Decisión | Regla |
|---|---|---|---|---|---|---|---|---|---|---|
| **Apéndice H: limpios** | | | | | | | | | | |
| Sin defecto | — | jurídica | transferencia | 30 | 30 | 30 listo | 30 con alertas | 94,8 | 30 revisión | 30 condición de los paquetes |
| Sin defecto | — | jurídica | tarjeta | 30 | 0 | 30 listo | 30 listo | 95,3 | 30 aprobado solo | 30 todas las condiciones |
| Sin defecto | — | natural | transferencia | 30 | 30 | 30 listo | 30 con alertas | 85,3 | 30 revisión | 30 puntaje bajo el umbral |
| Sin defecto | — | natural | tarjeta | 30 | 0 | 30 listo | 30 listo | 95,2 | 30 aprobado solo | 30 todas las condiciones |
| **Apéndice H: un defecto** | | | | | | | | | | |
| NIT distinto en la cámara | de lectura | jurídica | transferencia | 30 | — | — | — | — | 30 rechazo en la carga | 30 el portal no deja continuar (cámara de comercio) |
| NIT distinto en la cámara | de lectura | jurídica | tarjeta | 30 | — | — | — | — | 30 rechazo en la carga | 30 el portal no deja continuar (cámara de comercio) |
| Razón social distinta en la cámara | de lectura | jurídica | transferencia | 30 | 30 | 30 listo | 30 con alertas | 90,5 | 30 revisión | 30 puntaje bajo el umbral |
| Razón social distinta en la cámara | de lectura | jurídica | tarjeta | 30 | 0 | 30 listo | 30 listo | 86,8 | 30 revisión | 30 puntaje bajo el umbral |
| Titular de la cuenta distinto | de lectura | jurídica | transferencia | 30 | 30 | 30 listo | 30 con alertas | 88,4 | 30 revisión | 30 puntaje bajo el umbral |
| Número de cuenta equivocado | de lectura | jurídica | transferencia | 30 | 30 | 30 listo | 30 con alertas | 94,8 | 30 revisión | 30 condición de los paquetes |
| Cédulas de los representantes equivocadas en el RUT | de lectura | jurídica | transferencia | 30 | 30 | 30 con alertas | 30 con alertas | 94,8 | 30 revisión | 30 condición de los paquetes |
| Cédulas de los representantes equivocadas en el RUT | de lectura | jurídica | tarjeta | 30 | 0 | 30 con alertas | 30 listo | 95,3 | 30 revisión | 30 condición de los paquetes |
| Socios omitidos en el RUT | — | jurídica | transferencia | 30 | 30 | 30 listo | 30 con alertas | 94,8 | 30 revisión | 30 condición de los paquetes |
| Socios omitidos en el RUT | — | jurídica | tarjeta | 30 | 0 | 30 listo | 30 listo | 95,3 | 30 aprobado solo | 30 todas las condiciones |
| **Errores críticos** | | | | | | | | | | |
| Número de cuenta equivocado | de lectura | jurídica | transferencia | 30 | 30 | 30 listo | 30 con alertas | 94,8 | 30 revisión | 30 condición de los paquetes |
| Número de cuenta equivocado | de lectura | natural | transferencia | 30 | 30 | 30 listo | 30 con alertas | 85,3 | 30 revisión | 30 puntaje bajo el umbral |
| Número de cuenta equivocado | alta (0,95) | jurídica | transferencia | 30 | 0 | 30 listo | 30 listo | 94,9 | 30 aprobado solo | 30 todas las condiciones |
| Número de cuenta equivocado | alta (0,95) | natural | transferencia | 30 | 0 | 30 listo | 30 con alertas | 85,6 | 30 revisión | 30 puntaje bajo el umbral |
| Cédula de un representante equivocada en la cámara (una fuente) | de lectura | jurídica | transferencia | 30 | 30 | 30 con alertas | 30 con alertas | 94,8 | 30 revisión | 30 condición de los paquetes |
| Cédula de un representante equivocada en la cámara (una fuente) | de lectura | jurídica | tarjeta | 30 | 0 | 30 con alertas | 30 listo | 95,3 | 30 revisión | 30 condición de los paquetes |
| Cédula de un representante equivocada en la cámara (una fuente) | baja (0,5) | jurídica | transferencia | 30 | 30 | 30 con alertas | 30 con alertas | 94,8 | 30 revisión | 30 condición de los paquetes |
| Cédula de un representante equivocada en la cámara (una fuente) | baja (0,5) | jurídica | tarjeta | 30 | 30 | 30 con alertas | 30 listo | 95,3 | 30 revisión | 30 condición de los paquetes |
| Cédula de un representante equivocada en el RUT y en la cámara (las dos) | de lectura | jurídica | transferencia | 30 | 30 | 30 listo | 30 con alertas | 94,8 | 30 revisión | 30 condición de los paquetes |
| Cédula de un representante equivocada en el RUT y en la cámara (las dos) | de lectura | jurídica | tarjeta | 30 | 0 | 30 listo | 30 listo | 95,3 | 30 aprobado solo | 30 todas las condiciones |
| Cédula de un representante equivocada en el RUT y en la cámara (las dos) | baja (0,5) | jurídica | transferencia | 30 | 30 | 30 con alertas | 30 con alertas | 94,8 | 30 revisión | 30 condición de los paquetes |
| Cédula de un representante equivocada en el RUT y en la cámara (las dos) | baja (0,5) | jurídica | tarjeta | 30 | 30 | 30 con alertas | 30 listo | 95,3 | 30 revisión | 30 condición de los paquetes |
| NIT alterado con dígito de verificación válido, en el RUT | de lectura | jurídica | transferencia | 30 | — | — | — | — | 30 rechazo en la carga | 30 el portal no deja continuar (cámara de comercio) |
| NIT alterado con dígito de verificación válido, en el RUT | de lectura | jurídica | tarjeta | 30 | — | — | — | — | 30 rechazo en la carga | 30 el portal no deja continuar (cámara de comercio) |
| NIT alterado con dígito de verificación válido, en el RUT | de lectura | natural | transferencia | 30 | — | — | — | — | 30 rechazo en la carga | 30 el portal no deja continuar (certificación bancaria) |
| NIT alterado con dígito de verificación válido, en el RUT | de lectura | natural | tarjeta | 30 | 0 | 30 listo | 30 listo | 95,2 | 30 aprobado solo | 30 todas las condiciones |
| NIT alterado con dígito de verificación válido, en el RUT | baja (0,5) | jurídica | transferencia | 30 | — | — | — | — | 30 rechazo en la carga | 30 el portal no deja continuar (cámara de comercio) |
| NIT alterado con dígito de verificación válido, en el RUT | baja (0,5) | jurídica | tarjeta | 30 | — | — | — | — | 30 rechazo en la carga | 30 el portal no deja continuar (cámara de comercio) |
| NIT alterado con dígito de verificación válido, en el RUT | baja (0,5) | natural | transferencia | 30 | — | — | — | — | 30 rechazo en la carga | 30 el portal no deja continuar (certificación bancaria) |
| NIT alterado con dígito de verificación válido, en el RUT | baja (0,5) | natural | tarjeta | 30 | 30 | 30 listo | 30 con alertas | 93,6 | 30 revisión | 30 condición de los paquetes |
| **Control de la lista simulada** | | | | | | | | | | |
| Nombre del tercero igual al de la lista simulada | — | natural | tarjeta | 30 | 0 | 30 listo | 30 listo | 95,2 | 30 revisión | 30 coincidencia en la lista simulada |

## Lectura

- Combinaciones de escenario con un error, tipo de persona y medio de pago (filas ejecutadas): 30, con 29 condiciones distintas. En 4 de ellas al menos un trámite con el error se aprueba solo:
  - Socios omitidos en el RUT (jurídica, tarjeta): 30 de 30.
  - Número de cuenta equivocado (confianza alta (0,95); jurídica, transferencia): 30 de 30.
  - Cédula de un representante equivocada en el RUT y en la cámara (las dos) (confianza de lectura; jurídica, tarjeta): 30 de 30.
  - NIT alterado con dígito de verificación válido, en el RUT (confianza de lectura; natural, tarjeta): 30 de 30.
- Proporción de combinaciones con un error que se aprueban solas: 4 de 30 (13,3 %). Cada combinación se aplicó a 30 trámites sintéticos del mismo generador, que tomaron todos la misma decisión, así que equivalen a 120 de 900 trámites, que no son observaciones independientes. Es una proporción de combinaciones de escenarios construidos, con aprobación simulada, no una tasa de falsas aprobaciones de la operación.
- Condición repetida: la fila cuenta_lectura aplica la misma condición que cuenta (Número de cuenta equivocado; confianza de lectura; jurídica, transferencia), con el mismo resultado; se cuenta una vez.
- Proporción de condiciones distintas con un error que se aprueban solas: 4 de 29 condiciones distintas (13,8 %), que equivalen a 120 de 870 trámites, que no son observaciones independientes. Es la proporción que informa la Tabla H4.
- Trámites con error que no se aprueban solos, por la regla que los detiene: 390 condición de los paquetes, 180 el portal no deja continuar (cámara de comercio), 150 puntaje bajo el umbral, 60 el portal no deja continuar (certificación bancaria).
- Los mismos trámites, por condición distinta: 360 condición de los paquetes, 180 el portal no deja continuar (cámara de comercio), 150 puntaje bajo el umbral, 60 el portal no deja continuar (certificación bancaria).
- De las 22 combinaciones con error que llegan al cierre, en 17 el puntaje (mediana) alcanza el umbral de 92 %: el puntaje no separa esos errores de los trámites limpios, y lo que los detiene, cuando se detienen, es la condición de los paquetes.
- Cuando el portal no deja continuar, el cierre invocado directamente, sin la interfaz, habría decidido: 180 no se puede cerrar (faltan documentos o un documento no apto), 60 revisión (puntaje bajo el umbral).
