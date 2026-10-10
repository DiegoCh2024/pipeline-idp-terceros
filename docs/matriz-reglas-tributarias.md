# Matriz de reglas de negocio tributario (casilla 53 del RUT)

Estado: **propuesta técnica, pendiente de validación por contabilidad e impuestos.** Las reglas viven en el
código como configuración (`REGLAS_TRIBUTARIAS` y `ACCION_TRIBUTARIA_POR_SEVERIDAD`, en el Módulo 1 del
cuaderno); este documento es la versión legible para revisarlas.

## 1. Fuente

Se contrastó con el catálogo y las definiciones oficiales de la DIAN: *Instructivo de Calidad del Registro
Único Tributario RUT*, IN-CAC-0237, versión 3, sección 31 (casilla 53). No se usó una lista de memoria.

> Corrección sobre la matriz de trabajo inicial: citaba la Resolución 000114 de 2020 como fuente de los
> códigos. Esa resolución adopta la clasificación de actividades económicas CIIU Rev. 4 A.C.; no contiene la
> tabla de responsabilidades de la casilla 53.

## 2. Códigos del alcance

| Código | Nombre oficial | A quién aplica según el instructivo |
|---|---|---|
| 04 | Impuesto sobre la renta y complementario, régimen tributario especial | Entidades (ESAL calificadas, cooperativas y sector solidario). Una ESAL se inscribe con 05 y pasa a 04 por actualización de oficio tras su calificación |
| 05 | Impuesto sobre la renta y complementario, régimen ordinario | Personas naturales y jurídicas sin beneficio especial |
| 07 | Retención en la fuente a título de renta | Entidades de derecho público, fondos, consorcios y "las demás personas naturales o jurídicas" que por sus funciones deban retener; personas naturales comerciantes con patrimonio o ingresos superiores a 30.000 UVT |
| 09 | Retención en la fuente en el impuesto sobre las ventas | Agentes retenedores de IVA (entidades estatales y otros) |
| 15 | Autorretenedor | Se otorga por resolución o decreto; no se restringe a personas jurídicas |
| 42 | Obligado a llevar contabilidad | Todo comerciante, persona natural o jurídica; se registra a solicitud del usuario |
| 47 | Régimen Simple de Tributación | Personas naturales o jurídicas que cumplan el art. 905 ET. **Excluyente con el 05** |
| 48 | Impuesto sobre las ventas (IVA) | Quien venda o preste servicios gravados |
| 49 | No responsable de IVA | **Personas naturales** que cumplen las condiciones del parágrafo 3 del art. 437 ET |
| 52 | Facturador electrónico | Se registra de forma automática al habilitarse |
| 53 | Persona jurídica no responsable de IVA | Personas jurídicas del Régimen Simple que solo desarrollan actividades del numeral 1 del art. 908 ET |

El código 53 no estaba en la matriz inicial y cambia la regla del IVA: una persona jurídica no responsable de
IVA se registra con 53 solo dentro del Régimen Simple; si sus actividades están excluidas, no lleva código de IVA.

## 3. Reglas

Severidad: **BLOQUEO** = combinación que la DIAN no admite; el trámite no se envía. **ALERTA** = combinación
atípica pero posible; va a revisión de contabilidad. Respaldo: *explícito* (el instructivo lo dice así),
*definicional* (se deduce de la definición oficial), *implícito* (se infiere; falta validar), *parcial* (hay
casos legítimos que la incumplen), *propuesta* (de la matriz de trabajo, sin respaldo localizado).

| Id | Regla | Severidad | Respaldo |
|---|---|---|---|
| RT-01 | 05 y 47 no coexisten | BLOQUEO | Explícito: "La responsabilidad 47 es excluyente con la 5" |
| RT-02 | 48 y 49 no coexisten | BLOQUEO | Definicional |
| RT-03 | 49 solo en persona natural | BLOQUEO | Explícito: "Son personas naturales…" |
| RT-04 | 04 solo en persona jurídica | BLOQUEO | Implícito: el régimen especial es de entidades |
| RT-05 | 53 solo en persona jurídica | BLOQUEO | Explícito |
| RT-06 | 53 exige 47 | ALERTA | Implícito |
| RT-07 | 04 y 05 no coexisten | ALERTA | Implícito: se inscribe con 05 y se actualiza a 04 |
| RT-08 | 04 y 47 no coexisten | ALERTA | Propuesta; no se localizó regla explícita |
| RT-09 | Persona jurídica sin 42 | ALERTA | Parcial: se registra a solicitud del usuario |
| RT-10 | Persona jurídica sin 07 | ALERTA | Parcial: no toda persona jurídica la tiene |
| RT-11 | Persona natural con 15 | ALERTA | Propuesta |

## 4. Dónde se aparta de la matriz de trabajo inicial, y por qué

| Regla propuesta | Qué propone la matriz inicial | Qué hace el sistema | Motivo |
|---|---|---|---|
| Persona jurídica sin 42 | Error de bloqueo | Alerta a contabilidad | El instructivo dice que la responsabilidad se registra a solicitud del usuario; su ausencia puede ser una omisión, no una prohibición |
| Persona jurídica sin 07 | Error de bloqueo | Alerta a contabilidad | El instructivo no la declara universal para personas jurídicas |
| Persona jurídica con 49 | Se justifica porque "las sociedades nacen responsables de IVA" | Bloqueo, con otra razón | La regla es correcta pero por otro motivo: el 49 es de personas naturales. La responsabilidad de IVA depende de la actividad, no de la forma jurídica |
| Persona natural con 15 | Prohibido | Alerta | El instructivo no restringe el autorretenedor a personas jurídicas |
| 04 y 05 | Bloqueo | Alerta | Una entidad figura con 05 hasta su calificación; la transición puede dejar ambos de forma transitoria |

Una persona jurídica **no está obligada** a ser responsable de IVA (48): puede tener actividades excluidas y no
llevar ningún código de IVA.

## 5. Escenarios de prueba

Probados en `tests/test_reglas_tributarias.py`.

| Escenario | Datos | Resultado del sistema |
|---|---|---|
| 1. Persona natural ordinaria, no responsable de IVA | PN · 05, 49 | Pasa |
| 2. Persona jurídica comercializadora | PJ · 05, 07, 42, 48, 52 | Pasa |
| 3. Persona natural en régimen especial | PN · 04, 49 | **Bloqueo** (RT-04) |
| 4. Persona jurídica sin 42 ni 07 | PJ · 05, 48 | **Alertas** RT-09 y RT-10, a contabilidad (la matriz inicial pedía rechazo) |
| 5. Choque de renta | PJ · 05, 47, 48, 42, 07 | **Bloqueo** (RT-01) |

## 6. La UVT en las condiciones de la matriz

Varias condiciones legales de los códigos se expresan en UVT, la medida de valor que la DIAN ajusta cada año en
desarrollo del artículo 868 del Estatuto Tributario. Para 2026 la UVT es de **$52.374**, fijada por la
Resolución 000238 del 15 de diciembre de 2025 de la DIAN (verificada en la resolución oficial).

| Condición (instructivo IN-CAC-0237 v3) | En UVT | En pesos de 2026 |
|---|---|---|
| Código 49: ingresos brutos de la actividad inferiores a | 3.500 | 183.309.000 |
| Código 07: persona natural comerciante con patrimonio o ingresos superiores a | 30.000 | 1.571.220.000 |

La matriz **no evalúa** estos umbrales: el RUT no trae los ingresos. Se registran aquí para que contabilidad los
tenga a mano. En el código, la UVT vive en `UVT_POR_ANIO` (solo años verificados; para otro año hay que agregar
el valor desde la resolución) y la regla de pago por monto puede expresarse en UVT.

## 7. Qué decide cada severidad

La acción por severidad es configurable (`ACCION_TRIBUTARIA_POR_SEVERIDAD`): por defecto BLOQUEO impide enviar
el formulario y ALERTA envía el caso a revisión obligatoria de contabilidad, sin importar el score. Si
contabilidad prefiere que los bloqueos también pasen a revisión, se cambia ese valor sin tocar la lógica.

## 8. Para validar con contabilidad e impuestos

1. ¿Cada regla de BLOQUEO coincide con lo que ya rechazan hoy? ¿Hay excepciones reales?
2. ¿Se confirma que una persona jurídica sin 42 o sin 07 debe revisarse y no rechazarse?
3. RT-08 (04 y 47): ¿hay norma que los haga excluyentes? Está sin respaldo localizado.
4. RT-11: ¿es posible un autorretenedor persona natural en su operación?
5. Las tarifas de ICA por actividad para Bogotá (Acuerdo 65 de 2002) siguen pendientes: no forman parte de
   esta matriz y requieren la tabla vigente de la Secretaría Distrital de Hacienda.

## 9. Limitaciones

- Las reglas se aplican sobre los códigos tal como los extrae el prototipo, sin considerar la confianza de la
  lectura: un código mal leído por OCR podría generar un hallazgo falso. Si no se extrae ningún código, no se
  acusa ausencia de obligaciones.
- El instructivo cambia con el tiempo; la versión usada es la 3.
- Las reglas no sustituyen el criterio de contabilidad: son una primera línea para detectar lo imposible y
  señalar lo atípico.
