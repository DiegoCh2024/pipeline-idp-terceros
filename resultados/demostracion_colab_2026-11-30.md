# Demostración de punta a punta en Google Colab (30 de noviembre de 2026)

Registro de una corrida de demostración del prototipo en su interfaz, en Google Colab, con un trámite sintético del kit de la
medición. **No es una medición**: no se cronometró, no participó ningún gestor y no se compara con nada; muestra lo que hace el
prototipo con un trámite completo y deja el registro que el criterio de viabilidad no tenía (corre de punta a punta en Colab).

- Código: el cuaderno de la etiqueta `evaluacion-congelada` (versión 1, la de la medición), según el autor, que hizo la corrida.
- Trámite: MED-050 del kit `sinteticos_kit_medicion_2026-11-08`, persona jurídica sintética, canal del gestor, pago por
  transferencia. Documentos: RUT completo (tres hojas), certificado de existencia y representación legal y certificación bancaria.
- Fuente: las capturas de pantalla y el texto de la salida que tomó el autor durante la corrida (archivo «Fuente.docx», que no se
  versiona). Las capturas limpias (sin el enlace temporal de la interfaz ni la barra de tareas, y con términos neutros en lugar de
  los nombres que la interfaz da a los canales y al área administrativa) están en el repositorio privado del informe
  (`informe/figuras/demostracion/`), con el programa que las limpia (`informe/herramientas/capturas_110.py`).

## Lo que muestra

| Paso | Resultado |
|---|---|
| Registro del trámite | NIT nuevo: el trámite se crea como creación, en el canal del gestor |
| RUT | Leído («Fuente: OK, 3 hojas»); campos con su categoría y su confianza |
| Certificado de existencia y representación legal | El NIT del certificado coincide con el del RUT |
| Medio de pago | Transferencia: la certificación bancaria es obligatoria |
| Certificación bancaria | Leída; el número de cuenta, campo de alto riesgo, con confianza 0,65 |
| Cierre | Declaraciones del gestor y autorización de tratamiento de datos (Ley 1581 de 2012) |
| Paquete para listas restrictivas | Listo, sin alertas |
| Paquete para el ERP | Listo con alertas: campo crítico con confianza baja (el número de cuenta) |
| Puntaje de extracción | 94,8, con un umbral de 92 |
| Decisión | Revisión humana: el puntaje alcanza el umbral, pero el paquete para el ERP no permite la aprobación automática |

La decisión es la que la regla congelada produce con estos documentos (Apéndice H de la tesis): con pago por transferencia, el
número de cuenta se lee con una confianza fija de 0,65, menor que 0,8, y el trámite va a revisión humana.
