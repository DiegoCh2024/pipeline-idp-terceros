# Medición de tiempos del 16 de noviembre de 2026

Medición con gestores y cronómetro, vía manual frente a vía asistida, con el kit de documentos sintéticos de la semilla 3104
(`--gestores 4`: cuatro sesiones S01 a S04 de 10 pares). Los códigos de sesión no identifican a nadie: cada gestor sacó uno al
azar y nadie anotó quién recibió cuál. Solo hay duraciones; ninguna hora del día ni atributo de los gestores.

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
