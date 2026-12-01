# Persistencia del formulario en el ambiente de calidad (A1)

Muestra de trámites de la vía manual abiertos en la plataforma sin modificarlos ni guardarlos, comparada con el formulario impreso y con la verdad del kit 3102 (datos sintéticos). Solo agregados.

## Vacíos de lista en los formularios impresos

- Formularios: 40; vacíos en campos de lista (ciudad, actividad, banco y tipo de cuenta): 96, en 27 trámites. Trámites por número de vacíos: 13 con 0, 6 con 2, 21 con 4. El vacío es de todo o nada por documento: o faltan los dos campos de lista de un documento o ninguno.
- La muestra revisó 7 trámites, 4 de ellos con vacíos, que reúnen 16 de los 96 vacíos. Quedan 23 trámites con vacíos sin revisar en pantalla.

## Lo que se ve en pantalla

| Campo en el impreso | Revisados | Con valor en pantalla igual a la verdad | Distinto | Vacío en pantalla |
|---|---|---|---|---|
| Vacío | 16 | 16 | 0 | 0 |
| Con valor | 10 | 10 | 0 | 0 |

En la muestra, los campos de lista que el formulario impreso trae vacíos sí están guardados en la plataforma y coinciden con la verdad: el vacío es del formulario impreso, no de la digitación. La conclusión vale para los trámites revisados; los demás trámites con vacíos no se han revisado.

## Personas

- Trámites de la muestra: 7 (5 jurídicas). Personas en el impreso: 5; en pantalla: 6; trámites con el mismo número en pantalla y en el impreso: 6.
- En la verdad: 8 representantes, 3 de ellos suplentes, y 6 socios. Filas de suplente vacías en el impreso: 2.
- Trámites en los que el autor anota que en pantalla se marcó «Sí» en representantes legales suplentes sin registrar sus datos: 3. Esos suplentes tampoco están guardados en la plataforma: en personas, el vacío no es del formulario impreso. Si el gestor no registró la fila o si la fila agregada con «+» no se guardó lo responde la prueba controlada (pendiente).
- La columna de personas en pantalla cuenta solo los representantes: en las jurídicas, 5 en pantalla frente a 8 en la verdad; en las naturales, que no tienen representantes en la verdad, 1. Los socios no se revisaron en pantalla.

## Respuestas del autor sobre la plataforma

- ¿El ambiente de calidad ya se limpió? ¿Hay fecha prevista para la próxima limpieza? se limpia automaticamente despues de 60 dias calendario, tambien se puede eliminar manualmente caso por caso.
- ¿Qué botón usaban los gestores para terminar cada sección y cada trámite en la sesión? guardado temporal
- ¿Algún gestor usó el guardado temporal? ¿En qué parte del trámite? al llegar a la parte final del tramite
- ¿Los trámites de la medición quedaron enviados o en borrador? en guardado temporal, si se huvieran enviado arrojaria alertas, de campos pendientes de diliegenciar, en el guardado temporal guarda los campos como estan sin generar alertas.
- ¿El campo Ciudad depende de elegir antes la Región (lista encadenada)? Si, luego de seleccionarla a traves de una regla  clasificacion según la region.
- ¿Las filas de suplentes, junta y socios se agregan con un botón aparte que guarda la fila? Si, se agregan al marcar SI, se habilita una + que permite agregar de uno a uno los representantes.
