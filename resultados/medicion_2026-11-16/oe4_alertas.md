# Alerta de confianza baja en los campos de alto riesgo (Tabla G7)

Umbral de la alerta: confianza menor que 0,8 (config/parametros.yaml).

| Campo de alto riesgo | Casos | Errores | Errores señalados (%) | Enviados a revisión (%) | Errores que pasan sin revisión |
|---|---|---|---|---|---|
| NIT con dígito de verificación | 80 | 0 | — | 0 % | 0 |
| Número de cuenta | 60 | 0 | — | 100 % | 0 |
| Identificación y nombre del titular | 60 | 0 | — | 0 % | 0 |
| Representantes legales | 142 | 0 | — | 0 % | 0 |

## Notas

- La identificación y el nombre del titular no tienen alerta de confianza: los compara con el RUT otra regla de los paquetes, que esta tabla no mide.
- Un representante que el prototipo no leyó cuenta como error sin alerta de confianza (no hay lectura que señalar).
- Este informe no trae valores ni códigos de documento.
