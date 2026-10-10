# Resultados de los casos sembrados (semilla 11)

- Casos limpios: 200; falsas alarmas: 0 (0.0 %).
- Casos con defecto: 875 (750 detectables, 50 parcialmente detectables, 75 indetectables por diseño).
- **Omisiones silenciosas en defectos detectables: 0** (salieron como LISTO: 0).
- Indetectables por diseño que salieron como LISTO: 75 de 75.

| Id | Defecto | Paquete | Casos | Detectados | Tasa | Como LISTO | Recall de personas |
|---|---|---|---|---|---|---|---|
| T01 | NIT ausente | listas | 25 | 25 | 100 % | 0 | 100 % |
| T02 | Dígito de verificación incorrecto | listas | 25 | 25 | 100 % | 0 | 100 % |
| T03 | NIT con un dígito cambiado (parcial) | listas | 25 | 24 | 96 % | 1 | 100 % |
| T04 | NIT con dos dígitos contiguos transpuestos (parcial) | listas | 25 | 25 | 100 % | 0 | 100 % |
| T05 | Razón social o nombre ausente | listas | 25 | 25 | 100 % | 0 | 100 % |
| T06 | NIT leído con baja confianza | erp | 25 | 25 | 100 % | 0 | 100 % |
| P01 | Representante sin número de identificación | listas | 25 | 25 | 100 % | 0 | 74 % |
| P02 | Representante sin nombre | listas | 25 | 25 | 100 % | 0 | 100 % |
| P03 | Cédula de un representante con un dígito distinto entre el RUT y la cámara | listas | 25 | 25 | 100 % | 0 | 100 % |
| P04 | Cédula de un representante con dos dígitos transpuestos entre el RUT y la cámara | listas | 25 | 25 | 100 % | 0 | 100 % |
| P05 | Mismo número de cédula pero nombre distinto entre el RUT y la cámara | listas | 25 | 25 | 100 % | 0 | 100 % |
| P06 | Representante omitido por el RUT, presente en la cámara (hay otros) | listas | 25 | 25 | 100 % | 0 | 100 % |
| P07 | Representante omitido por la cámara, presente en el RUT (hay otros) | listas | 25 | 25 | 100 % | 0 | 100 % |
| P08 | Único representante omitido por el RUT (la hoja 3 sale vacía) | listas | 25 | 25 | 100 % | 0 | 100 % |
| P09 | Único representante omitido por la cámara (la tabla sale vacía) | listas | 25 | 25 | 100 % | 0 | 100 % |
| P10 | Representante omitido en las dos fuentes (no detectable por diseño) | listas | 25 | 0 | 0 % | 25 | 78 % |
| P11 | Socio omitido por el RUT (las participaciones no suman 100 %) | listas | 25 | 25 | 100 % | 0 | 79 % |
| P12 | Socio con NIT cuyo dígito de verificación está mal | listas | 25 | 25 | 100 % | 0 | 80 % |
| P13 | Cédula de un socio con un dígito cambiado (una sola fuente, sin dígito de verificación) (no detectable por diseño) | listas | 25 | 0 | 0 % | 25 | 77 % |
| P14 | Tipo de documento no válido para un representante (tarjeta de identidad) | listas | 25 | 25 | 100 % | 0 | 100 % |
| P15 | Representante leído con baja confianza | listas | 25 | 25 | 100 % | 0 | 100 % |
| P16 | Tabla de representantes de la cámara ilegible | listas | 25 | 25 | 100 % | 0 | 100 % |
| P17 | RUT con solo la primera página | listas | 25 | 25 | 100 % | 0 | 100 % |
| P18 | Participaciones que suman más de 100 % | listas | 25 | 25 | 100 % | 0 | 100 % |
| P19 | Lista larga (10 representantes) con uno omitido por el RUT | listas | 25 | 25 | 100 % | 0 | 100 % |
| E01 | Pago por transferencia sin certificación bancaria | erp | 25 | 25 | 100 % | 0 | 100 % |
| E02 | Correo electrónico ausente | erp | 25 | 25 | 100 % | 0 | 100 % |
| E03 | Número de cuenta leído con baja confianza | erp | 25 | 25 | 100 % | 0 | 100 % |
| E04 | Régimen ordinario y régimen simple a la vez (05 y 47) | erp | 25 | 25 | 100 % | 0 | 100 % |
| E05 | Persona jurídica con el código 49 (no responsable de IVA) | erp | 25 | 25 | 100 % | 0 | 100 % |
| E06 | Persona jurídica sin el código 42 (obligado a llevar contabilidad) | erp | 25 | 25 | 100 % | 0 | 100 % |
| E07 | Titular de la cuenta distinto del tercero | erp | 25 | 25 | 100 % | 0 | 100 % |
| E08 | Identificación del titular de la cuenta distinta del NIT del tercero | erp | 25 | 25 | 100 % | 0 | 100 % |
| E09 | Número de cuenta con un dígito cambiado (una sola fuente) (no detectable por diseño) | erp | 25 | 0 | 0 % | 25 | 100 % |
| E10 | Medio de pago sin registrar | erp | 25 | 25 | 100 % | 0 | 100 % |
