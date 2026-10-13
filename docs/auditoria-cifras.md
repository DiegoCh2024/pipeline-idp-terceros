# Auditoría de cifras de documentos y trámites

Generado con `python scripts/auditar_cifras.py`. Lista cada cifra tal como aparece hoy, sin corregirla: la referencia correcta es `docs/inventario.yaml` (M2 y D4 del plan de cierre de brechas). Solo se copia la frase corta que contiene la cifra.

## Resumen por categoría

| Categoría | Valores distintos | Apariciones | ¿Revisar? |
|---|---|---|---|
| RUT | 3, 5, 6, 9, 11 | 13 | sí |
| bancos | 2, 4, 5, 16, 31 | 9 | sí |
| certificación bancaria | 2, 3, 6 | 6 | sí |
| certificado de cámara | 2, 5, 6, 7, 8, 9, 14 | 9 | sí |
| documentos | 2, 3, 4, 6, 8, 9, 30 | 32 | sí |
| muestras | 3 | 13 | no |
| trámites | 5, 6, 8, 15, 2230 | 11 | sí |

Una categoría con varios valores no es necesariamente un error: la ficha es una bitácora y cada cifra era cierta el día que se escribió. Lo que cuenta es que el informe y el README usen el valor del inventario.

## Detalle

### RUT

| Valor | Archivo | Ubicación | Frase |
|---|---|---|---|
| 3 | `ficha-definicion-proyecto-idp.md` | 31 | 3 RUT escaneados reales |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 0, línea 21 | 3 RUT escaneados |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 5, línea 8 | 3 RUT de muestra |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 17, línea 4 | 3 RUT escaneados reales |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 17, línea 39 | 3 RUT escaneados reales |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 18, línea 4 | 3 RUT escaneados reales |
| 5 | `ficha-definicion-proyecto-idp.md` | 190 | 5 RUT jurídicos reales |
| 5 | `ficha-definicion-proyecto-idp.md` | 386 | 5 RUT reales de |
| 5 | `Modulo2_Extraccion_RUT.ipynb` | celda 111, línea 6 | 5 RUT reales de |
| 6 | `Modulo2_Extraccion_RUT.ipynb` | celda 0, línea 21 | 6 RUT reales |
| 9 | `ficha-definicion-proyecto-idp.md` | 205 | 9 RUT jurídicos reales |
| 9 | `ficha-definicion-proyecto-idp.md` | 223 | 9 RUT |
| 11 | `ficha-definicion-proyecto-idp.md` | 176 | 11 RUT reales ya |

### bancos

| Valor | Archivo | Ubicación | Frase |
|---|---|---|---|
| 2 | `Modulo2_Extraccion_RUT.ipynb` | celda 44, línea 3 | 2 bancos nuevos que |
| 4 | `Modulo2_Extraccion_RUT.ipynb` | celda 44, línea 3 | 4 bancos distintos |
| 5 | `ficha-definicion-proyecto-idp.md` | 1408 | 5 bancos distintos |
| 5 | `Modulo2_Extraccion_RUT.ipynb` | celda 48, línea 2 | 5 bancos reales de |
| 16 | `ficha-definicion-proyecto-idp.md` | 505 | 16 bancos encontrados en |
| 16 | `ficha-definicion-proyecto-idp.md` | 506 | 16 bancos oficiales restantes |
| 16 | `Modulo2_Extraccion_RUT.ipynb` | celda 53, línea 4 | 16 bancos colombianos conocidos |
| 31 | `ficha-definicion-proyecto-idp.md` | 504 | 31 bancos con licencia |
| 31 | `Modulo2_Extraccion_RUT.ipynb` | celda 46, línea 11 | 31 bancos con licencia |

### certificación bancaria

| Valor | Archivo | Ubicación | Frase |
|---|---|---|---|
| 2 | `ficha-definicion-proyecto-idp.md` | 545 | dos certificaciones reales |
| 2 | `ficha-definicion-proyecto-idp.md` | 955 | 2 certificaciones bancarias |
| 3 | `ficha-definicion-proyecto-idp.md` | 111 | 3 certificaciones bancarias |
| 3 | `ficha-definicion-proyecto-idp.md` | 1153 | 3 certificaciones reales |
| 3 | `ficha-definicion-proyecto-idp.md` | 1557 | 3 certificaciones |
| 6 | `Modulo2_Extraccion_RUT.ipynb` | celda 44, línea 3 | 6 certificaciones bancarias reales |

### certificado de cámara

| Valor | Archivo | Ubicación | Frase |
|---|---|---|---|
| 2 | `ficha-definicion-proyecto-idp.md` | 45 | 2 certificados |
| 2 | `Modulo2_Extraccion_RUT.ipynb` | celda 27, línea 3 | 2 Certificados de Existencia |
| 5 | `Modulo2_Extraccion_RUT.ipynb` | celda 85, línea 9 | 5 Cámaras de Comercio reales |
| 6 | `ficha-definicion-proyecto-idp.md` | 537 | 6 certificados |
| 7 | `ficha-definicion-proyecto-idp.md` | 267 | 7 certificados reales |
| 8 | `Modulo2_Extraccion_RUT.ipynb` | celda 68, línea 5 | 8 certificados |
| 8 | `Modulo2_Extraccion_RUT.ipynb` | celda 74, línea 3 | 8 certificados reales |
| 9 | `ficha-definicion-proyecto-idp.md` | 1540 | 9 certificados |
| 14 | `ficha-definicion-proyecto-idp.md` | 1039 | 14 Certificado |

### documentos

| Valor | Archivo | Ubicación | Frase |
|---|---|---|---|
| 2 | `Modulo2_Extraccion_RUT.ipynb` | celda 17, línea 14 | 2 documentos utilizables de |
| 2 | `Modulo2_Extraccion_RUT.ipynb` | celda 18, línea 22 | 2 documentos utilizables |
| 2 | `Modulo2_Extraccion_RUT.ipynb` | celda 43, línea 3 | 2 documentos reales de |
| 2 | `Modulo2_Extraccion_RUT.ipynb` | celda 43, línea 6 | 2 documentos reales de |
| 2 | `Modulo2_Extraccion_RUT.ipynb` | celda 43, línea 8 | 2 documentos |
| 2 | `Modulo2_Extraccion_RUT.ipynb` | celda 47, línea 3 | 2 documentos reales donde |
| 2 | `Modulo2_Extraccion_RUT.ipynb` | celda 111, línea 6 | dos documentos |
| 3 | `ficha-definicion-proyecto-idp.md` | 93 | 3 documentos reales |
| 3 | `ficha-definicion-proyecto-idp.md` | 106 | 3 documentos reales |
| 3 | `ficha-definicion-proyecto-idp.md` | 570 | 3 documentos nativos ya |
| 3 | `ficha-definicion-proyecto-idp.md` | 1136 | 3 documentos reales |
| 3 | `ficha-definicion-proyecto-idp.md` | 1182 | 3 documentos de prueba |
| 3 | `ficha-definicion-proyecto-idp.md` | 1202 | tres documentos fuente |
| 3 | `ficha-definicion-proyecto-idp.md` | 1403 | 3 documentos completos |
| 3 | `ficha-definicion-proyecto-idp.md` | 1409 | 3 documentos |
| 3 | `ficha-definicion-proyecto-idp.md` | 1419 | 3 documentos simultáneamente vigentes |
| 3 | `ficha-definicion-proyecto-idp.md` | 1559 | 3 documentos simultáneamente vigentes |
| 3 | `docs/protocolo-prueba-real.md` | 14 | tres documentos |
| 3 | `docs/protocolo-prueba-real.md` | 40 | tres documentos compartan los |
| 3 | `docs/pruebas-con-documentos-sinteticos.md` | 153 | tres documentos |
| 3 | `docs/pruebas-con-documentos-sinteticos.md` | 169 | tres documentos compartan los |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 26, línea 13 | 3 documentos |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 46, línea 58 | 3 documentos no |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 60, línea 298 | 3 documentos |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 85, línea 18 | 3 documentos coincidiendo entre |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 132, línea 3 | 3 documentos reales |
| 4 | `ficha-definicion-proyecto-idp.md` | 594 | 4 documentos nativos ya |
| 6 | `ficha-definicion-proyecto-idp.md` | 122 | 6 documentos reales conocidos |
| 6 | `Modulo2_Extraccion_RUT.ipynb` | celda 26, línea 22 | 6 documentos nativos |
| 8 | `ficha-definicion-proyecto-idp.md` | 131 | 8 documentos reales |
| 9 | `ficha-definicion-proyecto-idp.md` | 108 | 9 documentos reales |
| 30 | `ficha-definicion-proyecto-idp.md` | 673 | 30 documentos y cronometrar |

### muestras

| Valor | Archivo | Ubicación | Frase |
|---|---|---|---|
| 3 | `ficha-definicion-proyecto-idp.md` | 94 | 3 muestras |
| 3 | `ficha-definicion-proyecto-idp.md` | 102 | 3 muestras reales |
| 3 | `ficha-definicion-proyecto-idp.md` | 1158 | 3 muestras reales la |
| 3 | `ficha-definicion-proyecto-idp.md` | 1169 | 3 muestras reales de |
| 3 | `ficha-definicion-proyecto-idp.md` | 1178 | 3 muestras escaneadas de |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 0, línea 16 | 3 muestras escaneadas de |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 5, línea 12 | 3 muestras |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 26, línea 7 | 3 muestras escaneadas de |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 46, línea 56 | 3 muestras reales |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 53, línea 3 | 3 muestras escaneadas la |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 53, línea 3 | 3 muestras nativas |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 53, línea 5 | 3 muestras escaneadas salieron |
| 3 | `Modulo2_Extraccion_RUT.ipynb` | celda 132, línea 3 | 3 muestras reales |

### trámites

| Valor | Archivo | Ubicación | Frase |
|---|---|---|---|
| 5 | `ficha-definicion-proyecto-idp.md` | 277 | 5 trámites reales sin |
| 5 | `ficha-definicion-proyecto-idp.md` | 296 | 5 trámites reales llamando directamente |
| 5 | `Modulo2_Extraccion_RUT.ipynb` | celda 85, línea 3 | 5 trámites reales completos |
| 6 | `ficha-definicion-proyecto-idp.md` | 1489 | 6 trámites completos |
| 8 | `ficha-definicion-proyecto-idp.md` | 259 | 8 trámites completos disponibles |
| 8 | `ficha-definicion-proyecto-idp.md` | 1413 | 8 trámites completos o 12 |
| 15 | `ficha-definicion-proyecto-idp.md` | 673 | 15 trámites |
| 15 | `docs/diagnostico-proceso-vinculacion.md` | 417 | 15 trámites se reportan mediana |
| 15 | `docs/diagnostico-proceso-vinculacion.md` | 495 | 15 trámites al cerrar el |
| 2230 | `ficha-definicion-proyecto-idp.md` | 607 | 2 230 trámites finalizados en 6 |
| 2230 | `ficha-definicion-proyecto-idp.md` | 840 | 2 230 trámites |

