# Medición del 16 de noviembre de 2026: desviaciones, análisis según su origen y estado de cada criterio

Generado por scripts/evaluacion/registro_desviaciones.py (revisión de la asesora, R01). La fecha es la primera vez que el registro aparece en el repositorio (commit); lo que no tiene registro queda «sin fecha registrada». Las cifras salen de resultados/.

## Tabla R01. Registro de desviaciones

| Desviación o decisión | Fecha (commit) | Motivo | Efecto potencial | Sensibilidad |
|---|---|---|---|---|
| Una sesión de 10 pares por gestor, en lugar de sesiones de cuatro | 15-nov-2026 (33d0cc5) | Disponibilidad de los gestores | Fatiga; más dependencia dentro de la sesión | Antes y después de la pausa (sensibilidad.md) |
| Gemelo «a» siempre manual y «b» siempre asistido | 22-nov-2026 (c6207f4) | Error de ejecución | Confunde la vía con el caso | Carga de los gemelos (conciliacion_y_carga.md): 38 de 40 pares con los mismos documentos, campos y personas |
| Documentos del kit 3102 con la hoja y el orden del kit 3104 | 22-nov-2026 (c6207f4) | Kit equivocado al cargar | Cambia el número exacto de personas dentro del estrato | Conciliación por el NIT (conciliacion_y_carga.md): 40 de 40 formularios; personas por tercero, E3 1 a 2 y E4 4 a 6 |
| Sesión en que el gestor dejó de revisar los campos señalados | 16-nov-2026 (24e07fe) | Instrucción no uniforme en la primera sesión | Acorta los tiempos asistidos de esa sesión | Sin esa sesión (sensibilidad.md): 29 pares, mediana 1,42 min (-0,10 a 2,57) |
| Par excluido por secciones de la vía manual sin anotar | 16-nov-2026 (e8c99e6) | Registro incompleto | Mínimo | Con 40 pares (sensibilidad.md): mediana 1,47 min (0,70 a 2,62); exactitud con 388 campos (sensibilidad_exactitud.md): 0,753 |
| Bootstrap por sesión reemplazado por la prueba de signos | 17-nov-2026 (1b1d1a9) | Cuatro sesiones no dan un intervalo fiable (35 remuestreos distintos) | Ninguno sobre las estimaciones | Prueba de signos: 4 de 4 sesiones, p = 0,125 |
| Defecto de la certificación bancaria identificado después de medir y no corregido en la versión evaluada | 16-nov-2026 (cd70193) | Los casos sembrados mostraron que acepta un documento de otro tipo en su casilla; no se evalúa otra versión | La versión evaluada detecta ese caso en 18 de 25 (causales_sembradas_v1.md) | El kit no trae documentos de otro tipo: no afecta sus resultados |
| Ajuste de Holm, regla de decisión global y valores de referencia de la validación funcional | 21-nov-2026 (5733661) | Ordenar la lectura antes de evaluar la exactitud | Decisiones informadas por los tiempos ya vistos | Lectura exploratoria (Tabla R01-b) |
| Meta de 1 a 1,5 minutos registrada junto con el análisis | 16-nov-2026 (24e07fe) | Registro tardío | No demuestra que se fijara antes (el inventario la data el 18 de octubre, sin registro anterior en el repositorio) | — |
| Reglas para leer la hoja de apuntes | 16-nov-2026 (e8c99e6) | Escritas tras revisar completitud y legibilidad | Ninguna cambia un tiempo | — |
| Lectura de la ciudad de Bogotá ajustada | 22-nov-2026 (2971537) | La lista de la plataforma y el kit escriben distinto el nombre | Dos valores distintos pasan a correctos | Regla original (sensibilidad_exactitud.md): 283 de 377 (0,751), 2 distintos, frente a 285 de 377 |
| Dos lecturas del programa de formularios corregidas | 22-nov-2026 (2971537) | Defecto del lector | No cambia la regla | Auditoría del lector (r07_origen_vacios.md): la segunda lectura encuentra 44 de 44 valores y 0 en los 96 vacíos |

## Tabla R01-a. Análisis según su origen

La medición de tiempos fue el 16-nov-2026; la regla de la exactitud se registró antes de comparar (docs/medicion-2026-11-16-exactitud.md, 22-nov-2026 (dbf5848)).

| Origen | Análisis | Fecha (commit) |
|---|---|---|
| Previsto en el plan antes de medir | Wilcoxon de rangos con signo | 12-oct-2026 (08b3fbf) |
| Previsto en el plan antes de medir | Intervalo de Wilson | 12-oct-2026 (08b3fbf) |
| Previsto en el plan antes de medir | F1 ≥ 0,90 | 3-oct-2026 (e9d07a8) |
| Previsto en el plan antes de medir | McNemar y bootstrap por documento | 15-nov-2026 (06d1907) |
| Previsto en el plan antes de medir | Diferencia mínima de interés Δ = 2 minutos | 8-nov-2026 (3258209) |
| Modificado después de medir los tiempos | Ajuste de Holm, regla de decisión global y valores de referencia de la validación funcional | 21-nov-2026 (5733661) |
| Modificado después de medir los tiempos | Prueba de signos entre sesiones e intervalo de Hodges-Lehmann | 17-nov-2026 (1b1d1a9) |
| Modificado después de medir los tiempos | Meta de la vía asistida de 1 a 1,5 minutos | 16-nov-2026 (24e07fe) |
| Modificado después de medir los tiempos | Lectura descriptiva de McNemar, Wilcoxon y los intervalos (decisión del plan de correcciones) | 29-nov-2026 (f8c2a0c) |
| Post hoc o complementario | Sin la sesión con la desviación | 16-nov-2026 (24e07fe) |
| Post hoc o complementario | Antes y después de la pausa | 16-nov-2026 (24e07fe) |
| Post hoc o complementario | Por tipo de persona | 21-nov-2026 (c561e13) |
| Post hoc o complementario | Ajuste de la ciudad de Bogotá | 22-nov-2026 (2971537) |
| Post hoc o complementario | Conciliación de los kits y carga de los gemelos (R02) | 29-nov-2026 (61224dd) |
| Post hoc o complementario | Origen de los vacíos y auditoría del lector (R07) | 29-nov-2026 (7e35262) |
| Post hoc o complementario | Sensibilidades de la exactitud (R08) | 29-nov-2026 (2eeed4e) |
| Post hoc o complementario | Pares excluidos como cota inferior (R09) | 29-nov-2026 (459fcd2) |
| Post hoc o complementario | Escenarios de alerta y de aprobación (R12) | 29-nov-2026 (a4783e2) |

## Tabla R01-b. Estado de cada criterio

| Criterio | Kit de la medición | Estado |
|---|---|---|
| F1 macro de la clasificación ≥ 0,90 | Kit: 1,000, verificación interna (oe4_clasificacion.json) | Verificación interna con las plantillas del generador; sin estimación externa |
| F1 micro de la extracción ≥ 0,90 | Kit: 1,000 en 1360 campos, verificación interna (oe4_extraccion.md) | Verificación interna con las plantillas del generador; sin estimación externa |
| Diferencia de exactitud con la vía manual no desfavorable | Frente al formulario impreso: 0,244 (IC 95 % 0,205 a 0,281) (exactitud_digitacion.json); frente a lo guardado en la plataforma: entre 0 y 0,202 (cota_plataforma.json) | Se cumple en el kit, como análisis ingenuo: no es desfavorable en ninguno de los dos extremos de lo guardado; el origen de los vacíos no se puede separar con los registros disponibles (R07) |
| Límite inferior del IC del tiempo ≥ Δ (2 minutos) | 0,78 min (sensibilidad.json) | No se cumple; lectura descriptiva |
| Errores de alto riesgo sin señalar | No estimable: 0 errores en el kit (oe4_alertas.json) | Escenarios (R12): 4 de 29 condiciones distintas con un error se aprueban solas (escenarios_alerta_aprobacion.json; 1 condición se ejecutó en dos grupos y se cuenta una vez) |
| Controles con casos sembrados | Paquetes: 0 de 750 detectables salieron listos; 49 de 50 parciales detectados; 75 de 75 no detectables salieron listos (casos_sembrados_semilla11.json). Carga: 18 de 25 documentos de otro tipo detectados (causales_sembradas_v1.json). Falsas alarmas: 0 | No se cumple el criterio del plan (todos detectados, sin falsas alarmas): no hubo falsas alarmas, pero no se detectaron 7 documentos de otro tipo ni 1 defecto parcialmente detectable |
| SUS ≥ 68 | Media 84,4 (n = 4; rango 75 a 95) (sensibilidad.json) | Se cumple, con una traducción no validada |
| Viabilidad: corre de punta a punta | Demostración de punta a punta en Colab con un trámite del kit (demostracion_colab_2026-11-30.md) | Se cumple en Colab; sin integración con la plataforma |

La clasificación vale para el entorno sintético y no es una aceptación operativa.
