# Umbral de aprobación automática

Un trámite se aprueba sin revisión humana cuando su **score de extracción** alcanza un umbral y no hay coincidencias en
listas restrictivas ni motivos de revisión obligatoria (`UMBRAL_APROBACION_AUTOMATICA`, módulo 4).

## Decisión

El 11 de octubre de 2026 el autor bajó el umbral **de 95 % a 92 %**.

Motivo: ningún documento real ni de los generados por el proyecto superó el 95 %. La ficha del proyecto ya lo
registraba como un pendiente (gap 8: «un trámite real que alcance el 95 % y apruebe automático»; el mejor trámite real
quedó en 94,2 %), y los PDF sintéticos completos de personas jurídicas dan **94,8 %**. Con 95, todo trámite iba a
revisión humana.

Las pruebas unitarias que sí superan el 95 % usan datos construidos a mano con confianzas altas; no son documentos.

## Qué se midió (`python scripts/distribucion_score.py`)

Documentos sintéticos con el flujo de gestión interna y pago por transferencia, 30 de cada tipo (semilla 41):

| Caso | Score | Con umbral de 92 % |
|---|---|---|
| Persona jurídica limpia | 94,8 (mínimo, mediana y máximo iguales) | los 30 se aprueban solos |
| Persona natural limpia | de 84,6 a 87,6 | los 30 van a revisión |

Un defecto sembrado a la vez sobre las jurídicas:

| Defecto | Score (mediana) | Aprobarían solos |
|---|---|---|
| Razón social distinta en la cámara | 90,5 | 0 de 30 |
| Titular de la cuenta distinto | 88,4 | 0 de 30 |
| Número de cuenta equivocado (misma confianza) | 94,8 | **30 de 30** |
| Cédulas de representantes equivocadas en el RUT | 94,8 | **30 de 30** |
| Socios omitidos en el RUT | 94,8 | **30 de 30** |

## Qué implica

1. **El score casi no varía con el documento.** Su componente principal es la confianza que el propio extractor asigna a
   cada campo, que son constantes fijas (0,85 a 0,98 según la categoría), no errores medidos. Por eso todas las jurídicas
   limpias dan exactamente 94,8 %. El umbral no está calibrado contra errores reales; la ficha lo marca como pendiente
   desde el principio.
2. **Con 92 %, la regla pasa a ser, en la práctica, «se aprueba toda persona jurídica completa con PDF con texto y se
   revisa toda persona natural»**: el umbral separa por tipo de persona y por completitud, no por calidad de la
   extracción.
3. **Los errores que el score no ve, se aprueban solos.** Un número de cuenta equivocado, cédulas distintas entre el RUT
   y la cámara o un socio omitido no mueven el puntaje.
4. **La decisión no consulta los paquetes de salida.** Probado de punta a punta con un trámite cuya cédula de un
   representante difiere entre el RUT y la cámara: el paquete para listas sale `LISTO_CON_ALERTAS`
   (`PERSONA_EN_UNA_SOLA_FUENTE`), el score es 94,8 % y el trámite se aprueba automáticamente y se escribe en el ERP. Es
   lo contrario del criterio de «ninguna omisión silenciosa» de los paquetes.

## Recomendación pendiente

Que la aprobación automática exija, además del score, que ningún paquete esté `NO_LISTO` (y, si se quiere más estricto,
que ambos estén `LISTO`). Así el umbral más bajo acelera sin saltarse las verificaciones que ya existen. No está
implementado: cambia el comportamiento del flujo y es una decisión del autor.

## Para la tesis

El umbral es una decisión del autor tomada sobre datos de desarrollo y sintéticos, no una calibración. Cuando exista el
conjunto de prueba, lo que debe reportarse es cuántos trámites aprobados automáticamente tenían errores (falsos casos
sin conflicto) y cuántos paquetes `NO_LISTO` o con alertas se aprobaron solos.
