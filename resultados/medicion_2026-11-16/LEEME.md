# Medición de tiempos del 16 de noviembre de 2026

Medición con gestores y cronómetro, vía manual frente a vía asistida, en cuatro sesiones S01 a S04 de 10 pares. El orden de las
sesiones y la hoja de apuntes salieron del kit de la semilla 3104 (`--gestores 4`); los documentos fueron los del kit del 8 de
noviembre, semilla 3102 (ver Desviaciones). Los códigos de sesión no identifican a nadie: cada gestor sacó uno al azar y nadie
anotó quién recibió cuál. Solo hay duraciones; ninguna hora del día ni atributo de los gestores.

## Procedencia

- Hoja de apuntes de la sesión, guardada por Excel el 16 de noviembre de 2026: SHA-256 `7eb91000 51259888 e529d649 35578519 6f0b14d8 a8213abc b4bd4beb e97aedbc` (en grupos de 8 caracteres). No se versiona.
- Ajustes de anotación, escritos después de revisar la hoja y antes de analizarla: `docs/medicion-2026-11-16-ajustes.yaml`.

## Cómo se rehace

```bash
python scripts/evaluacion/apuntes_a_captura.py sinteticos_kit_medicion_2026-11-15_4gestores APUNTES.xlsx captura.xlsx --ajustes docs/medicion-2026-11-16-ajustes.yaml
python scripts/evaluacion/preparar_tiempos.py captura.xlsx --salida captura_tiempos.xlsx
python scripts/evaluacion/analizar_tiempos.py captura_tiempos.xlsx --salida resultados/medicion_2026-11-16/oe4_tiempos_sus.md --figura resultados/medicion_2026-11-16/oe4_tiempos.png   # la figura no se versiona
python scripts/evaluacion/sensibilidad_tiempos.py captura.xlsx --excluir-sesion S01 --motivo "el gestor dejó de revisar los campos señalados en la vía asistida"
```

## Desviaciones del protocolo, que constan en el informe

- Una sola sesión de 20 trámites por gestor, frente a los 8 del protocolo, por la disponibilidad de los gestores.
- Vía manual: el cronómetro se detenía en cada sección y el total es la suma de las secciones; el paso de una sección a otra no
  quedó contado, de modo que la vía manual queda algo subestimada.
- En una sesión el gestor dejó de revisar los campos señalados en la vía asistida; desde la segunda sesión se dio a todos la misma
  instrucción de revisarlos. Esa diferencia acorta los tiempos asistidos de esa sesión.
- Un par excluido por secciones manuales sin anotar.
- Documentos del kit del 8 de noviembre (semilla 3102) con la hoja y el orden del kit de cuatro gestores (semilla 3104). Se
  estableció el 22 de noviembre, al emparejar por el NIT los formularios del ambiente de calidad: los 40 de la vía manual
  (trámites 327847 a 327886) son del kit 3102, y las 80 filas de la hoja coinciden con la asignación del kit 3104. Los dos kits
  tienen la misma estructura por par (tipo de persona, documentos y estrato), de modo que cada tiempo quedó en su estrato; cambia
  el número exacto de personas relacionadas dentro del estrato (E3, 1 a 2; E4, 4 a 6).
- La vía manual se hizo siempre sobre el gemelo «a» y la asistida siempre sobre el «b», no con el reparto de la hoja (20 y 20).
  Ningún gestor procesó el mismo documento en las dos vías.
