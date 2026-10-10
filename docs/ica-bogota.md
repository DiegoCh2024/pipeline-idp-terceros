# ICA de Bogotá por llave CIIU

Estado: **propuesta técnica, pendiente de validación por contabilidad e impuestos.**

## 1. Fuente

Listado oficial de actividades y tarifas de la Secretaría Distrital de Hacienda de Bogotá, enlazado desde su
página "Conceptos y tarifas asociadas a la liquidación del impuesto de industria y comercio (ICA)". Según esa
página, la tarifa es la del código de la actividad desarrollada, multiplicada por la base gravable, y se fija
en el artículo 3 del Acuerdo 65 de 2002, modificado por el artículo 6 del Acuerdo 780 de 2020 y por el
artículo 4 del Acuerdo 816 de 2021. La clasificación CIIU Rev. 4 se adoptó con la Resolución SDH-000265 de
2021.

El listado se convierte en `src/idp_terceros/datos/tarifas_ica_bogota.json` con
`python scripts/generar_tarifas_ica.py <archivo.xlsx>`. Es información pública: no contiene datos de terceros.

## 2. Qué contiene la tabla

| Hoja | Contenido | Registros |
|---|---|---|
| GRAVADAS | Agrupación, código, descripción y tarifa por mil de 2021 a 2024 | 486 |
| NO GRAVADAS | Actividades no sujetas al impuesto | 65 |
| GRUPOS | Tarifa de cada agrupación (14 agrupaciones, de 4,14 a 14 por mil) | 14 |

## 3. Cómo se consulta

`consultar_ica_bogota(codigo_ciiu, anio=None)` busca el CIIU (sin ceros a la izquierda: el 0161 es "161" en el
listado). Estados:

| Estado | Significado |
|---|---|
| GRAVADA | Hay un código único y su tarifa por mil |
| NO_GRAVADA | La actividad no está sujeta al ICA |
| AMBIGUA | El CIIU se desagrega en varios códigos de cinco dígitos, o en uno solo con una variante posiblemente no sujeta; el CIIU no basta para elegir |
| NO_ENCONTRADA | El código no figura en el listado |
| INVALIDO | No hay código para consultar |

`interpretar_ica_bogota(tramite)` aplica la consulta a la actividad principal del RUT, **solo si el RUT indica
Bogotá**. Devuelve `origen: "interpretado"` cuando resolvió el campo (código y tarifa de ICA) y `"manual"` cuando
debe diligenciarlo una persona. No bloquea ni enruta: lo que no se resuelve sigue como antes. El resultado
viaja en el paquete para el ERP (`ica`).

## 4. Límites que conviene conocer

1. **La llave CIIU no siempre basta.** Bogotá desagrega 50 códigos CIIU en varios de cinco dígitos y en 40 de ellos
   las tarifas son distintas (por ejemplo, 4711 pasa de 4,14 a 13,8 por mil según la variante). En otros 9 el
   listado trae una sola variante gravada. Esos casos quedan como AMBIGUA y se diligencian a mano.
2. **Tarifas hasta 2024.** El listado publica las tarifas de 2021 a 2024. Para un año posterior se usa la de
   2024 y se avisa. La página oficial no publica una columna posterior; hay que confirmar con contabilidad que
   no hubo cambios.
3. **Las tarifas cambian por año en 61 códigos** (construcción, telecomunicaciones, actividades financieras,
   entre otros), por la transición de los Acuerdos 780 de 2020 y 816 de 2021.
4. **El impuesto se causa por la actividad ejercida en Bogotá**, no por la ciudad de la dirección del RUT. La
   ciudad del RUT es solo un indicio. Fuera de Bogotá el campo sigue siendo manual.
5. **Solo la actividad principal.** El prototipo extrae la actividad principal (casilla 46); un proveedor con
   varias actividades puede tener varias tarifas.
6. **Un listado puede tener errores de transcripción.** Se detectó, por ejemplo, un código compuesto
   ("85232/8551") y una tarifa vacía en 2021 (código 5330). Se tratan, pero no se corrigen valores.

## 5. Para validar con contabilidad e impuestos

1. ¿Las tarifas de 2024 siguen vigentes en 2025 y 2026?
2. Para los 40 CIIU ambiguos, ¿qué dato permite elegir la variante: la descripción de la actividad, el
   objeto del contrato o el concepto de la compra?
3. ¿Se usa la ciudad del RUT como indicio de dónde se ejerce la actividad, o se pregunta al gestor?
4. ¿Debe consultarse también la actividad secundaria?
