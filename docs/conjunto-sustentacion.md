# Conjunto de sustentación

El trabajo de grado describe tres grupos de documentos sintéticos: el de desarrollo, con el que se escribieron y ajustaron las reglas;
el kit de la medición, con el que se midieron el tiempo y la exactitud, y el de sustentación, que permanece sellado hasta la defensa y
solo sirve para mostrar el prototipo. Este archivo fija cómo se genera el tercero.

> **Estado (3 de diciembre de 2026): generado**, al postularse el trabajo para sustentación, con lo fijado abajo. Las huellas, la
> composición y la fecha hasta la que pasa la regla de vigencia del prototipo están en `resultados/conjunto_sustentacion_manifiesto.md`;
> si la defensa es después de esa fecha, se regenera con la misma semilla como dice el manifiesto.

## Lo que queda fijado el 2 de diciembre de 2026, antes de generarlo

| Elemento | Valor |
|---|---|
| Semilla | **5001** (no la usa ningún otro conjunto del proyecto: el de desarrollo y los ejemplos usan 7 y 2026; los kits de la medición, 3101 a 3104; los casos sembrados, 11; el puntaje, 41) |
| Generador | `scripts/generar_documentos_sinteticos.py`, tal como está en la etiqueta `version-final-tesis` del repositorio público |
| Cantidad | 10 terceros; el generador hace a cada uno persona jurídica con probabilidad 0,8, según la semilla |
| Prototipo con que se muestra | La versión evaluada, etiqueta `evaluacion-congelada`, en Google Colab o en el equipo del autor (`docs/ejecucion-local.md`) |

## Por qué no se genera todavía

El generador fecha los documentos el día en que se corre, y el prototipo rechaza los documentos expedidos hace más de 90 días (RUT) o
de 30 (certificado de la cámara de comercio y certificación bancaria). Generado hoy, el conjunto estaría vencido en la defensa. Se
genera la semana de la sustentación:

```
python scripts/generar_documentos_sinteticos.py --semilla 5001 --cantidad 10 --salida sinteticos_sustentacion
```

No se usa `--verificar`: esa opción extrae los documentos con el código de `src/`, que no es la versión evaluada.

## Sellado

- El código evaluado está congelado desde la etiqueta `evaluacion-congelada` (15 de octubre de 2026): ningún documento generado
  después puede haber servido para ajustar sus reglas.
- Al generarlo, se registra la huella SHA-256 de cada PDF (`Get-FileHash` en PowerShell o `sha256sum`) en
  `resultados/conjunto_sustentacion_manifiesto.md`, con la fecha de generación, antes de abrir ningún documento en el prototipo.
- Los PDF no se versionan (`sinteticos*/` está en `.gitignore`); con la semilla, el generador y la fecha, se regeneran iguales.
- Su resultado en la defensa es una demostración, no una medición: no entra en ninguna cifra del trabajo.
