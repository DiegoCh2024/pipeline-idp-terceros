# Casos sembrados (semilla 11): denominadores y caso no detectado

Verificación del resumen publicado en docs/resultados_sembrados/ y del conjunto reconstruido con el mismo generador. Sin NIT: solo residuos módulo 11 y dígitos de verificación.

## Denominadores

| Grupo | JSON | Esperado | Coincide |
|---|---|---|---|
| Casos limpios | 200 | 200 | sí |
| Defectos detectables | 750 | 750 | sí |
| Defectos detectables solo en parte | 50 | 50 | sí |
| Defectos no detectables por diseño | 75 | 75 | sí |

El conjunto reconstruido coincide caso a caso con el CSV publicado: sí.

## Defectos parciales (T03 y T04)

- Casos: 50; detectados: 49; con el dígito de verificación conservado: 1.
- Todos los detectados tienen un dígito distinto del original: sí.
- Ningún peso de la DIAN es múltiplo de 11: sí; ninguna diferencia de pesos contiguos lo es: sí. Un dígito cambiado o una transposición siempre cambian el residuo, así que el dígito solo se conserva si los residuos son 1 y 10.

| Caso | Defecto | Residuo original | Dígito original | Residuo alterado | Dígito alterado |
|---|---|---|---|---|---|
| SEM-00262 | T03 | 10 | 1 | 1 | 1 |

Los casos no detectados son el par de residuos 1 y 10: sí. Es un límite del control de la DIAN, no una falla de la implementación: cualquier alteración que lleve el residuo de 1 a 10, o de 10 a 1, conserva el dígito 1.
