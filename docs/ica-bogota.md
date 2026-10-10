# ICA de Bogotá por llave CIIU

Estado: **propuesta técnica, pendiente de validación por contabilidad e impuestos.**

## 1. Escenario y alcance

Esta interpretación es para **una empresa ubicada en Bogotá**. Se recreó en ese escenario porque es el de la
organización de la que se tomó la muestra. Para una empresa de otro municipio, las tarifas y las reglas de
causación son otras y el campo sigue siendo manual.

Está **sujeta a cambios en la regulación tributaria**, tanto distrital (Bogotá) como nacional. La tabla de
tarifas se regenera con un script cuando se publique un listado nuevo; por eso no vive como valores dentro del
código.

## 2. Fuente

Página oficial de la Secretaría Distrital de Hacienda de Bogotá, "Impuesto de Industria y Comercio (ICA)"
(`https://www.haciendabogota.gov.co/es/impuestos/impuesto-de-industria-y-comercio-ica`, última actualización
del 8 de octubre de 2026, verificada el 9 de octubre de 2026). Según esa página, el artículo 3 del Acuerdo 65
de 2002, modificado por el artículo 6 del Acuerdo 780 de 2020 y por el artículo 4 del Acuerdo 816 de 2021,
establece las tarifas vigentes: la base gravable se multiplica por la tarifa del código de la actividad
desarrollada, y las actividades financieras tributan al 14 por mil. La clasificación CIIU Rev. 4 se adoptó con la
Resolución SDH-000265 de 2021.

El listado de actividades y tarifas ("Listado de actividades y tarifas - homologación códigos CIIU") es el
archivo que enlaza esa página. Su última columna se titula **"Año 2024 y siguientes"**: esa tarifa rige para
2025, 2026 y los años posteriores mientras no cambie la regulación. Las versiones anterior y actual del archivo
tienen los mismos valores; solo cambió ese encabezado.

El listado se convierte en `src/idp_terceros/datos/tarifas_ica_bogota.json` con
`python scripts/generar_tarifas_ica.py <archivo.xlsx>`. Es información pública: no contiene datos de terceros.

## 3. Qué contiene la tabla

| Hoja | Contenido | Registros |
|---|---|---|
| GRAVADAS | Agrupación, código, descripción y tarifa por mil de 2021, 2022, 2023 y 2024 y siguientes | 486 |
| NO GRAVADAS | Actividades no sujetas al impuesto | 65 |
| GRUPOS | Tarifa de cada agrupación (14 agrupaciones, de 4,14 a 14 por mil) | 14 |

## 4. Cómo se consulta

`consultar_ica_bogota(codigo_ciiu, anio=None)` busca el CIIU (sin ceros a la izquierda: el 0161 es "161" en el
listado). Para 2025 y años posteriores devuelve la tarifa de "2024 y siguientes" y lo marca con
`tarifa_rige_en_adelante`. Estados:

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
viaja en el paquete para el ERP (`ica`) e incluye el escenario (`alcance`) y un aviso (`aviso`) que repite que
está sujeto a cambios regulatorios.

## 5. Límites que conviene conocer

1. **La llave CIIU no siempre basta.** Bogotá desagrega 50 códigos CIIU en varios de cinco dígitos y en 40 de ellos
   las tarifas son distintas (por ejemplo, 4711 pasa de 4,14 a 13,8 por mil según la variante). En otros 9 el
   listado trae una sola variante gravada. Esos casos quedan como AMBIGUA y se diligencian a mano.
2. **Cambios regulatorios.** El listado y las tarifas pueden cambiar con la normatividad distrital o nacional.
   La propia página cita, por ejemplo, el Decreto Único Distrital Tributario 639 de 2025. Antes de usar el
   resultado hay que confirmar que el listado sigue siendo el vigente.
3. **Las tarifas cambian por año en 61 códigos** entre 2021 y 2024 (construcción, telecomunicaciones, actividades
   financieras, entre otros), por la transición de los Acuerdos 780 de 2020 y 816 de 2021.
4. **El impuesto se causa por la actividad ejercida en Bogotá**, no por la ciudad de la dirección del RUT. La
   ciudad del RUT es solo un indicio. Fuera de Bogotá el campo sigue siendo manual.
5. **Solo la actividad principal.** El prototipo extrae la actividad principal (casilla 46); un proveedor con
   varias actividades puede tener varias tarifas.
6. **Un listado puede tener errores de transcripción.** Se detectó, por ejemplo, un código compuesto
   ("85232/8551") y una tarifa vacía en 2021 (código 5330). Se tratan, pero no se corrigen valores.

## 6. Para validar con contabilidad e impuestos

1. Para los 40 CIIU ambiguos, ¿qué dato permite elegir la variante: la descripción de la actividad, el
   objeto del contrato o el concepto de la compra?
2. ¿Se usa la ciudad del RUT como indicio de dónde se ejerce la actividad, o se pregunta al gestor?
3. ¿Debe consultarse también la actividad secundaria?
4. ¿Quién confirma, y con qué frecuencia, que el listado sigue vigente?
