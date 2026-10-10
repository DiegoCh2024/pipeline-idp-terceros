# Paquetes de salida: listas restrictivas y ERP

El prototipo **no consulta listas ni carga el ERP**. Entrega dos paquetes estructurados que otro sistema consume.
Se diseñaron con una prioridad: **calidad antes que velocidad**, porque una omisión genera un reproceso.

## 1. Principios

1. **Ninguna omisión silenciosa.** Cada paquete declara su cobertura: qué fuentes se leyeron, cuáles faltaron y qué
   el prototipo no extrae. Si el RUT viene parcial, el paquete lo dice; no entrega una lista que parece completa.
2. **Un contrato de datos y un estado.** Cada paquete cumple un esquema (JSON Schema) y trae un estado:
   `LISTO`, `LISTO_CON_ALERTAS` o `NO_LISTO`. Un paquete que incumple su esquema nunca sale como listo.
3. **Una lista única de personas relacionadas**, con tipo y número de documento obligatorios, origen y estado de
   revisión de cada persona.
4. **La severidad de cada alerta es configuración** (`SEVERIDAD_ALERTAS_PAQUETE`), no lógica fija.

## 2. Estados

| Estado | Significa |
|---|---|
| `LISTO` | Sin alertas: se puede consumir tal cual |
| `LISTO_CON_ALERTAS` | Se puede consumir, pero alguien debe mirar las alertas |
| `NO_LISTO` | Hay un bloqueo: no se debe consumir hasta corregirlo y generar una versión nueva |

## 3. Paquete para listas restrictivas

Contenido: `tercero` (NIT, dígito de verificación, tipo de persona, nombre), `personas_relacionadas`, `cobertura`,
`alertas`, `estado` y `resultado_consulta_listas` (siempre `null`: lo diligencia el sistema receptor).

Cada persona lleva: `relaciones` (representante legal, suplente, socio o miembro de junta), nombre, tipo y número de
documento, dígito de verificación (si es NIT), participación, nacionalidad, `fuentes` (RUT y/o cámara de comercio),
`confianza` y `estado_revision` (`VERIFICADA_ENTRE_FUENTES`, `UNA_FUENTE` o `REQUIERE_REVISION`).

| Alerta | Severidad por defecto | Qué detecta |
|---|---|---|
| `SIN_REPRESENTANTES` | Bloqueo | Persona jurídica sin ningún representante legal |
| `PERSONA_SIN_IDENTIFICACION` | Bloqueo | Persona sin número de documento: no se puede consultar |
| `PERSONA_SIN_NOMBRE` | Bloqueo | Persona sin nombre |
| `IDENTIFICACION_NO_VERIFICABLE` | Bloqueo | Socio con NIT cuyo número no se puede separar del dígito de verificación |
| `TIPO_DOCUMENTO_NO_VALIDO` | Bloqueo | Tipo de documento ausente o no válido para la consulta (catálogo oficial de la DIAN) |
| `CONFLICTO_IDENTIFICACION` | Bloqueo | El RUT y la cámara de comercio dan números distintos para el mismo nombre |
| `TERCERO_SIN_NIT`, `NIT_DV_NO_COINCIDE`, `TERCERO_SIN_NOMBRE`, `TIPO_PERSONA_DESCONOCIDO` | Bloqueo | Datos básicos del tercero |
| `PERSONA_EN_UNA_SOLA_FUENTE` | Alerta | Un representante figura en una fuente y no en la otra |
| `CONFIANZA_BAJA` | Alerta | Persona leída con confianza menor que 0,8 |
| `TABLA_REPRESENTANTES_NO_LEIDA` | Alerta | No se pudo leer la tabla de representantes de la cámara |
| `RUT_SIN_HOJA_REPRESENTANTES`, `RUT_SIN_HOJA_SOCIOS` | Alerta | RUT parcial: sus personas no se pueden verificar |
| `PARTICIPACION_SUPERA_100` | Alerta | Las participaciones suman más de 100 % |

Un RUT de persona jurídica con tres hojas y sin socios es legítimo (no trae la hoja 4 cuando no hay socios que
declarar), y por eso no genera alerta.

### Cómo se evitan las omisiones y los errores de identificación

- El número de identificación de un socio con NIT viene pegado a su dígito de verificación en el RUT. Solo se separa
  si el dígito cuadra con el algoritmo de la DIAN; si no cuadra, la persona queda sin número y el paquete no sale listo.
- Si una persona se encuentra por nombre en las dos fuentes pero con números distintos, ya no se fusiona en silencio:
  queda marcada como conflicto. Antes de este cambio, la consolidación tomaba el número del RUT sin avisar.
- Una persona que aparece como representante y como socio con el mismo número se une en una sola, con ambas relaciones.

### Lo que el prototipo no extrae

Se declara en cada paquete (`cobertura.no_extraido_por_el_prototipo`): los beneficiarios finales, y la distinción entre
socios y miembros de junta directiva, que el RUT (hoja 4) reúne en una misma tabla.

## 4. Paquete para el ERP

Contenido: `tercero` (datos del RUT y tamaño de empresa), `tributario` (responsabilidades de la casilla 53, hallazgos de
la matriz tributaria e interpretación del ICA de Bogotá), `pago` (medio de pago y certificación bancaria),
`origen_de_campos`, `cobertura`, `alertas` y `estado`.

`origen_de_campos` indica, para cada campo, si fue `extraido` (con documento y confianza), `interpretado`, `manual` o
`ausente`. Así, cuando hay un error, se sabe dónde nació y el reproceso es más rápido.

| Alerta | Severidad por defecto | Qué detecta |
|---|---|---|
| `TRANSFERENCIA_SIN_CUENTA` | Bloqueo | Pago por transferencia sin número de cuenta |
| `REGLA_TRIBUTARIA_BLOQUEO` | Bloqueo | Combinación de responsabilidades que la DIAN no admite (matriz tributaria) |
| `REGLA_TRIBUTARIA_ALERTA` | Alerta | Combinación atípica de responsabilidades |
| `CAMPO_AUSENTE` | Alerta | Falta dirección, ciudad, correo, teléfono, actividad económica o medio de pago |
| `CAMPO_CRITICO_CONFIANZA_BAJA` | Alerta | NIT, nombre o número de cuenta leídos con confianza menor que 0,8 |

## 5. Versiones y huella

Cada vez que se construyen los paquetes de un trámite es una **versión nueva** (`version_paquete`), de modo que una
corrección deja rastro. Cada paquete lleva una `huella_sha256` calculada sobre su contenido, sin la hora de generación:
el mismo contenido da la misma huella.

## 6. Contratos de datos

Los esquemas están en `docs/esquemas/` (`paquete_listas_restrictivas.schema.json` y `paquete_erp.schema.json`). La
fuente de verdad es `src/idp_terceros/paquetes.py`; `python scripts/exportar_esquemas_paquetes.py` los regenera, y una
prueba avisa si no están al día. Un paquete con estado listo exige, además, que el tercero y cada persona tengan los
datos mínimos para consultarse: es la última defensa contra una omisión.

## 7. Cómo medir la calidad de los paquetes

- **Omisiones silenciosas:** cero. Es el criterio de aceptación que se propone: toda omisión debe terminar como alerta
  o como paquete no listo. Se mide con casos de defectos sembrados.
- **Completitud de personas** (`cobertura.completitud_personas`): proporción de personas halladas que no requieren
  revisión.
- **Rendimiento al primer intento:** proporción de paquetes que salen válidos y sin bloqueos en la primera
  construcción, sin reproceso. Es la métrica que une calidad y agilidad.

## 8. Limitaciones

- La calidad de un paquete depende de lo que el prototipo logra leer; los defectos de lectura (OCR) que no generen
  una señal de confianza baja pueden pasar. Por eso se mide con documentos sembrados.
- La consulta en listas y la carga al ERP no se implementan: el estado del paquete no garantiza el resultado de esos
  procesos, solo que los datos están completos y son consistentes.
- Los umbrales (confianza de 0,8) y las severidades por defecto son decisiones del autor, pendientes de validar con
  quienes consuman los paquetes.
