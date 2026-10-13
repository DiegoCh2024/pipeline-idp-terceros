# Aprobación automática: umbral del score y condición de los paquetes

Un trámite se aprueba sin revisión humana solo si cumple **todo** lo siguiente (módulo 4, `decidir_enrutamiento`):

1. no hay coincidencia en listas restrictivas;
2. no hay motivos de revisión obligatoria (un documento vencido que la política dejó pasar, una exención declarada a mano);
3. su **score de extracción** alcanza el umbral (`UMBRAL_APROBACION_AUTOMATICA`, hoy **92 %**);
4. sus **paquetes de salida** (listas y ERP) están en un estado permitido
   (`ESTADOS_PAQUETE_QUE_PERMITEN_APROBACION_AUTOMATICA`, hoy solo `LISTO`).

## Decisiones del autor (11 de octubre de 2026)

**El umbral baja de 95 % a 92 %.** Motivo: los trámites con transferencia daban 94,8 % y nunca llegaban a 95 %. La ficha
del proyecto ya lo registraba como un pendiente (gap 8: «un trámite real que alcance el 95 % y apruebe automático»; el
mejor trámite real quedó en 94,2 %).

**Se agrega la condición de los paquetes.** Se probó que, sin ella, un trámite con la cédula de un representante distinta
entre el RUT y la cámara de comercio (paquete para listas `LISTO_CON_ALERTAS`) se aprobaba solo y se escribía en el ERP.
Se eligió `LISTO` y no «cualquier cosa menos `NO_LISTO`» porque ese caso sale `LISTO_CON_ALERTAS`, y un paquete con
alertas, por definición, pide que alguien lo mire. Para relajarlo se agrega `"LISTO_CON_ALERTAS"` a la tupla; un paquete
`NO_LISTO` no debería permitirse nunca.

## Qué se midió (`python scripts/distribucion_score.py`, semilla 41, 30 de cada tipo)

Documentos sintéticos limpios, flujo de gestión interna:

| Pago | Persona | Score | ¿Alcanza 95 %? | ¿Alcanza 92 %? |
|---|---|---|---|---|
| Transferencia | Jurídica | 94,8 (constante) | no | sí |
| Transferencia | Natural | 84,6 a 87,6 | no | no |
| Tarjeta de crédito | Jurídica | 95,3 (constante) | **sí** | sí |
| Tarjeta de crédito | Natural | 95,2 (constante) | **sí** | sí |

La diferencia entre transferencia y tarjeta es la certificación bancaria: su número de cuenta se lee con confianza fija de
0,65, y eso baja el promedio. Sin certificación, el score sube a 95 %.

Un defecto sembrado a la vez sobre las jurídicas pagadas por transferencia (el score no se mueve en tres de ellos):

| Defecto | Score (mediana) | Aprobaría solo por score (92 %) |
|---|---|---|
| Razón social distinta en la cámara | 90,5 | 0 de 30 |
| Titular de la cuenta distinto | 88,4 | 0 de 30 |
| Número de cuenta equivocado (misma confianza) | 94,8 | **30 de 30** |
| Cédulas de representantes equivocadas en el RUT | 94,8 | **30 de 30** |
| Socios omitidos en el RUT | 94,8 | **30 de 30** |

## Efecto de las dos decisiones juntas, con documentos limpios

| Caso | Umbral 95 % sin condición | Umbral 92 % con condición |
|---|---|---|
| Tarjeta de crédito, persona jurídica o natural | se aprueba solo | se aprueba solo (paquetes `LISTO`) |
| Transferencia, persona jurídica | revisión humana (94,8 < 95) | **revisión humana**: el paquete del ERP sale `LISTO_CON_ALERTAS` por el número de cuenta (`CAMPO_CRITICO_CONFIANZA_BAJA`) |
| Transferencia, persona natural | revisión humana | revisión humana |
| Tarjeta, cédula distinta entre RUT y cámara | **se aprobaba solo** | revisión humana (`PERSONA_EN_UNA_SOLA_FUENTE`) |

**Con documentos limpios, bajar el umbral a 92 % no cambia ninguna decisión**: el beneficio real viene de la condición de
los paquetes, que detiene los casos con errores que el score no ve. La transferencia sigue yendo a revisión porque el
número de cuenta es un campo de alto riesgo que una persona confirma, que es lo que la metodología de la tesis
establece. Si se quisiera aprobar solas las transferencias, habría que aceptar `LISTO_CON_ALERTAS` o subir la confianza
con la que se lee la cuenta, y lo primero reabre el riesgo del caso anterior.

## Límites

1. **El score casi no varía con el documento.** Su componente principal es la confianza que el propio extractor asigna a
   cada campo: constantes fijas (0,85 a 0,98 según la categoría), no errores medidos. Por eso todas las jurídicas limpias
   dan exactamente 94,8 %. El umbral no está calibrado contra errores reales; la ficha lo marca como pendiente.
2. **Un número de cuenta equivocado, con la misma confianza, no lo detecta ni el score ni los paquetes** (ver
   `docs/paquetes-de-salida.md`, defectos no detectables por diseño). Por eso la transferencia pasa por una persona.
3. Los números son de documentos sintéticos escritos a partir de los mismos extractores. Muestran cómo se comporta la
   regla, no con qué frecuencia ocurren esos errores en los documentos reales.

## Para la tesis

El umbral y la condición son decisiones del autor tomadas sobre datos de desarrollo y sintéticos, no una calibración.
Con el conjunto de prueba debe reportarse: cuántos trámites aprobados automáticamente tenían errores (falsos casos sin
conflicto), cuántos fueron a revisión solo por la condición de los paquetes y cuántos de esos tenían un error real.

## Secuencia completa y calibración pendiente (C2 y C3)

| Fecha | Umbral | Motivo |
|---|---|---|
| Propuesta inicial | 95 % | Valor esperado fijado en la propuesta, sin calibración |
| 11 de octubre de 2026 | 92 % | Los trámites con transferencia daban 94,8 % y nunca llegaban a 95 %; el cambio se hizo **después de ver esos resultados** |
| Pendiente | Derivado de los datos | Lo calcula `scripts/evaluacion/calibrar_umbral.py` en el conjunto de desarrollo; el autor lo aprueba |

El 92 % se eligió mirando resultados, y eso es justamente lo que un jurado preguntaría («¿por qué bajó el umbral después de ver los
resultados?»). La respuesta honesta tiene dos salidas, y el informe cuenta la secuencia completa en cualquiera de las dos:

1. **Declarar el 95 % como umbral preregistrado** y reportar lo que pasó con él en el conjunto reservado: cuántos trámites
   alcanzaron, cuántos de los aprobados tenían errores.
2. **Declarar el 92 % como exploratorio** y reemplazarlo por el umbral derivado en desarrollo con un criterio de costo explícito.

### Cómo se deriva

`python scripts/evaluacion/calibrar_umbral.py tramites.csv` (ver el encabezado del script):

1. Cada trámite es correcto si todos sus campos críticos coinciden con el valor verificado, e incorrecto si al menos uno no.
2. En el **conjunto de desarrollo** (documentos reales de desarrollo y sintéticos con defectos sembrados, **reportados por separado**) se
   analizan la curva de confiabilidad del puntaje (deciles), el Brier score, la curva ROC y la de precisión-recall.
3. Para umbrales de 80 a 99 se calcula la tasa de falsas aprobaciones automáticas (trámites incorrectos entre los aprobados solos) y
   la proporción de revisiones evitadas.
4. El **umbral recomendado** es el menor que mantiene esa tasa por debajo de un máximo que fija el autor. Se propone **2 %**: de cada
   50 trámites que se aprueban solos, a lo sumo uno con un error. El criterio de costo: una aprobación equivocada escribe un dato
   malo en el maestro de terceros, que se propaga a pagos y reportes y se descubre tarde; una revisión de más cuesta unos minutos
   de una persona. Con ese costo asimétrico se prefiere una tasa de falsas aprobaciones baja aunque se evite menos revisiones.
5. Ese umbral se aplica **una sola vez** al conjunto reservado (`--aplicar-a-reservado`, que exige la etiqueta
   `evaluacion-congelada` y deja constancia para que no se repita) y se reporta la matriz de confusión con intervalos.

### Si el resultado es negativo

Si el puntaje no discrimina entre trámites correctos e incorrectos (ningún umbral cumple el máximo, o el Brier es peor que el de
«sin información»), se reporta tal cual: es un hallazgo legítimo, porque el puntaje se construye con confianzas fijas del extractor y
no con errores medidos. El trabajo futuro es reemplazarlas por confianzas medidas, por ejemplo tasas de acierto por campo y fuente
estimadas en desarrollo.

`config/parametros.yaml` no cambia hasta que el autor apruebe el umbral derivado.
