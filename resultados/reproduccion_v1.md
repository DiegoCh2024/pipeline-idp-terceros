# Reproducción con la versión 1 de resultados calculados antes de congelarla

Versión: `evaluacion-congelada` (60406eb), la de la medición de tiempos. Corridas deterministas con datos sintéticos; no son mediciones nuevas.

- Tabla K1 (casos sembrados, semilla 11): los agregados reproducidos con la versión 1 coinciden exactamente con los registrados el 9 de octubre (`docs/resultados_sembrados/casos_sembrados_semilla11.json`).
- Tablas M1 y M2 (puntaje, semilla 41), con la versión 1:

  - Personas jurídicas limpias, pago por transferencia: {'n': 30, 'minimo': 94.8, 'mediana': 94.8, 'maximo': 94.8, 'ge_95': 0, 'ge_92': 30}
  - Personas naturales limpias, pago por transferencia: {'n': 30, 'minimo': 84.6, 'mediana': 85.3, 'maximo': 87.6, 'ge_95': 0, 'ge_92': 0}
  - Personas jurídicas limpias, pago por tarjeta_credito: {'n': 30, 'minimo': 95.3, 'mediana': 95.3, 'maximo': 95.3, 'ge_95': 30, 'ge_92': 30}
  - Personas naturales limpias, pago por tarjeta_credito: {'n': 30, 'minimo': 95.2, 'mediana': 95.2, 'maximo': 95.2, 'ge_95': 30, 'ge_92': 30}
  - NIT distinto en la cámara (el flujo lo rechaza al cargar): {'mediana': 94.8, 'aprobarian_solos': 30, 'de': 30}
  - razón social distinta en la cámara: {'mediana': 90.5, 'aprobarian_solos': 0, 'de': 30}
  - titular de la cuenta distinto: {'mediana': 88.35, 'aprobarian_solos': 0, 'de': 30}
  - número de cuenta equivocado (misma confianza): {'mediana': 94.8, 'aprobarian_solos': 30, 'de': 30}
  - cédulas de representantes equivocadas en el RUT: {'mediana': 94.8, 'aprobarian_solos': 30, 'de': 30}
  - socios omitidos en el RUT: {'mediana': 94.8, 'aprobarian_solos': 30, 'de': 30}
