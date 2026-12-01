# Detección de las causales de rechazo con casos sintéticos sembrados (Tabla G10)

Semilla 11; 25 casos por causal, cada uno un trámite de persona jurídica en el flujo de gestión interna, pasado por el flujo real del prototipo congelado. Un caso cuenta como detectado si alguna carga no deja pasar a la fase siguiente. Ningún dato es real.

Versión del código: etiqueta `evaluacion-congelada`.

| Causal | Casos sembrados | Casos por casilla | Detectados | Recall | Documento en que se detuvo |
|---|---|---|---|---|---|
| Trámite limpio (control) | 25 | — | 0 | 0 % | — |
| Documento vencido | 25 | Certificación bancaria: 9; Certificado de cámara: 8; RUT: 8 | 25 | 100 % | Certificación bancaria: 9; Certificado de cámara: 8; RUT: 8 |
| Documento en blanco o de otro proveedor | 25 | Certificación bancaria: 8; Certificado de cámara: 8; RUT: 9 | 25 | 100 % | Certificación bancaria: 8; Certificado de cámara: 8; RUT: 9 |
| Archivo protegido con clave | 25 | Certificación bancaria: 8; Certificado de cámara: 9; RUT: 8 | 25 | 100 % | Certificación bancaria: 8; Certificado de cámara: 9; RUT: 8 |
| Documento de otro tipo | 25 | Certificación bancaria: 9; Certificado de cámara: 8; RUT: 8 | 18 | 72 % | Certificación bancaria: 2; Certificado de cámara: 8; RUT: 8 |
| NIT distinto entre documentos | 25 | Certificado de cámara: 25 | 25 | 100 % | Certificado de cámara: 25 |
| Listado incompleto de representantes | 50 | — | 50 | 100 % | Paquetes de salida |

## Notas

- El control son trámites limpios: un caso detectado ahí es una falsa alarma.
- «Listado incompleto de representantes» no se detecta al cargar: lo detectan los paquetes de salida al cruzar las fuentes. Su fila viene de docs/resultados_sembrados/casos_sembrados_semilla11.json (defectos P06 y P07, Apéndice K).
- La frecuencia de cada causal en la operación necesita el registro de rechazos de la organización, que no se recibió.
- El archivo protegido con clave usa la seguridad estándar de PDF (RC4 de 40 bits): es la que el prototipo distingue de un archivo dañado.
