# Ficha de Definición — Pipeline IDP para Gestión de Terceros (Demo)

**Proyecto:** Pipeline Analítico de Procesamiento Inteligente de Documentos e Integración ERP
**Autor:** Diego Armando Chacón Mora
**Naturaleza:** Prototipo demostrativo (demo académica) con componentes de compliance y ERP simulados

---

## Registro de cambios (Módulo 2 — construcción y pruebas)

Esta sección documenta las decisiones tomadas *durante* la construcción del Módulo 2 que modifican
o precisan lo definido más abajo. El resto del documento se dejó intacto; donde una decisión nueva
afecta a una sección específica, se referencia desde ahí también.

- **Alcance de actividad económica reducido (RUT, casillas 46-47 únicamente).** Se excluyó del
  pipeline la extracción de actividad secundaria, otras actividades, ocupación y número de
  establecimientos (casillas 48-52). El ERP solo recibe la actividad económica principal del
  tercero y su fecha de inicio. Ver nota en sección 2.1.1.
- **Catálogos de RUT actualizados contra fuente oficial DIAN.** Los catálogos de tipo de documento
  (casillas 25/100/111) y de responsabilidades/calidades/atributos (casilla 53) se reconstruyeron
  contra el *Instructivo de Calidad del Registro Único Tributario* (DIAN, IN-CAC-0237, versión 3),
  reemplazando la primera versión sembrada solo con los documentos de prueba disponibles. Ver
  catálogos completos en sección 2.1.1.
- **Reglas tributarias derivadas de la casilla 53, mapeadas para el ERP.** Cada código de
  responsabilidad se mapea explícitamente a una bandera de negocio (retención en la fuente, IVA,
  informante de exógena, régimen simple, facturación electrónica, informante de beneficiarios
  finales — RUB) que el ERP simulado puede consumir directamente. Ver sección 2.1.1.
- **Escenario "PDF escaneado" (Módulo 2.2) resuelto y probado.** Se implementó OCR para Hoja 1,
  con una compuerta de confianza a nivel de documento (no se extraen campos si la calidad de imagen
  es insuficiente) y validación cruzada del NIT contra el algoritmo oficial del dígito de
  verificación DIAN. Probado contra 3 RUT escaneados reales. Ver sección 2.2.
- **Escenario "archivo protegido con contraseña" (Módulo 2.2) resuelto.** Bloqueo inmediato del
  trámite, distinguido explícitamente de un archivo corrupto (no se confunden ambos casos). Ver
  sección 2.2.
- **Validación del NIT/DV mediante el algoritmo oficial DIAN.** Se incorporó el cálculo del dígito
  de verificación (Resolución DIAN vigente) como capa de validación cruzada, tanto para NIT
  extraídos por OCR como, potencialmente, por PDF nativo.
- **Anomalía de "fecha de generación futura" en `validar_vigencia_rut`.** Al probar el escenario
  OCR contra un lote nuevo de RUT reales, un RUT escaneado devolvió una fecha de generación con el
  año mal leído (posterior a la fecha actual), y la validación de vigencia lo marcaba como
  `vigente: True` por un cálculo de días negativo, en vez de señalarlo como sospechoso. Se corrigió
  para que una fecha futura se reporte como `vigente: None` con un motivo explícito de revisión
  manual, en vez de darse por vigente silenciosamente. No afectó los casos ya probados (0
  advertencias nuevas en PDF nativo ni en los otros 2 escenarios OCR).
- **Cámara de Comercio (PDF nativo, persona jurídica) construido y calibrado contra 2 certificados
  reales.** Dos hallazgos relevantes que ajustan el alcance de la sección 2.1.2 más abajo:
  1) **el listado de socios/accionistas con % de participación NO está disponible en el
     certificado para sociedades S.A.S.** — el libro de accionistas de una SAS es privado en
     Colombia; el certificado solo reporta capital agregado. El campo "Capital y socios: por cada
     socio" de 2.1.2 solo aplicaría a sociedades tipo Ltda. Esto es relevante para el cálculo de
     beneficiario final (GAFI/GAFILAT/SAGRILAFT): para una SAS ese dato no sale de la Cámara de
     Comercio.
  2) **Se agregó un campo nuevo no contemplado originalmente: "Situación de control y/o grupo
     empresarial"** (sociedad matriz + domicilio), tras encontrarlo en un certificado real que
     reporta una matriz extranjera — dato de alto valor para rastrear beneficiario final/control
     indirecto en compliance LA/FT. Ver catálogo completo de limitaciones (revisor fiscal con
     nombre truncado por tabla angosta, órdenes de autoridad competente aún sin calibrar, OCR de
     Cámara de Comercio pendiente de muestra real) en la sección 14.8 del notebook.
- **Tres reglas de negocio de Cámara de Comercio precisadas e implementadas como rechazo
  explícito, no solo observación:**
  1) **Vigencia (≤30 días desde expedición, política de la organización):** si el certificado está vencido, `extraer_camara_
     comercio` devuelve `estado: "RECHAZADO"` con el motivo exacto (días transcurridos vs. límite),
     en vez de dejarlo embebido solo como dato informativo — a diferencia del RUT, donde la
     vigencia queda embebida en el resultado para que el Módulo 1 decida, aquí el negocio pidió
     explícitamente que la extracción misma rechace.
  2) **Último año renovado — plazo real de renovación (31 de marzo), no solo "año en curso".**
     La renovación de Cámara de Comercio es anual con plazo máximo el último día calendario de
     marzo. Antes de esa fecha, una empresa con el año anterior como "último año renovado" sigue
     al día (su plazo de este año no ha vencido) — compararlo solo contra el año en curso habría
     rechazado incorrectamente a cualquier empresa consultada entre enero y marzo. `validar_
     ultimo_ano_renovado` ahora acepta año actual o año anterior mientras no haya pasado el 31 de
     marzo, y solo year actual después de esa fecha.
  3) **Cruce de NIT contra el RUT (primer recorte del Módulo 3): RUT y Cámara de Comercio no
     pueden ser de empresas distintas.** Se implementó `cruzar_rut_camara_comercio(resultado_rut,
     resultado_cc)`: si los NIT no coinciden, el trámite se rechaza (no es una simple discrepancia
     para revisión). Para persona natural, donde la Cámara de Comercio es opcional (ficha 1.1), el
     cruce se omite sin bloquear el trámite si no se aportó el documento.
- **Módulo 1 (Portal de carga) construido como prototipo interactivo — sección 16 del notebook**
  (sección 15 es Certificación bancaria, insertada después como prerrequisito de esta — ver
  entrada siguiente). Se implementó con Gradio embebido en el mismo Colab (sin `share=True`, para
  no desplegar un sitio público — ver ficha, sección 7), cubriendo el flujo completo del alcance
  MVP (0.1): módulo administrativo (con la regla de duplicidad de NIT), invitación por correo **simulada** (se
  muestra el contenido, no se envía nada real), consentimiento (Fase 1), carga de RUT (Fase 2),
  carga condicional de Cámara de Comercio con cruce de NIT (Fase 3), selección de medio de pago
  (Fase 4), certificación bancaria condicional (Fase 5), y cierre con payload consolidado para ERP
  y Compliance (Fase 6). Probado de punta a punta contra documentos reales (persona jurídica con CC
  + transferencia; persona natural sin CC + pago con tarjeta; rechazo cuando el RUT y la Cámara de
  Comercio son de empresas distintas), usando el cliente API de Gradio para automatizar la carga
  real de archivos. Limitaciones explícitas: el "ERP simulado" de este prototipo es un diccionario
  en memoria (no el Módulo 5 real, se pierde al reiniciar el runtime); panel de administración
  (1.6), guardado temporal (1.5) y ciclo de corrección (1.7) no están implementados — cubre el
  camino feliz completo, no esas variantes.
- **Certificación bancaria construida y calibrada contra 3 documentos reales (sección 15 del
  notebook), cerrando la última pieza documental pendiente del Módulo 2.** Las 3 muestras
  disponibles son escaneadas (Bancolombia persona jurídica y natural, Itaú persona jurídica) — el
  camino OCR quedó calibrado; el nativo reutiliza los mismos patrones sin confirmar todavía contra
  una muestra real. Hallazgo relevante para el cruce con el RUT: **el número de identificación del
  titular viene con o sin el dígito de verificación según el banco** (Bancolombia sin DV, Itaú
  concatenado con el DV) — el cruce de la interfaz Gradio (Fase 5) se ajustó para aceptar ambas
  variantes, tras detectar que la comparación ingenua rechazaba por error el caso real de Itaú. El
  número de cuenta quedó documentado como el campo más frágil de todo el Módulo 2: se perdió en el
  OCR en 2 de las 3 muestras reales, y al no existir un dígito de verificación público para
  números de cuenta (a diferencia del NIT), no hay forma de construir una capa de validación
  cruzada — el pipeline reporta "no encontrado" en vez de inventar un valor. El prototipo
  interactivo del Módulo 1 se actualizó para usar esta extracción real en la Fase 5, reemplazando
  el placeholder anterior, y se volvió a probar de punta a punta contra los 3 documentos reales
  (uno rechazado correctamente por vigencia vencida, dos aceptados).
- **Certificación bancaria generalizada tras un segundo lote de 9 documentos reales (3 terceros
  nuevos, con RUT/Cámara de Comercio/certificación bancaria de cada uno).** Confirmó exactamente
  la preocupación planteada por el autor: distintos bancos colombianos usan estructuras de
  redacción muy distintas. De las 3 certificaciones bancarias nuevas (las 3 nativas, primera vez
  con PDF nativo de este documento), 2 eran de bancos nunca vistos — **Banco de Bogotá** y
  **Davivienda** — y ambas rompían por completo el diseño original (calibrado solo contra
  Bancolombia/Itaú): verbos distintos ("a solicitud del interesado informa que", "hacemos constar
  que"), tipo de identificación escrito completo ("Cédula de ciudadanía" en vez de "CC"), formatos
  de fecha nuevos (numérico "26/08/2026"; texto extendido "el día 14 del mes de Septiembre del año
  2026"), y texto en MAYÚSCULA SOSTENIDA que el patrón de tipo/número de cuenta no reconocía por
  ser sensible a mayúsculas. Se rediseñaron los tres extractores (nombre/identificación, fecha,
  producto) para generalizar en vez de enumerar casos: la identificación ahora se busca en
  cualquier parte del documento con una lista abierta de conectores para recortar el nombre, la
  fecha prueba 3 formatos en orden, y todo el bloque de tipo/número de cuenta quedó
  case-insensitive. Probado contra los 6 documentos reales conocidos (3 anteriores + 3 nuevos) sin
  regresiones — incluso mejoró un caso previo (Bancolombia OCR que antes perdía el tipo de cuenta
  por el mismo problema de mayúsculas). Cruce de NIT/DV contra el RUT validado en los 3 terceros
  nuevos. Hallazgo adicional fuera de alcance de certificación bancaria: un cargo de junta
  directiva partido en 3 líneas físicas en una Cámara de Comercio ("Primer"/"Suplente Del"/
  "Gerente") no lo resuelve el separador de 2 líneas existente — se degrada de forma segura
  (queda documentado en la sección 15.5 del notebook, no se intentó arreglar por ser un solo caso
  observado).
- **Regla nueva: solo proveedores nacionales (Colombia) — documentos de otros países se rechazan.**
  Probado contra 8 documentos reales, 2 deliberadamente de otro país (certificado de residencia
  tributaria y libreta bancaria de una empresa surcoreana) más un DNI español. Se implementó
  `detectar_pais_extranjero()` (catálogo best-effort de marcadores de país, ampliable) aplicado en
  los 3 orquestadores (RUT, Cámara de Comercio, certificación bancaria), más una verificación de
  que el documento efectivamente tenga estructura de RUT/Cámara de Comercio colombiana antes de
  intentar extraer campos — devuelven `estado: "PAIS_NO_SOPORTADO"` o `"DOCUMENTO_NO_VALIDO"` con
  mensaje explícito, en vez de `"OK"` con campos vacíos (hueco real encontrado: el certificado
  coreano pasaba silenciosamente como `estado: "OK"`). Se corrigió también un hueco en la interfaz
  Gradio: `cargar_rut` solo bloqueaba en `BLOQUEADO`/`ERROR`, así que estos dos estados nuevos —y
  `OCR_BAJA_CONFIANZA`, que tampoco estaba cubierto— dejaban avanzar el trámite a la fase
  siguiente sin haberse rechazado. **Hallazgo que obligó a ampliar la regla:** Empresa D (compañía de
  financiamiento vigilada por la Superintendencia Financiera, no por una Cámara de Comercio) es
  100% colombiana pero no decía "Cámara de Comercio" en su certificado de existencia — el chequeo
  de validez se amplió para aceptar también certificados emitidos por la Superintendencia
  Financiera/de Sociedades, evitando un falso rechazo. Ese formato queda con extracción de campos
  detallados vacía (matrícula, vigencia, representantes) porque solo hay 1 muestra real y no sigue
  la plantilla de Cámara de Comercio — el cruce de NIT contra el RUT sí funciona porque el patrón
  genérico "NIT: ..." coincidió por casualidad de formato.
- **Excepciones al registro ante Cámara de Comercio — declaración manual con revisión humana
  obligatoria (Módulo 1, sección 16 del notebook).** Confirmado con fuente oficial (Cámara de
  Comercio de Cali, "Excepciones del registro ante las Cámaras de Comercio") que hay 15+ tipos de
  entidad colombiana legítima sin Cámara de Comercio (instituciones educativas, iglesias,
  sindicatos, partidos políticos, entidades de salud, cajas de compensación, cabildos indígenas,
  entre otras), más la categoría ya confirmada con documento real (Empresa D, vigilada por
  Superintendencia Financiera). Como no hay muestras reales de la mayoría de estas categorías para
  calibrar detección automática, se implementó como declaración manual: en Fase 3, una persona
  jurídica puede seleccionar su categoría de exención (`CATEGORIAS_EXENCION_CC`, 16 opciones) y
  justificarla en texto libre, en vez de cargar el documento — pero la declaración **nunca se
  auto-aprueba**: `declarar_exencion_camara_comercio` marca el trámite con
  `revision_humana_obligatoria: true` en el payload final, visible tanto para ERP como para
  Compliance. Probado de punta a punta contra el caso real de la Empresa D.
- **Catálogos DIAN validados contra el instructivo oficial completo (IN-CAC-0237, versión 3, 270
  páginas) — el autor aportó el PDF real, no solo el resumen usado hasta ahora.** El catálogo de
  responsabilidades (casilla 53, 48 códigos) coincidió exactamente con el ya construido — sin
  cambios. Se encontró y corrigió una imprecisión real en el catálogo de tipo de documento
  (casillas 25/100/111): el instructivo marca los códigos **31 (NIT), 33, 43 y 61** como "NO está
  habilitado" para la casilla 25 (persona natural identificándose a sí misma) — antes solo se
  tenían 21/32/44/47 como no habilitados, ninguno de estos 4. Pero el mismo instructivo, en la
  tabla explícita de la casilla 100 (representante), SÍ lista esos 4 códigos como opciones
  válidas — y la casilla 111 (socios) también los admite ("en caso de haber elegido el NIT como
  tipo de identificación del socio..."). Antes las tres casillas se validaban contra un único
  catálogo compartido, lo cual era impreciso para estos 4 códigos en cualquiera de los dos
  sentidos. Se corrigió `validar_tipo_documento` para que el contexto (`"casilla_25"` vs.
  `"representante"`/sin contexto) determine cuáles códigos están habilitados — probado con casos
  sintéticos (código 31/61 rechazado en casilla 25, aceptado en casilla 100) y sin regresión
  contra los 11 RUT reales ya extraídos en esta sesión.
- **Cruce continuado contra el instructivo DIAN completo — dos hallazgos adicionales de alto valor
  en casillas que el parser ya tocaba pero no aprovechaba del todo.**
  1) **Casilla 89 (Estado actual) traducida contra un catálogo de 114 códigos** (IN-CAC-0237,
     sección 65, páginas 187-225), extraído programáticamente del instructivo para evitar errores
     de transcripción manual. Hallazgo importante: esta casilla NO es un simple activo/inactivo —
     es un historial de eventos regulatorios (liquidación, transformación societaria, cambio de
     régimen NIIF, ingreso a un grupo del Régimen Simple, zona franca, etc.) que pueden coexistir.
     Antes solo se reportaba el código crudo del último ítem; ahora cada ítem trae su descripción
     traducida. Se agregó `CODIGOS_ESTADO_RIESGO_DISOLUCION` — un subconjunto deliberadamente
     angosto (7,8,9,10,13,16,19,39,51: liquidación/disolución/toma de posesión de la empresa
     misma) que dispara una advertencia explícita, distinto de otros códigos que también dicen
     "cancelación" pero son eventos administrativos puntuales sobre un atributo (ej. 114
     "Cancelación por cambio de género"), no sobre la existencia de la empresa — evita falsos
     positivos de riesgo. Probado contra los 5 RUT jurídicos reales de la sesión: ningún falso
     positivo.
  2) **El RUT trae su propia versión de "situación de control" — casilla 97 (Nombre de la matriz o
     controlante), independiente de la que ya se extraía de Cámara de Comercio.** Confirmado
     contra el documento real de la Empresa E: **ambas fuentes coinciden exactamente** en la misma matriz
     extranjera (matriz de la Empresa E, domiciliada en Panamá) — un cruce cara a compliance/beneficiario final que antes no
     existía. Las casillas 93 (código de vinculación), 94 (nombre del grupo) y 95-96 (NIT/DV de la
     matriz) quedan sin extraer: en el documento real con dato poblado, esas etiquetas se imprimen
     entrelazadas por columnas angostas del PDF — solo la 97 se pudo aislar con confianza; el resto
     queda documentado como limitación pendiente de más muestras.
  **Cobertura del instructivo tras esta ronda:** casillas 2/4/5/6/12/24/25/26/28-45/46-52/53/80-90/
  93-97/98-107/111-118 ya validadas o corregidas. **Sin revisar todavía:** casilla 54 (catálogo
  CIIU — miles de códigos, fuera de alcance práctico).
- **Casillas 62-70 (Naturaleza/Formas asociativas y clasificaciones especiales de entidad) revisadas
  contra el instructivo — decisión: NO automatizar su extracción, con evidencia concreta, no solo
  criterio.** Se extrajo el texto crudo de hoja 2 de 9 RUT jurídicos reales para probar la
  viabilidad. Hallazgos:
  1) El PDF de la DIAN imprime esta sección como una grilla densa de casillas de verificación
     (62 a 70) donde el orden de extracción de texto de `pdfplumber` entrelaza el dígito real de la
     casilla 63 con el ruido del encabezado de la casilla 64 siguiente ("64. Entidades o institutos
     de derecho público...", cuyo primer carácter también es un dígito: "6"). Se confirmó con un RUT
     de persona natural (casilla 63 vacía, sin forma societaria aplicable) que ese ruido por sí solo
     se leería como código **"6" — "Sociedad de hecho"**, un falso positivo real, no hipotético.
     Distinguirlo del dato verdadero exigiría extraer por coordenadas (x/y de cada carácter) en vez
     de texto lineal, un cambio de técnica que no está justificado por el valor que aporta este dato
     (ver punto 2).
  2) La forma societaria que reportaría la casilla 63 (S.A.S., S.A., Ltda., etc.) **ya es legible
     directamente en la razón social** que el parser extrae de la casilla 35 (ej. "EMPRESA C
     SAS", "EMPRESA D S.A. COMPAÑÍA DE FINANCIAMIENTO") — verificado contra los 9
     RUT reales, sin una sola discrepancia entre el sufijo de la razón social y lo que decodifiqué
     manualmente de la casilla 63 para validar el catálogo. No hay información nueva que justifique
     el riesgo del punto 1.
  3) Las casillas 64-70 (entidad pública, fondos, cooperativas, sociedades extranjeras, sin
     personería jurídica, otras organizaciones, beneficio) no tienen valor en ninguno de los 9 RUT
     reales disponibles — todos son S.A.S./S.A. estándar — así que no hay datos reales contra los
     que calibrar una extracción, y aplicaría el mismo riesgo de grilla del punto 1.
  **Casillas 71-79 (notaría, constitución, registro mercantil) — revisadas, decisión: tampoco
  automatizar.** A diferencia de 62-70, esta sección sí se extrae limpia (sin entrelazado) del PDF,
  pero es enteramente redundante: `fecha_matricula` (Cámara de Comercio) ya cubre el dato
  equivalente a la casilla 76, y Cámara de Comercio es obligatoria para toda persona jurídica por
  regla de negocio — no hay ganancia neta en duplicar la extracción desde el RUT.
  **Casillas 170-173 (identificación tributaria otorgada en el exterior)** — ninguno de los RUT
  reales disponibles tiene esta sección poblada (aplica solo a establecimientos permanentes de
  sociedades extranjeras en Colombia, un caso raro); queda como límite conocido sin evidencia para
  calibrar, no como pendiente activo.
  **Con esto, la revisión práctica del instructivo completo queda cerrada** — la única sección
  fuera de alcance de forma permanente es la casilla 54 (catálogo CIIU).
- **Infraestructura del proyecto: control de versiones y pruebas automatizadas.** El proyecto pasó
  de ser solo un notebook a un repositorio git con `src/idp_terceros/` (espejo importable de las
  celdas del notebook, regenerado con `scripts/build_src_from_notebook.py` — el notebook sigue
  siendo la fuente de verdad, pensado para correr en Colab sin clonar el repo) y `tests/` (24
  pruebas Pytest sobre catálogos, validaciones y reglas de negocio, con datos sintéticos, nunca
  documentos reales de proveedores). Se agregó `README.md` con la estructura del proyecto y cómo
  correr todo. Commit inicial hecho; ver [README.md](README.md) para el detalle.
- **Terminología de medio de pago precisada: "tarjeta de crédito", no "tarjeta débito o crédito"**
  (decisión explícita del autor) — actualizado en la ficha (sección 1, Fase 4) y en la
  interfaz Gradio (sección 23). Las reglas de obligatoriedad de Cámara de Comercio (opcional
  para persona natural, obligatoria para jurídica) y de certificación bancaria (obligatoria solo
  con transferencia) ya estaban implementadas desde antes; se confirmaron contra esta instrucción
  sin necesitar cambios.
- **Módulo 3 (Consolidación y cruce entre documentos) construido — sección 17 del notebook.**
  Implementa las reglas no bloqueantes de la ficha (sección 3): comparación difusa de razón
  social (RUT vs Cámara de Comercio, con `rapidfuzz` — Levenshtein normalizado sobre texto
  normalizado, para que "S.A.S." y "SAS" no cuenten como discrepancia), comparación exacta de
  código CIIU, comparación del titular de la certificación bancaria contra la razón social **o**
  cualquier representante legal (toma el mejor candidato), y la consolidación deduplicada de
  representantes legales (RUT hoja 3 + Cámara de Comercio, por número de identificación primero,
  por similitud de nombre como respaldo) — cualquier persona presente en un solo documento queda
  señalada explícitamente, tal como pide la ficha.
  - **Hallazgo real al validar contra los 8 trámites completos disponibles (RUT+CC+CB):** el
    cruce detectó automáticamente un certificado bancario defectuoso — Bancolombia emitió el
    documento con el placeholder de plantilla **"APRECIADO USUARIO"** en el lugar del nombre del
    titular (no es un error de nuestra extracción; el texto crudo del PDF literalmente dice eso).
    El Módulo 3 lo marcó correctamente como discrepancia para revisión humana en vez de aceptarlo
    o fallar silenciosamente — validación en vivo de que el diseño funciona ante un documento
    fuente genuinamente malo, no solo ante datos sintéticos.
  - **Decisión documentada, no implementada: detección de litigios/embargos de Cámara de
    Comercio.** Se revisaron los 7 certificados reales disponibles (ver inventario, sección 7.1)
    buscando esa sección; ninguno la tiene
    poblada, y las coincidencias de palabras como "litigio" vienen de cláusulas estándar de poder
    del representante legal, no de anotaciones reales — un detector por palabras clave
    produciría falsos positivos confirmados con estos mismos documentos. Queda como limitación
    documentada (sección 17.6 del notebook) hasta tener una muestra real con esa sección poblada.
  - **Limitación estructural:** los socios/accionistas solo tienen al RUT como fuente — ningún
    certificado de Cámara de Comercio real del proyecto incluye tabla de accionistas para
    sociedades S.A.S. (vive en el libro interno de la empresa, no es de registro público).
  - 18 pruebas Pytest nuevas (`tests/test_modulo3.py`), todas con datos sintéticos. Regresión
    completa del notebook (27 celdas ejecutables, todas OK) y prueba contra 5 trámites reales sin
    errores.
- **Módulo 4 (Score de confiabilidad y enrutamiento) construido — sección 18 del notebook.**
  Implementa las dos dimensiones independientes de la ficha (sección 4): `calcular_score_extraccion`
  (confianza OCR ponderada por categoría A/B + completitud documental + score de cruce del
  Módulo 3, con penalización por campos ajustados a mano) y `evaluar_compliance_simulado`
  (bandera de riesgo aparte, nunca promediada con el score) — `decidir_enrutamiento` aplica la
  regla de la ficha: coincidencia de compliance → siempre revisión humana; si no, score ≥95% →
  aprobación automática, si no → revisión humana.
  - **Ajuste hecho durante la construcción, no en el diseño original:** la primera versión de
    `completitud_documental` restaba la ausencia de Cámara de Comercio con el mismo peso sin
    importar el tipo de persona. Al probarlo con datos sintéticos se detectó que esto
    dejaría a **toda persona natural que correctamente no aporta Cámara de Comercio (el caso más
    común, ficha 1.1) con completitud capada a la mitad para siempre**, aunque no hizo nada mal —
    un efecto no intencional del primer diseño, no algo que pidiera la ficha. Se corrigió dándole
    un peso distinto según si el documento es obligatorio (jurídica, peso 2) u opcional (natural,
    peso 0.5) — sigue bajando la completitud si falta (como pide la ficha), pero ya no castiga
    igual una ausencia esperada que una ausencia real.
  - **Corrección importante sobre cómo se había descrito esta validación.** Una ronda anterior
    probó los 5 trámites reales llamando directamente a `cruzar_documentos`/`evaluar_modulo4`
    (prueba de componente, saltándose el portal) y concluyó "los 5 fueron a revisión humana con
    score 62-69%". Al construir la matriz de cobertura (sección 7.2) se corrió el flujo real
    completo del portal (`cargar_rut` → `cargar_camara_comercio` → `cargar_certificacion_bancaria`
    → `cerrar_tramite`) sobre los mismos 5, y la conclusión correcta es otra: **ninguno de los 5
    llega siquiera a que el Módulo 4 calcule un score** — los 5 quedan bloqueados antes, en la
    carga de un documento:
    - `901.***.**56` → bloqueado en el RUT (vencido, 861 días).
    - `900.***.**97` y `900.***.**44` → bloqueados en Cámara de Comercio (vencida).
    - `902.***.**27` → bloqueado en Cámara de Comercio (escaneada, sin OCR calibrado).
    - `830.***.**77` → su RUT y su Cámara de Comercio sí están vigentes, pero queda bloqueado en la
      certificación bancaria (vencida).
    La prueba anterior (probar Módulo 3/4 en aislamiento, pasando por alto el portal) sigue siendo
    válida como prueba de componente y se mantiene en el notebook, pero debe leerse como eso — no
    como lo que produciría el flujo real de punta a punta, que es más estricto.
  - Explícitamente pendiente de calibrar (documentado en el notebook, sección 18.5): los pesos
    de la fórmula, la penalización por ajuste manual y el umbral de aprobación automática son
    valores iniciales razonables, no un ajuste estadístico — la ficha ya marca esto como
    "más confiable definirlos después de correr las primeras extracciones que fijarlos a priori".
  - **Caso de referencia agregado (sección 18.6 del notebook) — responde a la observación de que
    ningún trámite real alcanzó nunca la aprobación automática.** Dado que ningún trámite real
    llega siquiera al Módulo 4 (punto anterior), la pregunta de si el umbral de 95% es alcanzable
    en la práctica solo se puede responder por construcción. Se armó un trámite completo con
    datos sintéticos realistas (ninguna empresa real) — RUT y Cámara de Comercio vigentes, sin
    discrepancias entre documentos, sin campos ajustados a mano — y se corrió por el mismo
    pipeline real (`cruzar_documentos` + `evaluar_modulo4`, no un atajo): alcanzó **96.8%** y
    enrutó a `aprobacion_automatica`. El umbral **sí es alcanzable por construcción**; que ningún
    caso real lo haya alcanzado todavía es consecuencia de qué documentos reales hay disponibles
    hoy (ver inventario y matriz de cobertura, secciones 7.1 y 7.2), no del diseño del umbral.
  - **Dos huecos reales encontrados al construir la matriz de cobertura (no relacionados con el
    umbral, pero descubiertos en el mismo ejercicio):** el camino OCR de `extraer_rut` (RUT
    escaneado) calculaba la vigencia pero nunca la usaba para rechazar — confirmado con un
    documento real vencido 106 días que pasaba como `OK_OCR` en vez de `RECHAZADO`. Peor aún, la
    defensa en profundidad de `cerrar_tramite` (agregada en la ronda anterior) solo miraba el
    campo `estado`, así que este caso se le escapaba igual y el trámite se podía cerrar completo.
    Corregido en ambos lugares: `extraer_rut_ocr` ahora aplica la misma regla bloqueante que el
    camino nativo, y `_documentos_no_aptos_para_envio` ahora revisa la vigencia directamente,
    no solo el campo `estado` — para que un futuro extractor que olvide fijar `RECHAZADO`
    correctamente no vuelva a abrir el mismo hueco en silencio.
  - 18 pruebas Pytest nuevas (`tests/test_modulo4.py`, 60/60 en total). Regresión completa del
    notebook (31 celdas ejecutables, todas OK).
- **Módulo 5 (ERP simulado y trazabilidad) construido — sección 19 del notebook.** Usa SQLite
  (stdlib, sin dependencias nuevas) con dos tablas: `terceros` (el maestro) y `auditoria` (el log
  de trazabilidad, indexado por código de trámite y versión). `calcular_delta` es el mismo motor
  reutilizado para los dos propósitos que pide la ficha (sección 5): comparar una actualización
  de tercero contra el maestro existente (`registrar_en_erp`), y comparar versiones sucesivas de
  un mismo trámite en su ciclo de corrección (`registrar_correccion_tramite`, que no toca el
  maestro porque el trámite aún no está aprobado). `procesar_decision_modulo4` conecta
  directamente con la salida del Módulo 4: aprobación automática escribe en el ERP con su
  trazabilidad completa; revisión humana no toca el maestro todavía.
  - **Regla de negocio de la ficha implementada literalmente (sección 2, casilla 53):** un cambio
    en `banderas_tributarias` (responsabilidades DIAN) se marca con `impacto: "alto"` en la
    auditoría, distinto de un cambio menor como una dirección — probado tanto con datos
    sintéticos como con un RUT real (el registro completo del tercero, incluyendo el desglose de
    responsabilidades tributarias, se escribió correctamente en el ERP simulado y quedó
    trazado campo por campo).
  - 13 pruebas Pytest nuevas (`tests/test_modulo5.py`, 73/73 en total, cada una con su propia
    base de datos SQLite en memoria para no interferir entre sí). Regresión completa del
    notebook (38 celdas ejecutables, todas OK).
  - **Pendiente documentado (sección 19.8 del notebook):** todavía no existe el flujo de
    aprobación manual — cuando el Módulo 4 decide revisión humana, este módulo solo deja
    constancia de que no se escribió nada; falta la pieza donde un revisor humano aprueba o
    corrige el trámite y entonces sí se llama a `registrar_en_erp`.
- **Módulo 6 (Repositorio documental) construido — sección 20 del notebook.** Dos decisiones de
  diseño confirmadas con el autor antes de construirlo (ficha, sección 6, "Preguntas por
  resolver"): el repositorio se simula como **carpetas locales** (no un gestor documental
  externo), y **no se implementa ninguna política de retención documental** — queda como nota de
  diseño pendiente de definir con el director/asesor, sin bloquear la construcción.
  - `validar_formato_documento` (ficha 6.1): rechaza cualquier formato distinto a PDF con mensaje
    claro, antes de llegar al Módulo 2.
  - `guardar_documento`/`siguiente_version_documento` (ficha 6.2/6.3): nomenclatura fija
    `{NIT}_{TIPO}_v{n}.pdf` dentro de `/repositorio/{NIT}/{codigo_tramite}/`, calculando la
    siguiente versión a partir de lo que ya existe en disco (no de un contador en memoria que se
    perdería al reiniciar) — nunca sobrescribe una versión anterior, tal como exige la ficha para
    no romper la trazabilidad frente a auditoría.
  - 11 pruebas Pytest nuevas (`tests/test_modulo6.py`, 84/84 en total, cada una con su propio
    directorio temporal de `pytest`). Regresión completa del notebook (41 celdas ejecutables,
    todas OK).
  - ~~Pendiente: las celdas de carga interactiva no llamaban a `guardar_documento`~~ — **resuelto**,
    ver la entrada de "Conectar `guardar_documento`" más abajo.
- **Flujo de revisión manual, tipificación y mejora continua construido (extensión del Módulo 1,
  sección 21 del notebook) — decisión explícita del autor tras completar los Módulos 3-6.**
  El pedido: poder visualizar documentos y datos para decidir si un trámite es apto o debe
  devolverse al proveedor, que un documento vencido no permita ni siquiera enviar el formulario,
  que los motivos de devolución se puedan tipificar, y que la recurrencia de esos motivos se
  pueda medir para identificar mejoras al pipeline (ejemplo del autor: un teléfono con 7
  dígitos en vez de 10 sugiere que falta el indicativo de ciudad).
  - **Dos huecos reales expuestos por esta instrucción, corregidos antes de construir lo nuevo:**
    1) El RUT no bloqueaba el envío cuando estaba vencido (`extraer_rut`, Módulo 2) — a
       diferencia de Cámara de Comercio y certificación bancaria, que sí lo hacían. Corregido con
       el mismo patrón (`estado: "RECHAZADO"`). Confirmado contra los 5 RUT reales de la sesión:
       **2 de ellos llevaban más de 2 años vencidos** y antes pasaban silenciosamente.
    2) `cerrar_tramite` no verificaba nada de esto antes de enviar — el portal ya ocultaba la
       fase siguiente en la interfaz cuando un documento venía vencido, pero esas funciones son
       invocables directamente (ya se probó en esta sesión vía `gradio_client`), así que se
       agregó `_documentos_no_aptos_para_envio` como defensa en profundidad dentro de
       `cerrar_tramite`, sin excepción.
  - **`CATALOGO_TIPIFICACION_REVISION`**: catálogo cerrado (no texto libre) de motivos, para que
    sean medibles — incluye `TELEFONO_SIN_INDICATIVO`, detectado automáticamente por
    `detectar_telefono_sin_indicativo` (heurística: 7 dígitos sugiere indicativo faltante, no
    una regla oficial de numeración) y ofrecido como sugerencia al revisor, no como rechazo
    automático.
  - **`procesar_cierre_completo`**: hueco encontrado al construir esto — `cerrar_tramite` nunca
    llamaba a `cruzar_documentos` (Módulo 3) ni a `evaluar_modulo4` (Módulo 4); el prototipo
    terminaba en el payload sin decidir aprobación automática vs. revisión humana. Ahora sí cierra
    ese circuito, y conecta con `procesar_decision_modulo4` (Módulo 5) para escribir en el ERP
    cuando corresponde.
  - **Tabla `revision_manual`** (extiende la misma base SQLite del Módulo 5, no una aparte):
    `decidir_revision_manual` registra cada aprobación/devolución con sus tipificaciones;
    `contar_tipificaciones` agrega la recurrencia — la base del proceso de mejora continua que
    pidió el autor.
  - **Pestaña "Revisión manual" en la interfaz Gradio**: visualizar documentos originales (los
    PDF cargados, vía `gr.File`) y datos extraídos, tipificar con el catálogo, y decidir aprobar
    o devolver. Requirió **reubicar la celda de la interfaz Gradio al final del notebook**
    (antes iba justo después de la sección 16.3): la nueva pestaña necesita funciones de los
    Módulos 3, 4, 5 y 6, que se definen después de la sección 16 en este notebook — construir la
    interfaz antes de sus dependencias no era sostenible. Queda documentado con una nota en el
    notebook para quien lea de arriba hacia abajo.
  - 20 pruebas Pytest nuevas (`tests/test_modulo7.py`, 104/104 en total). Regresión completa del
    notebook (48 celdas ejecutables, todas OK, incluida la construcción del `gr.Blocks` con la
    pestaña nueva) y prueba de punta a punta con un RUT real: invitación → apertura → carga real
    → cierre → enrutamiento a revisión humana → carga en la pestaña de revisión → devolución
    tipificada → métrica de recurrencia — sin errores.
  - **Mejora hecha al propio proceso de desarrollo:** mover celdas rompió los índices que
    `scripts/build_src_from_notebook.py` usaba para generar `src/` (generó contenido equivocado
    en silencio la primera vez). Se corrigió el script para que cada celda se referencie por
    (índice, marcador de contenido esperado) y falle con un error explícito si no coinciden, en
    vez de fallar silenciosamente ante una futura reestructuración del notebook.
- **Conectar `guardar_documento` (Módulo 6) con la carga real del portal (Módulo 1) — hueco
  pendiente desde el Módulo 6.** `cargar_rut`, `cargar_camara_comercio` y
  `cargar_certificacion_bancaria` ahora archivan una copia del PDF original en
  `/repositorio/{NIT}/{codigo_tramite}/` justo después de extraer, usando el NIT ya identificado
  (del propio RUT para Cámara de Comercio y certificación bancaria, ya que se cargan después).
  **Se archiva incluso cuando el documento resulta rechazado** (ej. un RUT vencido) — auditoría
  también necesita poder verificar qué se intentó cargar y por qué se rechazó, no solo lo que
  quedó aceptado; solo se omite el archivo si ni siquiera se pudo identificar el NIT (no hay bajo
  qué carpeta guardarlo).
  - **Hallazgo al escribir las pruebas: `modulo1.py` nunca fue realmente importable de forma
    aislada.** `cargar_rut` y las demás funciones del portal usan `gr.update(...)` y llaman a
    `extraer_rut`/`extraer_camara_comercio`/`cruzar_rut_camara_comercio`/
    `extraer_certificacion_bancaria`, pero el módulo generado nunca importaba `gradio` ni esas
    funciones de los otros módulos — funcionaba en el notebook solo porque ahí todo comparte un
    mismo kernel (un solo espacio de nombres global), pero `from idp_terceros import modulo1` en
    un script o prueba aislada habría fallado con `NameError` en cuanto se llamara cualquiera de
    esas funciones. No se había detectado antes porque ninguna prueba las invocaba directamente.
    Corregido agregando esas importaciones a `scripts/build_src_from_notebook.py`.
  - Validado con un RUT real de punta a punta (no solo mocks): el archivo apareció exactamente en
    `repositorio/{NIT}/{codigo_tramite}/{NIT}_RUT_v1.pdf`, tal como define la convención de la
    ficha (sección 6.3).
  - 4 pruebas Pytest nuevas (`tests/test_modulo1.py`, 108/108 en total, con `monkeypatch` sobre
    los extractores y `guardar_documento` para probar la integración sin depender de un PDF
    real). Regresión completa del notebook sin errores.
- **Bug real de concurrencia encontrado al correr la demo de verdad en Google Colab (no se había
  visto en ninguna prueba local).** Al usar la pestaña "Revisión manual" (aprobar un trámite, y
  también al pedir las métricas de tipificación), Gradio lanzó
  `sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same
  thread`. Causa: Gradio ejecuta cada callback de botón en un hilo de trabajo distinto (vía
  `anyio.to_thread.run_sync`), pero el Módulo 5 guardaba una única conexión SQLite
  (`CONEXION_ERP_DEMO`) creada una sola vez en el hilo principal del notebook — y un objeto
  `sqlite3.Connection` no se puede reutilizar desde un hilo distinto al que lo creó. Esto nunca
  apareció en las pruebas de este proyecto porque todas llaman a las funciones directamente, sin
  pasar por el despachador de eventos real de Gradio.
  - **Corregido:** se reemplazó la conexión global única por `_conexion_erp_hilo()`, que abre una
    conexión SQLite nueva cada vez que un callback la necesita, en el hilo donde realmente se usa
    — abrir el archivo es barato y `conectar_erp()` ya es idempotente. Validado simulando el mismo
    patrón de Gradio (llamar la función desde un hilo de trabajo distinto al que la definió) antes
    de dar el fix por bueno.
  - Aplica a los 4 puntos donde el prototipo escribe en el ERP simulado desde la interfaz:
    `procesar_cierre_completo` (aprobación automática al cerrar el trámite), `accion_aprobar_revision_ui`,
    `accion_devolver_revision_ui`, y el botón de métricas de recurrencia.
- **Dos ajustes hechos al validar el trámite `900.***.**66` con el autor, confirmados con una
  captura de pantalla del documento real.**
  1. `completitud_documental` (Módulo 4) penalizaba un RUT real que no trae hoja 4 (sin
     socios/accionistas que declarar) como si le faltara un dato — el documento real solo tiene 3
     páginas, confirmado en su propio pie de página. Corregido usando `num_hojas` para decidir qué
     hojas son exigibles antes de penalizar: solo cuenta como "faltante" una hoja que el documento
     sí debería traer pero no se pudo parsear, no una que estructuralmente nunca existió. Sube el
     score del trámite de referencia de 91.0% a 93.5% — ver detalle en la sección 7.2.
  2. **Nomenclatura del repositorio documental (Módulo 6) en minúsculas, por preferencia explícita
     del autor** (`{NIT}_rut_v{n}.pdf`, `{NIT}_cc_v{n}.pdf`, `{NIT}_cb_v{n}.pdf`, antes en
     mayúsculas) — más legible para administrar la carpeta del repositorio junto a otros archivos.
  - 2 pruebas Pytest nuevas sobre la distinción de `completitud_documental` (123/123 en total,
    incluyendo las de `test_certificacion_bancaria.py` del hallazgo anterior). Regresión completa
    del notebook sin errores.
- **Hueco real de trazabilidad encontrado por el autor: el archivo quedaba bien nombrado en el
  repositorio, pero la referencia que el trámite guardaba seguía siendo el nombre temporal y
  arbitrario de Gradio, no la copia del repositorio.** `cargar_rut`/`cargar_camara_comercio`/
  `cargar_certificacion_bancaria` guardaban `tramite["rut_archivo_ruta"]` (y las equivalentes de
  CC/CB) con la ruta del archivo tal como lo subió Gradio (un nombre temporal que, además, puede
  no sobrevivir toda la sesión) **antes** de archivarlo — y el resultado de `guardar_documento`
  (que sí trae la ruta correcta y versionada del repositorio) se descartaba sin usar. En la
  práctica esto significaba que la pestaña de revisión manual (que usa esa ruta para mostrar el
  documento) y cualquier futura trazabilidad del ERP habrían terminado apuntando al archivo
  temporal, no al archivo permanente y bien nombrado del repositorio.
  - **Corregido en el momento de la carga, no después** (decisión explícita del autor): en
    cuanto `guardar_documento` archiva el documento con éxito, su ruta de retorno reemplaza la
    ruta temporal en el trámite. Si no se pudo archivar (ej. no se identificó el NIT), se
    mantiene la ruta temporal como respaldo en vez de perder la referencia al documento.
  - **Sobre conservar el histórico:** el diseño ya cumplía con esto desde el Módulo 6 —
    `guardar_documento`/`siguiente_version_documento` nunca sobrescriben una versión anterior,
    justamente para que un documento viejo siga disponible como evidencia de qué se validó en su
    momento (regla de negocio confirmada, no un cambio nuevo en esta ronda).
  - 3 pruebas Pytest nuevas que verifican explícitamente que la ruta final del trámite es la del
    repositorio y no la temporal (125/125 en total). Validado también contra un documento real de
    punta a punta (`900.***.**66`): la ruta queda en `repositorio/900.***.**66/.../900.***.**66_rut_v1.pdf`,
    y el archivo existe ahí.
- **Catálogo de bancos conocidos extendido con el registro oficial de la Superintendencia
  Financiera de Colombia.** El autor descargó el listado oficial "Entidades Vigiladas"
  (31 bancos con licencia activa al 01-10-2026) y lo aportó para ampliar `BANCOS_CONOCIDOS_
  PATRONES`, que hasta ahora solo cubría los 16 bancos encontrados en documentos de prueba. Se
  agregaron los 16 bancos oficiales restantes (Citibank, Banco de Occidente, Davibank, Ban100,
  Bancamía, Finandina, Coopcentral, Santander, Mundo Mujer, Mibanco, Serfinanza, JP Morgan, Lulo
  Bank, BTG Pactual, Banco Unión, Banco Contactar, Revolut) — sin documento real propio de
  prueba todavía, a diferencia de los 16 originales, y así quedó documentado en el comentario del
  código.
- **Bug real encontrado con una certificación de Banco Caja Social (NIT `900.***.**66`, mismo
  trámite real ya usado como caso de referencia): el campo "banco" quedaba en `None` con
  confianza 0, aunque "Banco Caja Social" SÍ está en el catálogo de patrones conocidos.** La causa
  no era el patrón, sino que el nombre del banco en este documento solo existe como **logo del
  membrete (una imagen)** y como texto rotado en el margen izquierdo — en ningún lugar del cuerpo
  de texto nativo del PDF se menciona el nombre del banco. Como el resto de la carta sí tiene
  suficiente texto nativo (≥200 caracteres: titular, cuenta, fecha de expedición), el documento
  nunca entraba al camino OCR, que es el único que "ve" la imagen del logo.
  - **Corregido con un segundo intento dirigido solo al campo "banco":** si la extracción nativa
    no logra identificar el banco, se renderiza la página y se corre OCR sobre ella exclusivamente
    para reintentar `_extraer_banco` (sin descartar el resto de los campos ya extraídos de forma
    nativa, más confiables). Si el OCR encuentra el banco, el campo queda con `fuente: "ocr_
    membrete"` y confianza reducida (0.6, igual que el resto de extracción vía OCR); si tampoco lo
    encuentra, se mantiene el comportamiento anterior (`None` con advertencia).
  - Verificado contra el PDF real (`CERTIFICACION BANCARIA.pdf`, Banco Caja Social) simulando la
    respuesta de OCR con el texto visible del logo ("Banco / Caja Social / Su banco amigo.") — no
    se pudo correr Tesseract real en este entorno local (no está instalado), así que la validación
    de punta a punta con OCR real queda pendiente de confirmar en Colab. Con la corrección, el
    campo "banco" del trámite real queda en `"BANCO CAJA SOCIAL"` y el score de extracción
    completo (RUT+CC+CB, medio de pago transferencia) sube a **94.2%** (antes 93.5% con datos
    parciales) — sigue sin cruzar el umbral de 95%, ver gap #8 en la sección 7.2.
  - 3 pruebas Pytest nuevas con `pdfplumber`/`pdf2image`/`pytesseract` simulados (128/128 en
    total): el banco se recupera vía OCR del membrete cuando el nativo no lo encuentra, el OCR del
    membrete no se dispara si el banco ya se identificó de forma nativa (evita trabajo
    innecesario), y el campo queda en `None` con su advertencia si ni el texto nativo ni el OCR
    del membrete logran identificar ningún banco conocido.
- **Verificación de identificación de banco contra los 6 certificados bancarios reales restantes
  del inventario (`902.***.**27`, `PN-2`, `900.***.**97`, nativos; `900.***.**44`, `PN-1`,
  `830.***.**77`, escaneados) — decisión explícita del autor: el ERP necesita saber a qué banco
  pertenece cada certificación.** Las 3 nativas se corrieron por el pipeline real: Bancolombia,
  Banco de Bogotá y Davivienda, los 3 identificados. Las 3 escaneadas no se pudieron correr de
  punta a punta en este entorno (sin Tesseract/Poppler instalados localmente), pero se identificó
  el banco a simple vista renderizando la página (2 Bancolombia, 1 Itaú) para confirmar que los
  patrones del catálogo los cubren una vez se corran por OCR en Colab.
  - **Bug real encontrado al revisar las 3 nativas: dos certificaciones reales de Bancolombia
    quedaban con el campo "banco" en valores distintos** (`"BANCOLOMBIA S.A."` vs. lo que devolvía
    el catálogo para otros documentos, `"BANCOLOMBIA"`), porque `_extraer_banco` probaba primero
    la plantilla explícita de Bancolombia ("{texto crudo} se permite informar...") y solo caía al
    catálogo (que sí normaliza a un nombre canónico) si esa plantilla no calzaba. Como el texto
    real siempre dice "Bancolombia S.A. se permite informar...", el campo quedaba con el sufijo
    "S.A." sin normalizar — exactamente el tipo de inconsistencia que el ERP no puede tener para
    un campo que se usa como identificador de banco.
  - **Corregido invirtiendo el orden:** ahora se prueba primero el catálogo de bancos conocidos
    (siempre devuelve el nombre canónico) y la plantilla de Bancolombia queda solo como respaldo
    para un banco que la use pero todavía no esté catalogado. No afecta a ningún banco ya
    calibrado — Itaú, por ejemplo, nunca usó esa plantilla y seguía resolviéndose por catálogo.
  - 1 prueba Pytest nueva de regresión (129/129 en total) que fija este caso exacto.
- **Bug real encontrado con un cuarto documento de Davivienda, aportado por el autor (NIT
  `900.***.**54`, nativo): el número de cuenta real de 16 dígitos quedaba truncado en silencio a
  15.** `_extraer_producto_bancario` exigía entre 6 y 15 dígitos contiguos después de "Corriente"/
  "Ahorros" (tope elegido para no confundir una fecha de apertura con el número de cuenta, pero
  sin ningún documento real que necesitara más de 15 dígitos al momento de fijarlo). El número
  real, `0771234509876543` (16 dígitos), quedaba como `077123450987654` — sin ningún error ni
  advertencia que lo señalara. Es un hallazgo más serio que "no encontrado": un número de cuenta
  incorrecto presentado con confianza 0.65 es un dato dañado que aparenta ser válido, justo el
  tipo de error que este proyecto busca evitar (ver principio de "degradación honesta").
  - **Corregido subiendo el tope a 20 dígitos** — cubre los formatos largos conocidos en
    Colombia sin perder la discriminación contra fechas, que ya la da el mínimo de 6 dígitos (una
    fecha como "2014/10/17" nunca produce un fragmento contiguo de 6 dígitos o más).
  - Verificado contra los otros 3 documentos nativos ya calibrados (`902.***.**27`, `PN-2`,
    `900.***.**97`): mismos números de cuenta que antes, sin regresión. 1 prueba Pytest nueva
    (130/130 en total) que fija este caso exacto.
- **Bug real encontrado con un sexto banco (BBVA, NIT `830.***.**60`, nativo) — el más serio de
  identidad hasta ahora: el titular extraído era el banco, no el cliente.** El membrete del
  documento imprime el NIT del propio BBVA ("BBVA COLOMBIA\nNIT 860.003.020-1") antes de llegar
  al cliente real, más abajo en el texto ("Que EMPRESA B SAS identificado(a) con
  número 830.***.**60..."). `_extraer_nombre_identificacion_cb` buscaba el patrón de
  identificación en **todo el documento sin ningún punto de anclaje**, así que encontraba primero
  el NIT del banco — el resultado completo quedaba `nombre_titular: "BBVA COLOMBIA"`,
  `numero_identificacion_titular: "860003020"` (el NIT del banco, no del cliente). Si esto hubiera
  llegado al ERP, habría registrado al banco como si fuera el tercero vinculado.
  - Segundo hallazgo del mismo documento: el cliente está identificado con la palabra genérica
    "**número**", sin decir "NIT" ni "CC" — tipo de identificación no contemplado hasta ahora.
  - **Corregido con dos cambios:**
    1. La búsqueda del tipo+número de identificación ahora empieza **a partir del último
       conector conocido** (`_CONECTORES_NOMBRE_CB`, con un conector nuevo agregado para la
       plantilla de BBVA, `"CERTIFICA Que"`), nunca desde el inicio absoluto del documento — así
       nunca vuelve a mirar el membrete, sin importar qué imprima ahí el banco.
    2. "Número" a secas se acepta ahora como tipo de identificación y se normaliza a NIT en
       `_normalizar_tipo_doc_cb` — en la única muestra real con esta redacción el titular es una
       persona jurídica (razón social con "SAS"), que en Colombia no puede tener cédula. Si en el
       futuro aparece una persona natural con esta misma redacción ambigua, quedaría mal
       calibrado para ese caso específico — documentado en el propio código.
  - Verificado contra los 4 documentos nativos ya calibrados (`902.***.**27`, `PN-2`,
    `900.***.**97`, `900.***.**54`) y la certificación de Banco Caja Social (vía el conector "que el
    (los) cliente(s)"): mismos resultados que antes, sin regresión. 2 pruebas Pytest nuevas
    (132/132 en total).
  - **Nota aparte, no relacionada con este bug:** al revisar el titular de `902.***.**27` se notó
    que el documento real dice literalmente "identificado(a) con NIT ... que APRECIADO USUARIO"
    en vez del nombre real del cliente — un defecto de la plantilla de generación del documento
    de prueba (un marcador de posición sin reemplazar), no un error de extracción: el sistema
    está leyendo exactamente lo que el PDF contiene.

- **Nuevo flujo en alcance: CANAL DE EXCEPCIÓN — decisión del autor a partir del
  diagnóstico del OE1. Diseño en la sección 1.8; implementado en el notebook (resultado abajo).** El
  diagnóstico (Diagnostico_OE1_terceros_anonimizado.xlsx) mostró que el canal de excepción es el flujo de mayor
  volumen (2 230 trámites finalizados en 6 meses, 67 % de la muestra) y concentran cerca del 70 % de la
  carga estimada de transcripción (86 a 98 h/mes, con 14 a 16 min por formulario según el analista).
  Diferencias clave frente al flujo de vinculación: la carga la hace el personal interno (no el
  proveedor por enlace), no hay certificación bancaria (pago con tarjeta débito, crédito o link de
  pago). Ambos escenarios conviven: el que diligencia el proveedor (vinculación) y el que diligencia
  el personal interno (canal de excepción) son complementarios. En ninguno se acepta un documento vencido.
  - **Resultado de la implementación (168 pruebas Pytest — 36 nuevas en `tests/test_flujo_exentos.py`,
    las 132 anteriores sin modificar —, regresión completa del notebook sin errores).** Sin celdas
    nuevas en el notebook (no cambió ningún índice del script de generación de `src/`):
    - **Configuración por flujo, en catálogos** (celda 58): `FLUJOS`, `POLITICA_VIGENCIA_POR_FLUJO`,
      `DOCUMENTOS_POR_FLUJO`, `MEDIOS_PAGO_POR_FLUJO` (el catálogo de vinculación queda intacto) y
      `CATALOGO_MEDIO_AUTORIZACION`. Un flujo nuevo es una entrada en cada diccionario, no código nuevo.
    - **Módulo administrativo y portal:** `generar_invitacion` recibe `flujo` y `solicitante` (opcionales, con el
      valor de vinculación por defecto); en el canal de excepción no hay correo, enlace ni vencimiento, y el
      portal salta el consentimiento del proveedor (`abrir_tramite_ui`). El RUT es obligatorio, la Cámara
      de Comercio solo para persona jurídica, y la certificación bancaria se rechaza si se intenta cargar.
    - **Política de vigencia por flujo** (`aplicar_politica_vigencia`, usada por los tres caminos de
      extracción: RUT nativo, RUT OCR y Cámara de Comercio): `RECHAZAR` conserva el comportamiento
      original; `REVISION_OBLIGATORIA` deja el estado en `OK`, marca `revision_humana_obligatoria` con la
      tipificación `DOC_VENCIDO` y **sigue extrayendo** las hojas 3 y 4 del RUT (antes el RUT vencido
      cortaba la extracción antes de leer representantes y socios — justo los datos que hoy se omiten).
      Los extractores solo reciben el parámetro cuando la política no es la de por defecto, así el
      flujo de vinculación los invoca exactamente igual que antes.
    - **Reglas que no se relajan:** PDF con contraseña, documento extranjero y NIT del RUT distinto al de
      la Cámara de Comercio siguen rechazando. `cerrar_tramite` ahora verifica también el NIT distinto
      (antes solo lo ocultaba la interfaz), lo que además endurece el flujo de vinculación como defensa
      en profundidad.
    - **Cierre:** `cerrar_tramite` valida los documentos exigibles del flujo y, en el canal de excepción, la
      declaración de autorización de datos (Ley 1581): declarada + medio del catálogo + texto si es
      "otro". Se guarda en `tramite["autorizacion_datos"]`, en el bloque nuevo `metadatos_tramite` del
      payload (aparte de los datos del tercero) y como fila `autorizacion_datos` en `auditoria` del
      Módulo 5, solo cuando el trámite la trae.
    - **Score y enrutamiento (Módulo 4):** `completitud_documental` usa la matriz del flujo (la Cámara de
      Comercio de una natural y la certificación bancaria no existen en el cálculo del canal de excepción);
      `decidir_enrutamiento` recibe los motivos de revisión obligatoria y nunca aprueba en automático
      aunque el score supere el 95 %.
    - **Medición para el OE4:** `t_primer_documento` (primera carga) y `t_decision_final` (aprobación
      automática o decisión del analista), con `duracion_tramite_segundos` y la duración incluida en los
      metadatos de trazabilidad.
    - **Interfaz Gradio:** selector de flujo en el módulo administrativo (el campo de correo se reemplaza por el
      solicitante interno), fases del portal ajustadas y declaración de autorización en el cierre.
      Verificado en el navegador hasta la apertura del trámite interno (llega directo a la carga del RUT,
      sin consentimiento), sin errores de consola ni de servidor.
    - **Decisiones del autor posteriores (3 de octubre de 2026):** (1) ningún documento vencido se
      acepta en ningún flujo, así que `POLITICA_VIGENCIA_POR_FLUJO` queda en `RECHAZAR` para gestión
      interna (la política `REVISION_OBLIGATORIA` sigue disponible por configuración y sus pruebas la
      activan a propósito: 170 pruebas en total); (2) el alcance sigue siendo solo proveedores
      nacionales — los internacionales quedan fuera; (3) la consulta a listas restrictivas sigue
      simulada; (4) vinculación y canal de excepción son dos escenarios complementarios que deben existir
      ambos.
    - **Anonimización de todo el repositorio (Ley 1581, decisión del autor):** además de enmascarar
      la ficha, el notebook, `src/` y las pruebas ya no contienen NIT, cédulas, números de cuenta ni
      razones sociales de terceros reales: se reemplazaron por datos sintéticos (NIT con el mismo
      dígito de verificación que los reales, para que las aserciones del algoritmo DIAN no cambien).
      Las 170 pruebas y la regresión del notebook pasan igual. El historial de git conserva las
      versiones anteriores; mientras el repositorio sea privado no es un problema, pero debe tenerse en
      cuenta antes de compartirlo con la asesora o el jurado. Declarado también el ajuste de alcance
      "solo proveedores nacionales" en el documento de Fase 1.
    - **Herramienta de evaluación del OE4 (`scripts/evaluar_oe4.py`, 8 pruebas nuevas, 178 en total):**
      plantilla de Excel para los campos verificados a mano y un script que calcula Precision, Recall,
      F1, CER y WER por campo, la captura de representantes y socios, los tiempos por trámite (con
      diferencia pareada) y la escala SUS, comparando prototipo y digitación manual contra el valor
      verificado. Plan de evaluación: la calidad del dato, el cumplimiento y la experiencia del analista
      y del proveedor son los criterios de valor (el proceso es obligatorio, no genera valor por sí
      mismo); los criterios de éxito se fijan antes de medir (F1 ≥ 90 %, SUS ≥ 68, detección total de
      vencidos y PDF con clave sembrados, registro idéntico en ambos flujos). Pendiente: reunir y
      verificar la muestra de 20 a 30 documentos y cronometrar 10 a 15 trámites.
    - **Decisión que conviene confirmar:** la exención de Cámara de Comercio declarada a mano ya estaba
      marcada como `revision_humana_obligatoria` pero el enrutamiento no la leía, así que podía ir a
      aprobación automática pese a la nota "nunca auto-aprobada". El mecanismo común de revisión
      obligatoria la cubre ahora también en vinculación (cambio de comportamiento acotado a ese caso).
      En canal de excepción la exención se acepta como alternativa a cargar la Cámara de Comercio.
    - **Pendiente:** (1) validar el flujo con documentos reales vencidos — las pruebas usan extractores
      simulados y la política se probó contra el extractor real de Cámara de Comercio con texto simulado;
      (2) recorrer en el navegador las fases posteriores a la carga del RUT (medio de pago y declaración
      de autorización), que dependen de subir un PDF y hoy solo están cubiertas por las pruebas de
      `abrir_tramite_ui`; (3) el OE4 solo guarda las marcas de tiempo — falta el cálculo agregado frente a
      la línea base de 14 a 16 minutos; (4) la pestaña de revisión manual no distingue visualmente un
      trámite del canal de excepción (sí sugiere la tipificación `DOC_VENCIDO`); (5) la descarga de la
      Cámara de Comercio desde el RUES sigue fuera del prototipo, por costo de licenciamiento.

---


## 0. Alcance general del demo

| Componente | Real o simulado | Justificación |
|---|---|---|
| Ingesta y extracción (OCR/NLP) | **Real** | Es el núcleo técnico a demostrar |
| Cruce/consolidación entre documentos | **Real** | Lógica propia, no depende de terceros |
| Consulta a compliance (SAGRILAFT/DIAN/OFAC/PEPs) | **Simulado** | Requiere licenciamiento comercial |
| Consulta a antecedentes de Policía | **Simulado** | Requiere autorización expresa por consulta y no ofrece API pública; uso de terceros está restringido por la entidad |
| Verificación de autenticidad por QR (RUT) / código de verificación (Cámara de Comercio) | **Simulado** (se lee/registra el código, no se consulta en vivo) | La consulta en vivo requiere conectividad a los portales de DIAN/CCB, fuera de alcance del demo |
| Score de confiabilidad | **Real** | Lógica propia, calculable con los datos disponibles |
| Integración ERP | **Simulado** (base de datos relacional que representa el maestro de terceros) | No se cuenta con acceso a un ERP real |
| Trazabilidad / auditoría | **Real** | Se implementa sobre la base de datos simulada |

Nota metodológica para el informe: aclarar explícitamente en el resumen ejecutivo y en la sección de recursos que compliance, antecedentes y ERP son simulados, y que la arquitectura queda diseñada para conectarse a fuentes reales cuando exista el licenciamiento/convenio correspondiente.

**Nota sobre SAGRILAFT:** aunque la consulta a listas restrictivas está simulada, la extracción de socios, accionistas y representantes legales (Módulo 2) sí es real y completa, porque es la información que la regulación SAGRILAFT exige identificar para la prevención de Lavado de Activos y Financiación del Terrorismo (LA/FT) — el demo demuestra que el pipeline captura correctamente ese insumo, aunque la validación final contra listas quede fuera de alcance por licenciamiento.

### 0.1 Alcance MVP vs. diseño extendido

Todo lo documentado en esta ficha es la arquitectura completa del proyecto — pero no todo se construye a fondo en los 4 meses. Se separa en dos niveles, para que el esfuerzo de construcción se concentre en lo que el comité va a evaluar técnicamente (extracción, cruce, score, métricas), y lo demás quede bien diseñado y defendible aunque no esté 100% codificado.

**Núcleo MVP — se construye, se prueba y se mide:**
- Módulo 1 (simplificado): formulario por fases funcional — consentimiento, carga de RUT, carga condicional de Cámara de Comercio, selección de medio de pago, carga condicional de certificación bancaria, cierre. Sin panel de administración avanzado (reenvío, eliminación, métricas de gestión) ni módulo administrativo con interfaz propia — puede simularse con un script o notebook que genere el "caso" de entrada.
- Módulo 1, flujo del canal de excepción (sección 1.8): carga interna de RUT (y Cámara de Comercio si es persona jurídica), con certificación bancaria solo si el medio de pago pactado es transferencia, con política de vigencia configurable por flujo.
- Módulo 2: extracción para RUT persona natural y jurídica, Cámara de Comercio y certificación bancaria, con 2-3 escenarios de robustez priorizados (PDF nativo vs. escaneado, y archivo protegido con contraseña) — los demás escenarios (documento borroso, incompleto, vencido, formato inesperado) quedan documentados como trabajo futuro, no obligatorios para el demo.
- Módulo 3: cruce y consolidación (NIT, razón social, representantes/socios)
- Módulo 4: score de extracción + bandera de compliance simulada + regla de enrutamiento
- Módulo 5: ERP simulado con tabla de terceros y tabla de auditoría básica (delta engine simple, sin necesidad de todo el esquema de versionamiento múltiple para el demo)
- Módulo 6: repositorio documental con la nomenclatura definida

**Diseño extendido — se documenta y se explica en el informe/sustentación, construcción opcional u simplificada:**
- Módulo administrativo con interfaz propia, panel de administración completo (listado, reenvío, eliminación con motivo, métricas de diligenciamiento)
- Ciclo de corrección con versionamiento completo (v1, v2...) — puede representarse en el demo como un estado simple ("pendiente" → "en corrección" → "aprobado"), sin implementar el guardado de múltiples archivos por versión
- Verificación en vivo de autenticidad (QR del RUT, código de la Cámara de Comercio)
- Cálculo automático del plazo de pago aplicable (Ley de Pago en Plazos Justos) a partir del tamaño empresarial — puede quedar solo como el dato extraído y disponible, sin la regla de cálculo implementada

### 0.2 Principios de escalabilidad (para que el MVP no bloquee lo extendido)

Aunque no todo se construya ahora, el diseño debe dejar la puerta abierta para agregar lo que quedó en "diseño extendido" sin rehacer lo ya construido:

- **Catálogos y umbrales fuera del código:** el catálogo de responsabilidades DIAN, los umbrales del score (hoy 92 %; 95 % hasta el 11 de octubre de 2026), y las vigencias por documento (90/30 días) deben vivir en una tabla o archivo de configuración, no como valores fijos dentro del código — así se ajustan sin tocar la lógica.
- **Esquema de base de datos preparado desde ya para versión y trazabilidad**, aunque el MVP no lo explote a fondo: incluir desde el inicio columnas como código de trámite, número de versión y timestamp en las tablas relevantes, aunque en el MVP casi siempre valgan "v1". Agregar esto después, sobre un esquema que no lo contempló, es mucho más costoso que incluirlo desde el diseño inicial.
- **Módulos con entradas/salidas bien definidas** (como ya están documentados en esta ficha), para que cada uno pueda ampliarse o reemplazarse — por ejemplo, sustituir la validación de compliance simulada por una real — sin afectar a los demás.

**Pendiente de definir con el director/asesor:** si el proyecto se demuestra únicamente en el entorno de desarrollo (Google Colab) o si se despliega además como un demo público con dominio propio. Esta decisión se toma más adelante; por ahora el diseño no depende de ella.

---

## 1. Módulo — Portal de carga (flujo por fases)

**Objetivo:** que el proveedor reciba un enlace confiable y avance por un formulario claro, fase por fase, cargando solo lo que le corresponde según su caso — sin digitar información que ya viene en sus documentos.

El diseño se divide en dos partes: lo que hace el **módulo administrativo** (interno, antes de que el proveedor vea nada) y lo que ve el **proveedor** (el formulario público por fases).

### 1.0 Módulo administrativo — registro inicial (previo al envío del enlace)

Un analista interno (o un proceso automático que dispare la necesidad de vinculación) diligencia los datos mínimos para generar la invitación:

- NIT/número de identificación del proveedor
- Tipo de persona: natural / jurídica
- Razón social o nombre (dato de referencia, se validará contra el RUT que el proveedor cargue)
- Tipo de relación: proveedor / acreedor / empleado
- Correo electrónico de destino (a donde llegará el enlace)

**Control de duplicidad (aplica aquí, no al final):** con el NIT ingresado, el sistema consulta el maestro de terceros (ERP simulado) antes de generar el enlace.
- Si el NIT **no existe** → se genera un enlace de trámite tipo "creación".
- Si el NIT **ya existe** → el sistema no permite generar un enlace de creación; automáticamente lo genera como "actualización" (o "modificación", según lo que el analista seleccione) y le informa al analista que el tercero ya está registrado.

Con esto, el enlace ya "sabe" desde antes de enviarse qué tipo de trámite es — el proveedor no tiene que indicarlo.

### 1.0.1 Correo de invitación

El correo es el primer punto de contacto y debe generar confianza desde el asunto, para que el proveedor no lo confunda con un intento de suplantación (phishing). Lineamientos de contenido:

- **Remitente identificable:** debe verse claramente como enviado por la empresa (no un remitente genérico o desconocido)
- **Asunto claro:** que indique explícitamente el tipo de proceso — ej. "Vinculación como proveedor — [Nombre Empresa]" / "Actualización de datos — [Nombre Empresa]"
- **Cuerpo del mensaje:** debe explicar en pocas líneas qué es, por qué lo recibe (la empresa inició un proceso de vinculación/actualización/modificación con él), qué va a necesitar (RUT, y según aplique Cámara de Comercio y certificación bancaria), y cuánto tiempo tiene para completarlo antes de que el enlace expire
- **Elementos de confianza:** datos de contacto verificables de la empresa para resolver dudas o confirmar la legitimidad del correo antes de hacer clic

**Vigencia del enlace:** 15 días desde su generación. Pasado ese plazo, el enlace deja de ser válido y el trámite queda marcado como expirado (visible en el panel de administración, ver 1.6), pudiendo reenviarse desde ahí si aún se necesita.

### 1.0.2 Código consecutivo del formulario

Cada formulario generado desde el módulo administrativo recibe un **código único consecutivo**, que lo identifica de principio a fin del trámite (desde el envío del correo hasta el registro final en el ERP simulado). Este código:
- Permite ubicar el caso en el panel de administración (1.6) sin depender del nombre o NIT del proveedor
- Queda como referencia en toda la trazabilidad del Módulo 5 (auditoría), así como en el ID de solicitud mencionado en la salida del Módulo 1
- Debe generarse en el momento en que el analista completa el registro inicial en el módulo administrativo (1.0), antes de enviar el correo de invitación

**Limitación de seguridad conocida (no resuelta, aceptable para el demo):** el código es
secuencial y legible (`TRM-000001`, `TRM-000002`...), no un token aleatorio e impredecible, y no
hay una verificación que invalide el enlace una vez el trámite ya se completó — ambas cosas
harían que el código se pudiera adivinar o reutilizar en un escenario de producción real.

### Fases del formulario (lo que ve el proveedor al abrir el enlace)

**Fase 1 — Consentimiento informado**
Lo primero que ve, antes de cualquier carga de documentos: el mensaje de política de tratamiento de datos personales (Ley 1581 de 2012), con aceptación expresa obligatoria para continuar. Queda registrado con marca de tiempo en la trazabilidad (Módulo 5). Sin aceptar, no se avanza a la Fase 2.

**Fase 2 — Carga del RUT**
Siempre obligatorio (natural o jurídica). Al extraerlo, el sistema valida tipo de persona (casilla 24) y vigencia (≤90 días, política de la organización). Si el tipo de persona no coincide con lo registrado en el módulo administrativo, se marca como discrepancia para revisión.

**Fase 3 — Carga de Cámara de Comercio (condicional)**
- Persona jurídica: obligatoria, se muestra siempre.
- Persona natural: se ofrece como opcional — el proveedor puede omitir este paso y avanzar directo a la Fase 4.

**Fase 4 — Selección de medio de pago**
El proveedor elige entre dos opciones:
- **Transferencia electrónica**
- **Pago con tarjeta de crédito** (precisado en construcción: no débito — ver registro de cambios)

**Fase 4a — Si elige transferencia:** al dar clic en "Siguiente", avanza a la Fase 5 y se le solicita cargar la certificación bancaria (obligatoria en este camino).

**Fase 4b — Si elige tarjeta:** no se solicita certificación bancaria. En su lugar, se muestra un mensaje aclarando que esta opción de pago será válida únicamente para pagos generados por link de pago o a través de portales de comercio autorizados, y que en caso de que ese medio no pueda completarse por alguna razón, deberá registrarse la certificación bancaria como respaldo. El formulario continúa sin ese documento, pero queda esta condición documentada en el registro del tercero.

**Fase 6 — Cierre del formulario**
Se solicitan los metadatos del trámite (no del tercero, ver clasificación 2.3): nombre y cargo de quien diligencia, y el checkbox de confirmación de veracidad de la información. Con esto se envía la solicitud completa a los Módulos 2-4 para su procesamiento.

### 1.5 Guardado temporal y continuidad del formulario

Resuelve el caso frecuente de que un documento esté correcto (ej. el RUT) pero otro esté vencido o falte (ej. la certificación bancaria), y el proveedor necesite tiempo para conseguirlo internamente antes de completar el trámite.

- En cada fase, el formulario ofrece un botón de **guardado temporal** que conserva lo ya cargado y validado, sin obligar a completar todo de una sola sesión.
- Al reabrir el mismo enlace, el proveedor retoma exactamente en la fase donde quedó, no desde el inicio.
- El guardado temporal no reinicia la vigencia de 15 días del enlace — si el proveedor se demora más de ese plazo en volver, el enlace ya estará expirado y deberá reenviarse desde el panel de administración (1.6).

### 1.6 Panel de administración (módulo administrativo — seguimiento)

Vista interna para que el equipo administrativo haga seguimiento a todos los formularios enviados, sin depender de revisar caso por caso manualmente.

**Debe permitir:**
- Ver el listado general de casos enviados, con su código consecutivo (1.0.2), proveedor, tipo de trámite, fase en la que se encuentra, y estado (pendiente / en progreso — guardado temporal / finalizado / expirado)
- **Eliminar** un formulario/trámite, exigiendo indicar un motivo, el cual queda registrado en el log de trazabilidad (Módulo 5) — nunca se borra silenciosamente
- **Reenviar** el enlace de invitación al mismo proveedor, para el caso en que indique que no lo recibió (genera un nuevo envío del correo, sin necesidad de crear un nuevo registro en el módulo administrativo si el trámite original sigue vigente)
- Consultar un indicador de **cuántos formularios han sido diligenciados y finalizados**, frente al total enviado — esta es la métrica base de eficiencia operativa del pipeline (se conecta con el indicador de reducción de tiempos del marco de evaluación del proyecto)

### 1.7 Control de versiones y ciclo de corrección/ajuste

En lugar de una ramificación paralela, la trazabilidad se maneja como **versiones sucesivas sobre un único código de trámite** (1.0.2) — un proveedor, un proceso, un código, para toda su vida útil.

- El **código consecutivo** identifica el trámite completo, sin importar cuántas correcciones tenga.
- Cada envío completo del formulario (Fase 6) genera una **versión** (v1, v2, v3...) bajo ese mismo código — no un formulario nuevo.
- El **reenvío del enlace** (1.6, por "no me llegó el correo") no genera versión nueva: sigue siendo la misma versión sin completar, solo se reenvía la invitación. Esto resuelve la pregunta que había quedado pendiente sobre el código consecutivo en reenvíos.
- Cuando la revisión humana (Módulo 4) determina que algo necesita ajuste, el sistema **no reabre todo el formulario** — solo reabre los campos o documentos puntuales devueltos, dejando intacto lo ya validado. El proveedor solo corrige lo que le señalaron.
- Al guardar la corrección se genera la siguiente versión (v2), y el **motor de deltas (Módulo 5)** compara automáticamente esa versión contra la anterior, generando la trazabilidad de qué cambió, sin necesidad de una estructura de datos aparte para esto.

**Estado del trámite bajo este esquema:** pendiente → en progreso (guardado temporal) → enviado (v1) → en corrección (devuelto por revisión humana) → enviado (v2) → ... → finalizado (aprobado y actualizado en el ERP simulado).

### 1.8 Flujo del canal de excepción

**Por qué entra al alcance.** Es el flujo de mayor impacto según el diagnóstico del OE1: 2 230 trámites
finalizados entre abril y octubre de 2026 (67 % de la muestra), 14 a 16 minutos de transcripción por
formulario según el analista, y presión concentrada en la última semana del mes (38,3 % de los trámites del canal de excepción
se inicia en los últimos 7 días, frente a 23 % esperado si fuera uniforme). Bajo esa presión hoy se
omite información, en especial representantes, suplentes y accionistas de personas jurídicas.

**Qué es.** Proveedores gestionados directamente por personal de la empresa, registrados para
legalizar pagos y permitir el cierre contable del mes. No reciben enlace de invitación: el solicitante
interno carga los documentos a nombre del proveedor.

**Documentos requeridos y medio de pago:**

| | Persona natural | Persona jurídica |
|---|---|---|
| RUT | Obligatorio | Obligatorio |
| Cámara de Comercio | No aplica | Obligatoria (si está vencida, el solicitante descarga una nueva del RUES; esa descarga tiene costo y queda fuera del prototipo) |
| Certificación bancaria | Obligatoria solo si se pacta transferencia | Obligatoria solo si se pacta transferencia |
| Medio de pago | Tarjeta débito, tarjeta crédito, link de pago o transferencia bancaria | Tarjeta débito, tarjeta crédito, link de pago o transferencia bancaria |

> Diferencia deliberada frente al flujo de vinculación: allí el medio de pago con tarjeta se precisó
> como "tarjeta de crédito" (ver registro de cambios); en el canal de excepción el autor indicó débito,
> crédito o link de pago. Son flujos distintos y cada uno conserva su propio catálogo de medios de pago.

> **Actualización (7 de octubre de 2026):** el medio de pago se define en la negociación con el proveedor
> y depende también del monto. Si se acepta transferencia, se exige certificación bancaria; con los
> demás medios no. La regla por monto **no está definida**, así que queda como parámetro configurable
> (`REGLA_PAGO_POR_MONTO`, valor `monto_minimo_transferencia`, `None` por defecto = sin regla por monto) y
> el trámite lleva un valor estimado de contratación opcional (`monto_estimado`). Cuando se defina la
> regla, se fija ese valor por flujo sin tocar la lógica.
> El umbral también puede expresarse en UVT (`monto_minimo_transferencia_uvt`), que se convierte con la UVT del
> año del trámite (2026: $52.374, Resolución 000238 de 2025 de la DIAN); un año sin UVT registrada falla en voz alta.

**Reglas que se mantienen iguales al flujo de vinculación:**
- Solo PDF; PDF protegido con contraseña se bloquea (no hay forma de leerlo).
- Solo documentos colombianos (`PAIS_NO_SOPORTADO` sigue aplicando).
- NIT del RUT distinto al de la Cámara de Comercio → rechazo (son dos empresas distintas).
- Extracción completa de representantes, suplentes y socios (RUT hojas 3 y 4 + Cámara de Comercio,
  consolidados en el Módulo 3): es justo la información que hoy se omite por urgencia.
- Bandera de compliance simulada (Módulo 4.2): un proveedor del canal de excepción sigue siendo una contraparte.

**Regla que cambia: política de vigencia por flujo (configurable, no fija en el código — principio 0.2).**

| Flujo | Documento vencido (RUT > 90 días, Cámara de Comercio > 30 días, según la política de la organización, o último año renovado atrasado) |
|---|---|
| Vinculación de proveedor | `RECHAZAR` (comportamiento actual, sin cambios) |
| Canal de excepción | `RECHAZAR` (decisión del autor, 3 de octubre de 2026): igual que vinculación |

> **Decisión del autor:** en ningún flujo se acepta un documento vencido, ya sea RUT, Cámara de
> Comercio o certificación bancaria. Si la Cámara de Comercio está vencida, el solicitante interno
> descarga una nueva del RUES (con costo, fuera del prototipo) y la vuelve a cargar. La política
> `REVISION_OBLIGATORIA` (se extraen los datos, el trámite avanza y nunca va a aprobación automática)
> sigue implementada como opción de configuración, pero ningún flujo la usa.

**Autorización de tratamiento de datos (Ley 1581 de 2012, art. 9).** En este flujo el proveedor no
pasa por la Fase 1 (consentimiento en el portal). El sistema no puede verificar la autorización, así
que en el cierre el solicitante interno debe declarar obligatoriamente que la autorización del titular
existe y por qué medio se obtuvo (contrato, orden de servicio, formato firmado u otro). Sin esa
declaración el trámite no se puede cerrar. Aplica sobre todo a personas naturales (1 566 de los 2 230
del canal de excepción del diagnóstico) y a los representantes y socios personas naturales de las jurídicas.

**Score y enrutamiento (Módulo 4).** La completitud documental solo exige lo que aplica al flujo
(persona natural: RUT; persona jurídica: RUT + Cámara de Comercio); la ausencia de certificación
bancaria no penaliza. La regla de aprobación automática (95 % cuando se escribió esto; desde el 11 de octubre de 2026, 92 %) se mantiene (con la política
actual no puede haber documentos vencidos en un trámite que llegue a este punto).

**Medición para el OE4.** Registrar en cada trámite de este flujo el tiempo desde la carga hasta la
decisión del analista, para compararlo contra la línea base declarada de 14 a 16 minutos por
formulario.

**Fuera del prototipo (diseño extendido):** descarga o consulta automática del certificado en el
RUES, por costo de licenciamiento.

### 1.1 Matriz de documentos requeridos por tipo de persona

Tabla de referencia usada por las Fases 2-5 para decidir qué es obligatorio y qué es opcional en cada caso (flujo de vinculación de proveedor; el flujo del canal de excepción tiene su propia matriz en la sección 1.8):

| Documento | Persona natural | Persona jurídica |
|---|---|---|
| RUT | **Obligatorio** (Fase 2) | **Obligatorio** (Fase 2) |
| Cámara de Comercio | **Opcional** (Fase 3) | **Obligatorio** (Fase 3), salvo entidades legalmente exentas del registro (ver nota abajo) |
| Certificación bancaria | Obligatoria solo si elige transferencia (Fase 5) | Obligatoria solo si elige transferencia (Fase 5); no aplica si paga con tarjeta por los canales autorizados |

**Nota (Módulo 2, construcción): excepciones al registro ante Cámara de Comercio.** No todas las
personas jurídicas colombianas tienen Cámara de Comercio — algunas se registran ante otra entidad
en su lugar (instituciones de educación superior, iglesias, entidades de seguridad social,
sindicatos, partidos políticos, entidades del sector salud, cajas de compensación, cabildos
indígenas, entre otras — ver catálogo completo en fuente oficial:
[CCC — Excepciones del registro ante las Cámaras de Comercio](https://www.ccc.org.co/sedevirtual/tramites-de-registros-publicos/registro-entidades-sin-animo-de-lucro/tramites/excepciones-del-registro-ante-las-camaras-de-comercio/)),
más las entidades vigiladas por la Superintendencia Financiera (bancos, compañías de
financiamiento), que tienen una exención distinta (Estatuto Orgánico del Sistema Financiero, no la
ley de ESAL) — confirmada con un documento real (Empresa D S.A. Compañía de Financiamiento, sección
14.8 del notebook, hallazgo 7). Como no hay documentos reales de la mayoría de estas categorías
para calibrar una validación automática, se implementó como **declaración manual del proveedor**
(categoría + justificación), nunca auto-aprobada: la Fase 3 permite omitir la Cámara de Comercio
declarando el motivo, pero el trámite queda marcado para **revisión humana obligatoria** — ver
Módulo 1 (Portal de carga, sección 16 del notebook), función `declarar_exencion_camara_comercio`.

**Reglas de vigencia por documento (validación bloqueante, no solo observación).** Los límites son una **política de la organización** propuesta en el diagnóstico y pendiente de confirmar con ella (M7 del plan de cierre de brechas); no provienen de una norma y viven en `config/parametros.yaml`.

| Documento | Vigencia máxima (política de la organización) |
|---|---|
| RUT (natural o jurídica) | 90 días desde la fecha de generación del documento |
| Cámara de Comercio (natural o jurídica, si se presenta) | 30 días desde su fecha de expedición |
| Certificación bancaria (natural o jurídica) | 30 días desde su fecha de expedición |

**Procesamiento (aplica en cada fase de carga):**
- Validar que el archivo cargado sea **formato PDF** (único formato aceptado, ver Módulo 6.1) y corresponda al tipo de documento esperado para esa fase (nombre, tipo MIME, primera lectura de contenido)
- Validar vigencia del documento contra la tabla anterior
- Enrutar cada documento al extractor correspondiente (Módulo 2)

**Salida esperada del módulo completo:**
- Paquete de documentos + metadatos del trámite, asociado a un ID de solicitud, listo para los Módulos 2-4

**Preguntas por resolver antes de construirlo:**
- ¿El demo simula el formulario por fases como una interfaz web real, o se puede representar como un flujo de pasos en línea de comandos/notebook para efectos del prototipo?
- ¿Un trámite puede incluir varios documentos del mismo tipo (ej. 2 certificaciones bancarias)?
- ¿Cuál es la vigencia máxima real que exige la empresa para la certificación bancaria?

---

## 2. Módulo — Extracción por tipo de documento (OCR/NLP)

**Objetivo:** extraer automáticamente los campos clave de cada documento oficial.

### 2.1 Campos objetivo por documento

#### 2.1.1 RUT — persona jurídica (estructura validada contra documento real)

El RUT de persona jurídica tiene hasta 6 hojas, cada una con su propio bloque de información. No todas aportan al formulario de terceros con el mismo peso — se separan por prioridad:

**Hoja 1-2 — Identificación, Ubicación y Clasificación (prioridad alta, siempre se extraen):**
- NIT (casilla 5) y dígito de verificación (casilla 6)
- Tipo de contribuyente: natural / jurídica (casilla 24)
- Razón social (casilla 35), nombre comercial y sigla (casillas 36-37)
- Dirección principal, país, departamento, ciudad (casillas 38-41)
- Correo electrónico y teléfonos (casillas 42-45)
- Actividad económica principal y secundaria, con código CIIU (casillas 46-49)
- Número de establecimientos (casilla 52)
- Responsabilidades, Calidades y Atributos: lista de códigos (casilla 53) — ver catálogo abajo
- Vigencia de la empresa: fecha desde/hasta (casillas 80-81)
- Composición del capital: % nacional / extranjero (casillas 82-87)
- Estado actual (casilla 89) y fecha de cambio de estado (casilla 90) — traducido contra el
  catálogo oficial de 114 códigos (IN-CAC-0237); ver "Precisión" abajo
- Vinculación económica: nombre de la matriz o controlante (casilla 97), si aplica — ver
  "Precisión" abajo

  > **Precisión (Módulo 2, construcción):** la casilla 89 no es un simple activo/inactivo, es un
  > historial de eventos regulatorios (liquidación, transformación, régimen NIIF, Régimen Simple,
  > zona franca, etc.) que pueden coexistir — se traduce cada código y se marca explícitamente
  > cuando alguno indica liquidación/disolución/toma de posesión de la empresa misma. La casilla
  > 97 es la propia versión del RUT de "situación de control" (independiente de la que ya se
  > extrae de Cámara de Comercio, sección 2.1.2) — confirmada contra un documento real donde ambas
  > fuentes coinciden en la misma matriz extranjera.

**Hoja 3 — Representación (prioridad alta):**
- Por cada representante (principal, suplente, etc.): tipo de representación (casilla 98), tipo y número de documento (casillas 100-102), nombres y apellidos (casillas 104-107)
- Se cruza contra el representante legal declarado en la Cámara de Comercio (Módulo 3)
- Al igual que los socios (hoja 4), esta información es insumo directo para la validación SAGRILAFT/PLAFT — identificar quién representa legalmente al tercero es parte de la debida diligencia exigida por la normativa, aunque la consulta a listas restrictivas quede simulada en este demo

**Hoja 4 — Socios y/o Miembros de Junta Directiva (prioridad media):**
- Tipo y número de documento, nombre completo, nacionalidad (casillas 111-118)
- Valor del capital del socio y % de participación (casillas 120-121)
- Útil para validar composición accionaria y beneficiarios finales, pero no es indispensable para la vinculación básica del tercero — se extrae, pero no bloquea el flujo si falla
- **Relevancia normativa:** esta información (socios, accionistas, representantes legales) es precisamente la que exige la regulación SAGRILAFT para identificar beneficiarios finales y hacer prevención de Lavado de Activos y Financiación del Terrorismo (LA/FT). Aunque en este demo la consulta a listas restrictivas es simulada (ver Módulo 0), la extracción de estos campos sí debe ser real y completa, porque es el insumo que alimentaría esa validación en un escenario de producción.

**Hoja 5 — Revisor Fiscal y Contador (prioridad baja para el formulario de terceros, mencionar como campo disponible):**
- Nombre y número de identificación del revisor fiscal y del contador
- Solo relevante si el formulario de la empresa lo solicita explícitamente

**Hoja 6 — Establecimientos (prioridad baja, opcional):**
- Direcciones de sucursales/establecimientos — útil si el tercero opera en varias sedes, pero no crítico para el registro base

**Regla de vigencia del documento (validación obligatoria, no solo extracción):**
- El campo "Fecha generación documento PDF" no debe superar los 90 días de antigüedad respecto a la fecha de carga (política de la organización). Si el documento está vencido, el sistema debe rechazarlo o marcarlo para reposición, no procesarlo como válido.

**Verificación de autenticidad vía código QR:**
- La hoja 1 del RUT trae un código QR que, al escanearlo, abre una página en el navegador de la DIAN donde se confirma que el RUT está activo. Esto es un mecanismo de verificación de autenticidad equivalente al código de verificación de la Cámara de Comercio (ver 2.1.2).
- En este demo, esta verificación queda **simulada** igual que el resto de consultas externas (ver Módulo 0) — el pipeline puede leer/registrar el contenido del QR (normalmente una URL con parámetros), pero no se conecta en vivo al portal de la DIAN. Se documenta como diseño para que la arquitectura quede lista si se decide activarla en un escenario real.

**Catálogo de Responsabilidades, Calidades y Atributos (casilla 53) — necesario como tabla de referencia:**
Cada código extraído debe mapearse contra un catálogo (ej. 05 = Impuesto de renta régimen ordinario, 07 = Retención en la fuente a título de renta, 08 = Retención timbre nacional, 09 = Retención en la fuente IVA, 10 = Obligado aduanero, 14 = Informante de exógena, 42 = Obligado a llevar contabilidad, 48 = Impuesto sobre las ventas - IVA, 52 = Facturador electrónico, 55 = Informante de beneficiarios finales, entre otros). Este catálogo es un insumo propio del pipeline (tabla de códigos DIAN), no un dato que venga explicado en el documento.

**Relevancia para el ERP y el motor de deltas (Módulo 5):** en trámites de actualización, un cambio en las responsabilidades del proveedor (por ejemplo, que se agregue o elimine un código) es en sí mismo un evento de negocio relevante para el ERP — no es un dato más, es una señal de que cambió el tratamiento fiscal/tributario aplicable al tercero. El motor de deltas debe tratar cualquier cambio en la casilla 53 como una diferencia de alto impacto (no un simple ajuste de texto), y dejarla explícita en el log de trazabilidad como "cambio en responsabilidades tributarias", distinto de un cambio menor como una dirección.

**Regla de negocio derivada (a definir con más detalle en Módulo 4 o en reglas de negocio del formulario):** la combinación de responsabilidades detectadas determina el tratamiento tributario aplicable al tercero (por ejemplo, si califica como Gran Contribuyente u otra condición especial, aplican reglas distintas de descuento/retención en renta o IVA). El pipeline debe dejar el código y su significado disponibles para que esta regla se aplique aguas abajo (en el ERP simulado o en el formulario), aunque el cálculo tributario en sí no sea el foco del demo.

**Nota:** esta estructura corresponde al RUT de persona **jurídica**. El RUT de persona **natural** no tiene las hojas de Representación, Socios ni Revisor Fiscal — ver estructura validada en 2.1.1-bis.

> **Actualización (Módulo 2, construcción):** el alcance de extracción de actividad económica se
> redujo a las casillas 46-47 (actividad principal + fecha de inicio) únicamente. Se excluyen
> actividad secundaria, otras actividades, ocupación y número de establecimientos (48-52) — el ERP
> solo recibe la fuente primaria generadora de ingresos del tercero. Esta decisión también resuelve
> una ambigüedad técnica real: en texto extraído de PDF, esos campos quedan concatenados sin
> separador confiable entre sí.
>
> **Catálogos actualizados contra fuente oficial DIAN** (Instructivo de Calidad del RUT, IN-CAC-0237,
> versión 3), reemplazando la versión inicial basada solo en los documentos de prueba:
>
> *Tipo de documento (casillas 25, 100, 111):*
> 11 Registro Civil de Nacimiento · 12 Tarjeta de Identidad · 13 Cédula de Ciudadanía · 14 Certificado
> Registraduría sin Identificación · 22 Cédula de Extranjería · 31 NIT · 33 Identificación Extranjeros
> Diferente a NIT Asignado DIAN · 41 Pasaporte · 42 Documento de Identificación Extranjero · 43 Sin
> Identificación del Exterior o para Uso Definido DIAN · 48 Permiso por Protección Temporal (PPT) ·
> 61 Código de Patrimonio Autónomo.
> Códigos ya no habilitados por la DIAN en ninguna casilla (si aparecen, el tercero tiene un registro
> desactualizado, no es error de extracción): 21, 32, 44, 47.
>
> **Precisión (Módulo 2, construcción, tras validar contra el instructivo completo):** los códigos
> 31, 33, 43 y 61 son válidos para las casillas 100 (representante) y 111 (socios), pero el propio
> instructivo los marca "NO está habilitado" específicamente para la **casilla 25** (persona natural
> identificándose a sí misma) — un representante o socio puede ser una figura sin cédula (persona
> jurídica, patrimonio autónomo), pero el titular natural del RUT no. La validación ahora distingue
> por casilla en vez de usar un único catálogo compartido para las tres. Para la casilla 100
> (representantes), el instructivo también indica que los códigos 11 y 12 no deben usarse
> (documentos de menores de edad).
>
> *Responsabilidades, Calidades y Atributos (casilla 53) — 48 códigos vigentes* (antes solo se tenían
> los 20 vistos en las muestras de prueba). Mapeo a reglas de negocio del ERP ya implementado para:
> 05 (renta régimen ordinario), 07 (retención en la fuente), 14 (informante de exógena), 42
> (obligado a llevar contabilidad), 47 (régimen simple), 48 (IVA), 52 (facturador electrónico), 55
> (informante de beneficiarios finales — RUB). El catálogo completo de 48 códigos vive en el código
> del pipeline (`CATALOGO_RESPONSABILIDADES`), no se repite aquí por extensión.
>
> **Validación cruzada del NIT:** se incorporó el algoritmo oficial DIAN del dígito de verificación
> (pesos 3,7,13,17,19,23,29,37,41,43,47,53,59,67,71 sobre los dígitos del NIT desde la derecha,
> módulo 11) como capa de validación — un NIT extraído (especialmente por OCR) solo se acepta como
> confiable si su DV calculado coincide con el DV leído del documento.

#### 2.1.1-bis — RUT — persona natural (estructura validada contra documento real)

El RUT de persona natural es **una sola página** (no tiene hojas 2-6), lo cual simplifica bastante el pipeline para este caso: no aplican los módulos de Representación, Socios, Revisor Fiscal ni Establecimientos.

**Campos objetivo (todos en la única hoja, prioridad alta salvo que se indique lo contrario):**
- NIT/cédula y dígito de verificación (casillas 5-6)
- Tipo de contribuyente: "Persona natural o sucesión ilíquida" (casilla 24)
- Tipo de documento (cédula de ciudadanía u otro) y número de identificación (casillas 25-26)
- Apellidos y nombres completos (casillas 31-34) — reemplaza a "razón social", que en este caso queda vacía
- Ubicación: país, departamento, ciudad, dirección principal (casillas 38-41)
- Correo electrónico y teléfonos (casillas 42-45)
- Actividad económica principal/secundaria, código CIIU (casillas 46-49)
- Responsabilidades, Calidades y Atributos (casilla 53) — mismo catálogo de códigos DIAN que en persona jurídica
- Concepto del formulario (casilla 2) — ej. "Actualización de oficio"; útil para distinguir si el RUT fue actualizado directamente por el asociado o de oficio por la DIAN
- Fecha de generación del documento (misma regla de vigencia ≤ 90 días que en jurídica, política de la organización)

**Diferencia importante frente a jurídica:** al no existir hojas de representación ni socios, el cruce del Módulo 3 para persona natural no valida "representante legal" contra Cámara de Comercio (una persona natural normalmente no tiene Cámara de Comercio, salvo que tenga un establecimiento de comercio registrado). El cruce en este caso se hace principalmente entre el nombre del RUT y el nombre del titular de la certificación bancaria.

**Implicación para el diseño del pipeline:** el Módulo 2 (extracción) debe primero determinar el tipo de contribuyente (casilla 24) para decidir qué plantilla de extracción aplicar — jurídica (multi-hoja) o natural (una sola hoja) — en vez de asumir una estructura fija para todos los RUT.

#### 2.1.2 Cámara de Comercio (estructura validada contra Certificado de Existencia y Representación Legal real)

**Campos objetivo (prioridad alta):**
- Razón social — se cruza contra el RUT (Módulo 3)
- NIT y dígito de verificación — se cruza obligatoriamente contra el RUT; deben coincidir
- Matrícula No. y fecha de matrícula
- **Último año renovado** — debe corresponder al año en curso para considerarse vigente (no basta con que el certificado tenga menos de 30 días; la renovación del registro mercantil también debe estar al día)
- Fecha de renovación
- Domicilio principal y dirección de ubicación
- Término de duración de la sociedad (vigencia societaria — que no esté disuelta ni vencida)
- Clasificación CIIU (actividad principal y secundaria) — se cruza contra el RUT
- **Tamaño empresarial** (Micro/Pequeña/Mediana/Grande) e ingresos por actividad ordinaria — necesario para determinar la aplicación de la Ley de Pago en Plazos Justos (Ley 2024 de 2020), que fija un plazo máximo general de pago (art. 3) y excluye las operaciones entre grandes empresas (parágrafo 1); por eso el tamaño de las partes importa
- Representación legal: cargo(s) que ejercen representación (ej. gerente, subgerente) y, por cada nombramiento, nombre completo + tipo/número de identificación
- Revisor fiscal: nombre + identificación (si aplica)
- Capital y socios: por cada socio — nombre, número de identificación, número de cuotas, valor, % de participación (calculable)
- **Situación de control y/o grupo empresarial** (sociedad matriz + domicilio, si aplica) —
  agregado tras validar contra documento real (Módulo 2, construcción): dato de alto valor para
  rastrear beneficiario final/control indirecto en compliance GAFI/GAFILAT/SAGRILAFT, no
  contemplado en la versión original de esta ficha

  > **Limitación real (Módulo 2, construcción):** para sociedades S.A.S. este desglose por socio
  > **no existe** en el Certificado de Existencia y Representación Legal — el libro de accionistas
  > de una SAS es privado en Colombia; el certificado solo reporta el capital agregado (autorizado/
  > suscrito/pagado). El campo solo es extraíble de este documento para sociedades tipo Ltda (que sí
  > reportan socios y cuotas). Se documenta como alcance de esta fase; resolverlo para SAS —de dónde
  > sale el beneficiario final si no es de aquí— queda para una fase siguiente del proyecto.

**Campos de prioridad media/observación:**
- Reformas de estatutos (histórico, referencia)
- **Órdenes de autoridad competente** (procesos judiciales, embargos, demandas inscritas sobre la sociedad o sus socios) — si el certificado reporta alguno, debe quedar marcado como observación relevante para la revisión humana y como insumo adicional de riesgo, aunque la validación de compliance en sí sea simulada
- Código de verificación del certificado — permite, en un escenario real, confirmar autenticidad contra el portal de la Cámara de Comercio correspondiente (ej. CCB) durante su ventana de verificación

**Reglas de cruce específicas de este documento (alimentan el Módulo 3):**
1. El NIT de la Cámara de Comercio debe coincidir con el NIT del RUT — si no coincide, es un rechazo automático, no solo una observación.
2. El "Último año renovado" debe ser el año en curso; si no, el documento se considera desactualizado aunque su fecha de expedición tenga menos de 30 días.

   > **Precisión (Módulo 2, construcción):** la renovación de Cámara de Comercio es anual y su
   > plazo máximo legal es el último día calendario de marzo (no el 1 de enero). Por eso, "el año
   > en curso" no es una comparación literal: **antes del 31 de marzo**, una empresa con "último
   > año renovado" = año anterior todavía está al día (su plazo de este año simplemente no ha
   > vencido) — compararlo solo contra el año en curso rechazaría de forma incorrecta a cualquier
   > empresa consultada entre enero y marzo, antes de que renueve ese año. Después del 31 de marzo,
   > sí se exige que el año renovado sea el año en curso, sin excepción.
3. **Consolidación de representantes y socios:** comparar la lista de representantes legales y socios/accionistas de la Cámara de Comercio contra la de las hojas 3 y 4 del RUT. Cualquier persona que aparezca en la Cámara de Comercio pero no en el RUT (o viceversa) debe añadirse al registro consolidado del tercero, marcando la fuente de cada uno — esto evita duplicidad en el maestro y asegura que la lista de beneficiarios finales quede completa para el módulo de compliance simulado (SAGRILAFT/PEP).
4. El tamaño empresarial extraído debe quedar disponible como campo propio del tercero en el ERP simulado, para que reglas de negocio posteriores (plazos de pago) puedan consultarlo sin volver a abrir el documento.

*(Igual que con el RUT, este análisis corresponde a persona jurídica. Si se obtiene un ejemplo de Cámara de Comercio de persona natural con establecimiento de comercio registrado, se documenta como variante aparte.)*

#### 2.1.3 Certificación bancaria (estructura validada contra 3 documentos reales)

**Campos objetivo:**
- Nombre del titular, tipo y número de identificación (casilla A) — se cruza obligatoriamente
  contra el RUT (ver regla de cruce abajo)
- Banco (casilla A)
- Fecha de expedición (casilla A, validación bloqueante ≤30 días — ver tabla 1.1)
- Tipo de cuenta (casilla B) y número de cuenta (casilla B)

**Regla de cruce (igual espíritu que RUT↔Cámara de Comercio, 2.1.2 regla 1):** el titular de la
certificación bancaria debe corresponder al mismo tercero del RUT — si no coincide, es rechazo
automático, no observación. Implementado con un matiz importante encontrado en los documentos
reales: **el número de identificación del titular puede venir con o sin el dígito de verificación
según el banco** — Bancolombia lo reporta sin DV (ej. "900123456"), Itaú lo concatena con el DV sin
separador (ej. "9001234567" = NIT 900123456 + DV 7; valores ilustrativos). El cruce acepta ambas variantes contra el NIT del
RUT; compararlo solo contra el NIT sin DV habría rechazado por error un caso real y válido.

**Actualización (Módulo 2, construcción):** validado contra 3 certificaciones reales — Bancolombia
(persona jurídica y persona natural) e Itaú (persona jurídica) — **las 3 escaneadas**, ninguna
nativa todavía. El nombre del banco se resuelve con la plantilla explícita de Bancolombia ("{BANCO}
se permite informar...") o, si no calza, con un catálogo de bancos colombianos conocidos (necesario
para Itaú, que no nombra el banco de forma estandarizada en el cuerpo del texto). El número de
cuenta es el campo más frágil: en 2 de las 3 muestras reales la celda se perdió por completo en el
OCR (tabla con bordes finos) — a diferencia del NIT, no existe un algoritmo de dígito de
verificación público para números de cuenta que permita una validación cruzada; el pipeline
prefiere reportar "no encontrado" a inventar un número. Detalle completo de limitaciones en la
sección 15.5 del notebook.

### 2.2 Escenarios de robustez a soportar

| Escenario | Comportamiento esperado | Estado |
|---|---|---|
| PDF nativo (texto extraíble) | Extracción directa de texto, sin pasar por OCR | ✅ Construido y probado (RUT, persona natural y jurídica; Cámara de Comercio, persona jurídica S.A.S.) |
| PDF escaneado (solo imagen) | Detectar automáticamente y enrutar a OCR | ✅ Construido y probado (RUT, Hoja 1; certificación bancaria — las 3 muestras reales de este documento son escaneadas) — ver nota abajo |
| Documento borroso / mala calidad | Extraer lo posible; marcar campos de baja confianza para revisión | ✅ Implementado como compuerta de confianza a nivel de documento (RUT vía OCR) |
| Archivo protegido con contraseña | Detectar la protección y devolver mensaje claro al asociado, sin fallar silenciosamente; registrar el evento | ✅ Construido y probado — bloqueo inmediato, distinguido de archivo corrupto |
| Documento incompleto (faltan páginas) | Detectar campos faltantes y marcarlos explícitamente como "no encontrado", no como error general; esto reduce la completitud documental usada en el score de extracción (ver Módulo 4.1) | ✅ Construido para el RUT (primera hoja sola, sin representantes ni socios) y para la composición de los paquetes de salida; no hay detector de páginas faltantes en los demás documentos |
| Formato inesperado (imagen suelta, Word, etc.) | Mensaje de formato no soportado, con instrucción de qué formatos sí se aceptan | ✅ Construido y probado (Módulo 6, restricción de formato de carga: solo PDF) |
| Documento vencido (ej. certificación con fecha antigua) | Rechazar o enviar a revisión obligatoria según la política del flujo (hoy se rechaza en todos los flujos) | ✅ Construido y probado para RUT (90 días), cámara de comercio y certificación bancaria (30 días), contra la fecha de carga registrada en el trámite; los límites son política de la organización |
| RUT con fecha de generación mayor a 90 días | Rechazar o marcar para reposición — esta sí es una validación bloqueante, no solo una observación (regla específica del RUT, distinta al resto de documentos) | ✅ Construido y probado (vía PDF nativo y vía OCR) |

> **Nota sobre "PDF escaneado":** el OCR construido cubre únicamente Hoja 1 del RUT (identificación,
> ubicación, clasificación) — las 3 muestras escaneadas de prueba eran de una sola página. Extender
> OCR a Hoja 2-4 (vigencia societaria, representantes, socios) queda como trabajo futuro, siguiendo
> el mismo patrón de recorte dirigido + validación cruzada usado para el NIT. El umbral de confianza
> mínima de OCR (60, en una escala de 0-100 de confianza media por palabra) está calibrado sobre
> solo 3 documentos de prueba y conviene revisarlo con un lote más grande antes de fijarlo como
> definitivo (ver principio de catálogos/umbrales fuera del código, 0.2).


**Salida esperada por documento:**
- JSON estructurado con cada campo, su valor extraído, y un nivel de confianza individual (esto alimenta el score del Módulo 4)

**Métrica de evaluación:** CER (Character Error Rate) y F1-Score por campo, comparando extracción vs. valor real conocido (ground truth) en el set de prueba.

**Preguntas por resolver:**
- ¿Cuántos documentos de cada tipo, y en qué proporción real/sintético, conformarán el set de prueba?
- ¿Qué motor de OCR se usará (Tesseract vs. servicio en la nube) y bajo qué criterio se elige?
- ¿El demo debe calcular el plazo de pago aplicable según el tamaño empresarial (Ley 2024 de 2020), o basta con dejar el dato de tamaño empresarial disponible para que otro proceso lo use? Decisión: el cálculo del plazo queda fuera del alcance; el tamaño se extrae y se entrega en los paquetes de salida.

### 2.3 Clasificación de campos: automático / revisión / manual

No todo lo que necesita el formulario de terceros viene en los documentos fuente. Es importante distinguir tres categorías desde el diseño, porque cada una tiene un flujo distinto y afecta directamente el score de confiabilidad (Módulo 4):

- **A — Extracción automática (alta confianza):** el dato viene en el documento, en un formato estructurado y estable. Se usa directo, salvo que la confianza de OCR sea baja.
- **B — Extracción con revisión sugerida:** el dato viene en el documento, pero es propenso a error o ambigüedad (nombres largos, campos manuscritos, texto libre, discrepancias entre documentos). Se extrae, pero se marca para que un humano lo confirme si el score cae bajo el umbral.
- **C — Manual obligatorio:** el dato no existe en ninguno de los tres documentos fuente. Debe ingresarlo el asociado en el formulario (o completarlo un analista), sin intervención del OCR.

**Por documento:**

| Campo | Documento fuente | Clasificación |
|---|---|---|
| NIT / dígito de verificación | RUT (hoja 1) | A |
| Tipo de contribuyente (natural/jurídica) | RUT (hoja 1) | A |
| Razón social / nombre comercial / sigla | RUT (hoja 1) | A |
| Dirección, correo, teléfonos | RUT (hoja 1) | B (formato libre, alta variabilidad) |
| Actividad económica (CIIU) | RUT (hoja 1) | B (código + texto, riesgo de confusión) |
| Responsabilidades, Calidades y Atributos (casilla 53) | RUT (hoja 1) | B (requiere mapeo contra catálogo, riesgo de OCR en tabla de códigos) |
| Fecha de generación del documento (vigencia ≤ 90 días, política de la organización) | RUT (hoja 1) | A (pero es una validación bloqueante, no solo informativa) |
| Vigencia de la empresa (desde/hasta) | RUT (hoja 1) | A |
| Composición del capital (% nacional/extranjero) | RUT (hoja 1) | B (solo relevante si aplica vinculación económica) |
| Representante(s) legal(es) | RUT (hoja 3) / Cámara de Comercio | B (se cruza entre ambos documentos) |
| Socios / % de participación | RUT (hoja 4) / Cámara de Comercio | B (tabla densa; no bloquea el flujo si falla) |
| Revisor fiscal / contador | RUT (hoja 5) / Cámara de Comercio | C-opcional (solo si el formulario de la empresa lo exige) |
| Establecimientos / sucursales | RUT (hoja 6) | B-opcional (no crítico para el registro base) |
| NIT / dígito de verificación | Cámara de Comercio | A (cruce bloqueante contra RUT — ver Módulo 3) |
| Matrícula No. / fecha de matrícula | Cámara de Comercio | A |
| Último año renovado | Cámara de Comercio | A (validación bloqueante: debe ser el año en curso) |
| Término de duración (vigencia societaria) | Cámara de Comercio | A |
| Tamaño empresarial + ingresos por actividad ordinaria | Cámara de Comercio | B (necesario para regla de plazos de pago; texto con formato variable) |
| Órdenes de autoridad competente (litigios/embargos) | Cámara de Comercio | B (observación de riesgo, no bloqueante; requiere revisión humana si aparece) |
| Capital y socios (nombre, identificación, cuotas, valor) | Cámara de Comercio | B (tabla densa, insumo para beneficiarios finales) |
| Nombre del titular bancario | Certificación bancaria | A |
| Número de cuenta | Certificación bancaria | B (alto impacto si hay error — validar con dígito de control si el banco lo provee) |
| Tipo de cuenta | Certificación bancaria | A |
| Banco | Certificación bancaria | A |

**Campos exclusivos del formulario (categoría C — no están en ningún documento fuente):**

*Datos del tercero (no vienen del documento, pero son parte del registro del proveedor):*
- Tipo de vinculación (proveedor, cliente, empleado, accionista, etc.)
- Categoría o segmento del tercero
- Datos de contacto del tercero: correo electrónico, teléfono (si son distintos al correo/teléfono ya reportado en el RUT — pendiente de aclarar, ver preguntas del Módulo 2)
- Condiciones comerciales (plazo de pago, cupo de crédito, etc.), si aplica
- Declaración de origen de fondos (autodeclaración del asociado)
- Declaración de vínculo con Persona Expuesta Políticamente — PEP (autodeclaración, distinta a la validación de compliance)
- Cualquier campo interno propio de la empresa que no tenga soporte documental (ej. centro de costos, código interno)

*Metadatos del trámite (no describen al tercero, describen quién y cómo se hizo el registro — no deben mezclarse con los datos del tercero en el ERP, van a una tabla/sección aparte del registro):*
- Nombre y cargo de la persona que diligencia el formulario (si es un contacto comercial designado por la empresa proveedora para hacer el trámite, no necesariamente el representante legal)
- Aceptación de la política de tratamiento de datos personales (checkbox + marca de tiempo — ver Módulo 1.3)
- Campo(s) de confirmación de veracidad ("declaro que la información aquí registrada es correcta") — checkbox de cierre del formulario

**Nota importante:** esta tabla es una hipótesis de trabajo basada en documentos colombianos estándar. Antes de construir el Módulo 2 en Claude Code, conviene contrastarla contra el formulario real en Excel/PDF que usa la empresa, campo por campo, para no dejar ninguno sin clasificar.

**Implicación para el score de confiabilidad:** los campos categoría A pesan más en el promedio de confianza de extracción; los B disparan revisión si su confianza individual cae bajo un umbral, aunque el promedio general sea alto; los C no entran al cálculo del score de extracción, pero sí pueden bloquear el envío del formulario si quedan vacíos (validación de completitud, no de confiabilidad). Los metadatos del trámite (persona que diligencia, checkboxes de confirmación) tampoco entran al score — son requisitos de completitud del formulario, no de confiabilidad de los datos del tercero.

---

## 3. Módulo — Consolidación y cruce entre documentos

**Objetivo:** validar consistencia entre los documentos antes de dar por buena la información, y consolidar una única lista de personas relacionadas al tercero (representantes, socios) a partir de todas las fuentes.

**Reglas de cruce generales:**
- ¿El NIT del RUT coincide con el de Cámara de Comercio? (bloqueante — ver 2.1.2, regla 1)
- ¿La razón social coincide (con tolerancia a variaciones menores) entre RUT y Cámara de Comercio?
- ¿El código CIIU (actividad económica) coincide entre RUT y Cámara de Comercio?
- ¿El nombre del titular de la cuenta bancaria coincide con la razón social/nombre, o con alguno de los representantes legales?
- ¿Las fechas de expedición de cada documento están dentro de su vigencia máxima? (RUT ≤90 días, Cámara de Comercio y certificación bancaria ≤30 días, política de la organización — ver tabla 1.1)

**Reglas de cruce específicas (persona jurídica):**
- ¿El "Último año renovado" de la Cámara de Comercio corresponde al año en curso?
- **Consolidación de representantes y socios:** unir la lista de representantes legales (RUT hoja 3 + Cámara de Comercio) y la de socios/accionistas (RUT hoja 4 + Cámara de Comercio) en un solo registro deduplicado, marcando de qué documento(s) proviene cada persona. Cualquier persona presente en un documento pero ausente en el otro debe quedar señalada explícitamente — esto evita duplicidad en el maestro de terceros y garantiza que la lista de beneficiarios finales que alimentará el módulo de compliance simulado (SAGRILAFT) esté completa.
- El tamaño empresarial (Cámara de Comercio) queda disponible como atributo propio del tercero, para uso posterior en reglas de plazos de pago.
- Si el certificado de Cámara de Comercio reporta órdenes de autoridad competente (litigios, embargos), se marca como observación de riesgo para revisión humana.

**Técnica:** distancia Levenshtein / Jaro-Winkler para comparar textos con tolerancia a errores menores de digitación u OCR.

**Umbrales numéricos de aceptación (fijados en la construcción, antes no documentados aquí):**
`UMBRAL_COINCIDENCIA_ALTA = 90` (score ≥90/100 se considera "mismo dato", ej. razón social) y
`UMBRAL_COINCIDENCIA_MEDIA = 70` (entre 70 y 90: no es una discrepancia clara, pero se marca para
revisión sugerida en vez de darse por buena automáticamente). Valores iniciales razonables, en el
mismo estado de calibración que los pesos del Módulo 4 — ver limitación en la sección 4.2.

**Salida esperada:**
- Reporte de coincidencias/discrepancias por campo cruzado, con un puntaje de coincidencia (0-100%)
- Lista consolidada y deduplicada de representantes y socios/accionistas, con su fuente documental

---

## 4. Módulo — Score de confiabilidad y enrutamiento

**Objetivo:** decidir automáticamente si la solicitud se actualiza sola en el ERP simulado o pasa a revisión humana.

Este módulo se divide en **dos dimensiones independientes**, que no deben promediarse entre sí porque miden cosas distintas: una mide la calidad de los *datos capturados*, la otra mide el *riesgo de la relación comercial*. Mezclarlas en un solo número permitiría que un dato bien extraído "diluya" una alerta de compliance grave — justo lo que se quiere evitar.

### 4.1 Escenario 1 — Score de confiabilidad de la extracción documental

Mide qué tan bien se logró capturar la información de los documentos, de forma automática y sin intervención humana. Es un puntaje graduado (0-100%).

**Componentes que suben el score:**
- Extracción automática exitosa de un PDF nativo o un escaneo de buena calidad, con alta confianza de OCR por campo (Módulo 2)
- Documento completo (todas las hojas/páginas esperadas presentes)
- Coincidencia alta en el cruce entre documentos (Módulo 3)

**Componentes que bajan el score (no rechazan, pero reducen la confianza):**
- Campos que requirieron ajuste manual porque el documento estaba borroso, de baja calidad, o el OCR no logró leerlos con suficiente confianza — un dato corregido a mano queda expuesto a error de digitación o de criterio de quien lo ajustó, así que pesa distinto a uno extraído automáticamente
- **Documento incompleto** — por ejemplo, un RUT de persona jurídica donde el proveedor solo cargó la hoja 1 (Identificación) y no las hojas de Representación o Socios: esos campos pueden diligenciarse manualmente, pero al no venir soportados por el documento oficial, bajan la confiabilidad de esa parte del registro
- Discrepancias detectadas en el cruce entre documentos (Módulo 3) que no se resolvieron automáticamente
- Ausencia de un documento opcional que normalmente permitiría un cruce adicional (ej. persona natural sin Cámara de Comercio, persona jurídica sin certificación bancaria) — no es un error, pero reduce la cantidad de fuentes disponibles para validar, así que se refleja como menor completitud

**Fórmula propuesta (a calibrar con el set de prueba, no es definitiva):**

```
Score_extracción = (w1 × Confianza_OCR_promedio_ponderada_por_prioridad)
                  + (w2 × Completitud_documental)
                  + (w3 × Resultado_cruce_Módulo_3)
                  − (Penalización × N_campos_ajustados_manualmente)
```

Donde la ponderación por prioridad usa la clasificación A/B/C del punto 2.3 (los campos A pesan más que los B en la confianza promedio), y la completitud documental se calcula sobre las hojas/campos que sí eran exigibles para ese tipo de persona, flujo (vinculación o canal de excepción, ver 1.8) y trámite (no penaliza por hojas que ya eran opcionales, como Revisor Fiscal).

### 4.2 Escenario 2 — Evaluación de riesgo de compliance (listas restrictivas simuladas)

Esta dimensión no es un puntaje que se combine con el anterior — es una **bandera de riesgo** independiente. Si la validación de compliance simulada (SAGRILAFT/OFAC/PEP/antecedentes) reporta coincidencia sobre el tercero, cualquiera de sus representantes, socios o accionistas, la solicitud debe evaluarse por el riesgo de mantener una relación comercial con esa contraparte — sin importar qué tan bien se haya extraído la información documental.

**Regla de enrutamiento combinada (reemplaza la regla simple anterior):**

1. Si la evaluación de compliance reporta **alguna coincidencia en listas restrictivas** → la solicitud va **siempre** a revisión humana, independientemente del Score_extracción. El score de extracción solo se muestra como contexto adicional para quien revisa.
2. Si el trámite tiene motivos de revisión humana obligatoria (por ejemplo, un documento vencido que la política del flujo dejó pasar o una exención declarada a mano) → revisión humana, aunque el score supere el umbral.
3. Si no hay coincidencia en compliance ni motivos obligatorios:
   - Score_extracción ≥ 92% **y** paquetes de salida en estado `LISTO` → aprobación automática (el trámite se marca aprobado y el
     prototipo lo registra en el ERP simulado). Umbral bajado de 95% el 11-oct-2026, decisión del autor; ver
     docs/umbral-aprobacion-automatica.md. Un paquete `LISTO_CON_ALERTAS` o `NO_LISTO` envía el trámite a revisión humana.
   - Score_extracción < 92% → cola de revisión humana (aprobar / rechazar)

La consulta a listas restrictivas de la regla 1 es una entrada simulada (una lista fija de prueba): el prototipo no evalúa el riesgo de contraparte, y entrega los paquetes para que otro sistema lo haga.

**Pendiente:** calibrar los pesos (w1, w2, w3) y el valor de la penalización por ajuste manual con el set de prueba real — es más confiable definirlos después de correr las primeras extracciones que fijarlos a priori. **El umbral (hoy 92 %; 95 % hasta el 11 de octubre de 2026) ya se demostró alcanzable por construcción** con un caso de referencia (notebook, sección 18.6) — ningún trámite real lo ha alcanzado todavía solo porque las Cámaras de Comercio reales disponibles están vencidas o sin OCR calibrado, no porque el umbral en sí sea irreal.

---

## 5. Módulo — ERP simulado y trazabilidad

**Objetivo:** representar el maestro de terceros y registrar cada cambio con auditoría completa.

**Diseño:**
- Base de datos relacional (ej. SQLite o PostgreSQL) con la tabla de terceros
- Tabla de auditoría: quién/qué proceso hizo el cambio, cuándo, qué campos cambiaron, valor anterior vs. nuevo (delta engine)
- El delta engine se reutiliza para dos propósitos con la misma lógica: comparar una actualización de tercero contra el maestro existente, **y** comparar versiones sucesivas de un mismo trámite en ciclo de corrección (ver Módulo 1.7) — en ambos casos es "versión anterior vs. versión nueva", solo cambia si la anterior está en el ERP o en un trámite todavía sin aprobar

**Salida esperada:**
- Registro actualizado del tercero
- Log de trazabilidad consultable, indexado por el código consecutivo del trámite (1.0.2) y su número de versión

---

## 6. Módulo — Repositorio documental

**Objetivo:** conservar los documentos originales (no solo los datos extraídos) en un repositorio ordenado, disponible si auditoría necesita verificar la información fuente — el ERP simulado guarda los *datos*, este módulo guarda los *soportes*.

### 6.1 Restricción de formato de carga

Solo se acepta **PDF** en las Fases 2, 3 y 5 del formulario (Módulo 1) — no se abre la carga a cualquier formato de imagen o documento. Esto simplifica el pipeline de extracción (un solo tipo de entrada que validar y procesar) y reduce superficie de error. Si el proveedor intenta cargar otro formato, el sistema debe rechazarlo con un mensaje claro indicando que solo se aceptan archivos PDF, antes de que llegue al Módulo 2.

### 6.2 Estandarización de nombres de archivo

Cada documento se guarda en el repositorio con una nomenclatura fija, basada en el NIT/identificación del proveedor y el tipo de documento:

| Documento | Convención | Ejemplo |
|---|---|---|
| RUT | `{NIT}_rut_v{n}.pdf` | `9001234567_rut_v1.pdf` |
| Cámara de Comercio | `{NIT}_cc_v{n}.pdf` | `9001234567_cc_v1.pdf` |
| Certificación bancaria | `{NIT}_cb_v{n}.pdf` | `9001234567_cb_v1.pdf` |

**Consideración importante para no perder historial:** como el Módulo 1.7 ya define que un trámite puede tener varias versiones (v1, v2... por ciclos de corrección), guardar solo `{NIT}_rut.pdf` haría que cada corrección **sobrescriba** el archivo anterior — y eso rompe la trazabilidad frente a auditoría, que es justo el objetivo de este módulo. Se recomienda extender la convención con el número de versión, por ejemplo `{NIT}_rut_v1.pdf`, `{NIT}_rut_v2.pdf`, conservando todas las versiones en el repositorio (la más reciente es la vigente, las anteriores quedan como respaldo histórico consultable).

### 6.3 Estructura de almacenamiento

Se sugiere organizar el repositorio por carpetas, para que sea navegable además de consultable por nombre:

```
/repositorio/{NIT}/{codigo_consecutivo_tramite}/
    {NIT}_rut_v1.pdf
    {NIT}_cc_v1.pdf
    {NIT}_cb_v1.pdf
    {NIT}_rut_v2.pdf   (si hubo corrección)
```

Esto conecta el documento físico con el código consecutivo (1.0.2) y su versión (1.7), de modo que un caso de auditoría se puede rastrear de punta a punta: código de trámite → versión → documento fuente → dato extraído → registro en el ERP simulado.

**Preguntas por resolver antes de construirlo:**
- ¿El repositorio se simula como carpetas locales para el demo, o hay una preferencia por algún gestor documental?
- ¿Existe un tiempo mínimo de retención documental exigido (ej. por normativa tributaria o de archivo) que deba reflejarse en el diseño, aunque no se implemente en el demo?

---

## 7. Datos de prueba

| Fuente | Tipo | Uso previsto |
|---|---|---|
| Documentos sintéticos | Generados con estructura real pero datos ficticios | Dar volumen y variar escenarios de robustez de forma controlada |
| Documentos propios (RUT, Cámara de Comercio si aplica, certificación bancaria) | Reales | Validar con datos 100% autorizados sin ambigüedad |
| Documentos de empresas conocidas por relación comercial | Reales, con consentimiento explícito y por escrito | Ampliar variedad de formatos reales |

### 7.1 Inventario verificado de documentos reales (a la fecha)

Conteo exacto, re-verificado directamente contra los archivos disponibles — para poder citar un
`n` concreto junto a cualquier métrica en el informe o la sustentación, en vez de una cifra
aproximada:

| Tipo de documento | Reales disponibles | Trámites con los 3 documentos completos (RUT+CC+CB) |
|---|---|---|
| RUT (PDF nativo) | 16 | — |
| RUT (escaneado, OCR) | 1 | — |
| Cámara de Comercio | 8 (2 de ellos escaneados, sin OCR calibrado — ver Módulo 2) | — |
| Certificación bancaria | 9 (al menos 5 bancos distintos: Bancolombia —2 plantillas—, Itaú, Banco de Bogotá, Davivienda) | — |
| **Trámites completos (mismo NIT con los 3 documentos)** | — | **6** |

Este es el `n` que respalda las pruebas de extremo a extremo de los Módulos 2-4 citadas en el
registro de cambios de abajo. Cualquier cifra distinta mencionada en una revisión externa del
proyecto (por ejemplo, un conteo de 8 trámites completos o 12 certificaciones bancarias) **no
coincide con este inventario** y debe aclararse antes de citarla en la sustentación — o bien
faltan documentos reales por incorporar al proyecto, o la cifra de esa revisión partía de otra
base. Mientras no se resuelva esa diferencia, el número que se puede sustentar con evidencia
verificable es el de esta tabla.

**Actualización — primer trámite real con los 3 documentos simultáneamente vigentes (NIT
900.***.**66, `EMPRESA A SAS`).** Aportado para una prueba puntual, no formaba parte del lote
original. Cierra uno de los huecos que la propia matriz de cobertura (sección 7.2) había
señalado como "evidencia que falta". Al procesarlo con el pipeline real se encontraron y
corrigieron 3 bugs reales — ver el registro de cambios al final de esta sección.

### 7.2 Matriz de cobertura de pruebas (por documento, vigencia, calidad y resultado)

Desglose por documento individual — no solo por trámite completo — para poder ver exactamente
qué combinación de (tipo de documento × vigencia × calidad de extracción) ya tiene evidencia real
y cuál no. Extraído corriendo el pipeline real sobre cada documento del inventario (sección 7.1).

**RUT (16 nativos + los que el propio sistema detecta como escaneados):**

| NIT | Tipo persona | Fuente | Vigencia | Resultado |
|---|---|---|---|---|
| 900.***.**66 | jurídica | nativo | vigente (1 d) | OK |
| 900.***.**44 | jurídica | nativo | vigente (40 d) | OK |
| 900.***.**97 | jurídica | nativo | vigente (14 d) | OK |
| 901.***.**76 | jurídica | nativo | vigente (29 d) | OK |
| 902.***.**27 | jurídica | nativo | vigente (16 d) | OK |
| 830.***.**77 | jurídica | nativo | vigente (28 d) | OK |
| PN-1 | natural | nativo | vigente (37 d) | OK |
| PN-2 | natural | nativo | vigente (34 d) | OK |
| 900.***.**33 | jurídica | nativo | **vencido (266 d)** | RECHAZADO |
| 900.***.**36 | jurídica | nativo | **vencido (777 d)** | RECHAZADO |
| 901.***.**56 | jurídica | nativo | **vencido (861 d)** | RECHAZADO |
| 800.***.**55 | jurídica | **escaneado (OCR)** | **vencido (106 d)** | RECHAZADO *(corregido en esta ronda — ver hallazgo abajo)* |
| PN-3 | natural | escaneado (OCR) | indeterminada | OK_OCR (fecha no legible con confianza) |
| PN-4 | natural | escaneado (OCR) | indeterminada | OK_OCR (fecha no legible con confianza) |
| 900.***.**00 | — | escaneado (OCR) | — | OCR_BAJA_CONFIANZA (calidad de imagen insuficiente) |
| 188.***.**89 | — | nativo | — | PAÍS_NO_SOPORTADO |

**Cámara de Comercio (8):**

| NIT | Fuente | Vigencia | Resultado |
|---|---|---|---|
| 900.***.**66 | nativo | vigente (0 d, expedida el mismo día) | OK |
| 830.***.**77 | nativo | vigente (28 d) | OK |
| 901.***.**76 | nativo (Superintendencia Financiera, formato distinto) | indeterminada | OK (sin fecha de expedición legible) |
| 900.***.**97 | nativo | **vencida (35 d)** | RECHAZADO |
| 900.***.**44 | nativo | **vencida (36 d)** | RECHAZADO |
| 901.***.**56 | nativo | **vencida (860 d)** | RECHAZADO |
| 900.***.**36 | escaneado | sin calibrar | PENDIENTE_OCR |
| 902.***.**27 | escaneado | sin calibrar | PENDIENTE_OCR |

**Certificación bancaria (13):**

| NIT | Fuente | Vigencia | Resultado |
|---|---|---|---|
| 900.***.**66 | nativo (campo "banco" recuperado vía OCR del membrete — ver hallazgos abajo) | vigente (0 d, expedida el mismo día) | OK, Banco Caja Social |
| PN-2 | nativo | vigente (16 d) | OK |
| 902.***.**27 | nativo | vigente (16 d) | OK, Bancolombia *(titular "APRECIADO USUARIO" — defecto de la plantilla del documento de prueba, no de la extracción)* |
| 900.***.**54 | nativo | vigente (0 d, expedida el mismo día) | OK, Davivienda *(número de cuenta de 16 dígitos truncado antes de esta ronda — ver hallazgos abajo)* |
| 830.***.**60 | nativo | vigente (8 d) | OK, BBVA *(titular/NIT quedaban como los del propio banco antes de esta ronda — ver hallazgos abajo)* |
| 900.***.**97 | nativo | **vencida (35 d)** | RECHAZADO |
| 901.***.**56 | nativo | **vencida (861 d)** | RECHAZADO |
| PN-1 | OCR | **vencida (37 d)** | RECHAZADO |
| 830.***.**77 | OCR | **vencida (36 d)** | RECHAZADO |
| 900.***.**44 | OCR | **vencida (48 d)** | RECHAZADO |
| PN-5 | escaneado — solo simulado, OCR real sin confirmar (ver nota) | vigente (3 d) | OK, Bancolombia |
| PN-6 | escaneado — solo simulado, OCR real sin confirmar (ver nota) | vigente (3 d) | OK, Bancolombia |
| 188.***.**89 | nativo | — | PAÍS_NO_SOPORTADO |

**Nota sobre las filas "solo simulado":** para `PN-5` y `PN-6` no se corrió Tesseract real
(no está instalado en el entorno local de desarrollo) — se simuló la respuesta de OCR con el texto
tal como se lee visualmente en la imagen renderizada del documento, para validar la lógica de
extracción contra el contenido real. El resultado de un OCR real en Colab podría diferir si la
calidad de imagen introduce ruido que esta simulación no reproduce.

**Los 6 trámites completos (RUT+CC+CB), dónde se bloquean en el flujo real del portal:**

| NIT | RUT | Cámara de Comercio | Certificación bancaria | Se bloquea en |
|---|---|---|---|---|
| 901.***.**56 | RECHAZADO (vencido) | RECHAZADO (vencida) | RECHAZADO (vencida) | **RUT** (lo más temprano posible) |
| 900.***.**97 | OK | RECHAZADO (vencida) | RECHAZADO (vencida) | **Cámara de Comercio** |
| 900.***.**44 | OK | RECHAZADO (vencida) | RECHAZADO (OCR, vencida) | **Cámara de Comercio** |
| 902.***.**27 | OK | PENDIENTE_OCR (sin calibrar) | OK | **Cámara de Comercio** |
| 830.***.**77 | OK | OK | RECHAZADO (OCR, vencida) | **Certificación bancaria** |
| **900.***.**66** | OK | OK | OK | **Ninguno — primer trámite real que llega a cierre y al Módulo 4** |

**El trámite `900.***.**66` es el primero que llega hasta el final** — confirmado corriendo el flujo
real completo del portal (`cargar_rut` → `cargar_camara_comercio` → `cargar_certificacion_bancaria`
→ `cerrar_tramite`), no solo probando Módulo 3/4 en aislamiento. Razón social y CIIU coinciden al
100% entre RUT y Cámara de Comercio, y el titular de la cuenta bancaria coincide con la razón
social — sin discrepancias. El Módulo 4 lo enruta a **revisión humana con score 94.2%** (tras las
correcciones de completitud y del campo "banco", ver abajo), por debajo del umbral de 95% pero
cerca — cerca por una sola razón real: la confianza promedio de extracción (88.3%) es algo menor
que la del caso de referencia sintético (93.6%), en parte por la confianza reducida (0.6) del
campo "banco" recuperado vía OCR del membrete; la completitud documental ya no es el problema (ver
corrección siguiente).

**Corrección hecha al validar este caso con el autor, confirmada con una captura de pantalla
del documento real:** la primera versión de `completitud_documental` penalizaba a `900.***.**66`
por "no traer la hoja 4 (socios)", bajándole la completitud a 91.7% — pero el RUT real
efectivamente solo tiene 3 páginas (`Página 2 de 3`, confirmado en el pie de página del
documento), no 4: la empresa no tiene socios/accionistas que declarar además de su representante
legal, así que la hoja 4 nunca existió en el PDF. Penalizar por una hoja que el documento nunca
tuvo es un error de diseño, no un hallazgo real sobre el documento. Se corrigió usando `num_hojas`
(el número real de páginas del PDF que ya se guarda en el resultado) para decidir qué hojas son
exigibles **antes** de penalizar por su ausencia: solo cuenta como "faltante" una hoja que el
documento sí debería tener según su propio número de páginas pero que no se pudo parsear — no una
que estructuralmente nunca existió. Con la corrección, la completitud de este trámite sube a 100%
y el score total a 93.5% (antes 91.0%).

**Hallazgos de esta ronda (3 bugs reales, los 3 corregidos):**
1. El camino OCR de `extraer_rut` (fila `800.***.**55`) calculaba la vigencia pero nunca rechazaba
   por ella — un RUT escaneado vencido pasaba como `OK_OCR`. Peor, la defensa en profundidad de
   `cerrar_tramite` solo miraba el campo `estado`, así que este caso se le escapaba también.
2. **Al procesar el trámite `900.***.**66` (documento real aportado para esta prueba) se encontraron
   2 bugs más en certificación bancaria, de un quinto banco/plantilla no visto antes:**
   - `_extraer_fecha_expedicion_cb` asumía que "la fecha de expedición siempre aparece primero en
     el documento" — en este banco la "Fecha de apertura" de la cuenta (2018) aparece antes que la
     fecha real de expedición (al final, junto a "esta constancia se expide..."), así que tomaba
     la fecha equivocada (2018 en vez de la fecha real) y rechazaba por vigencia un documento que
     en realidad estaba vigente. Corregido: ahora se busca primero una fecha cerca de la palabra
     "expide"/"expedición", y solo si no aparece se usa el comportamiento anterior.
   - El mismo banco identifica al titular con "NI" (sin la T) en vez de "NIT" — el patrón de
     identificación no lo reconocía, así que ni el nombre ni el número de identificación del
     titular se extraían. Corregido agregando "NI" como alias de NIT (sensible a mayúsculas
     únicamente para esa alternativa, para no confundirlo con la conjunción española "ni").
   Los 3 corregidos y verificados contra los 9 certificados bancarios reales sin ninguna
   regresión — ver `tests/test_certificacion_bancaria.py` (nuevo, este módulo no tenía pruebas
   dedicadas hasta ahora).
3. **Hueco adicional detectado al construir la prueba, no de este módulo:** al correr
   `extraer_camara_comercio`/`extraer_certificacion_bancaria` como módulos de Python aislados
   (`import idp_terceros.camara_comercio`), ambos fallaban con `NameError` — usaban
   `detectar_pais_extranjero` (y `certificacion_bancaria.py` también `_MESES`) sin importarlos.
   Funcionaba en el notebook porque ahí comparten un mismo kernel, igual que el hueco ya
   encontrado y corregido en `modulo1.py`. Corregido agregando esas importaciones a
   `scripts/build_src_from_notebook.py`.

**Evidencia que falta — lo que esta matriz deja ver con claridad:**
1. **RUT escaneado + vigente, confirmado con confianza alta.** Los 2 casos OCR "OK" disponibles
   tienen la fecha de generación ilegible — no hay ningún caso real donde el camino OCR del RUT
   se haya validado con una fecha de vigencia legible y correcta.
2. **Cámara de Comercio escaneada, calibrada.** Las 2 disponibles están sin calibrar
   (`PENDIENTE_OCR`) — cero casos reales de Cámara de Comercio vía OCR funcionando.
3. **Certificación bancaria vía OCR + vigente.** Las 3 certificaciones OCR disponibles están
   vencidas — no hay un caso real de OCR bancario que resulte en `OK`.
4. ~~Un trámite real con los 3 documentos simultáneamente vigentes.~~ **Resuelto** con
   `900.***.**66` (ver arriba) — aunque no alcanzó la aprobación automática, confirma que el flujo
   completo funciona de punta a punta con documentos reales.
5. **Persona natural que sí aporta Cámara de Comercio** (el caso opcional previsto en la ficha,
   sección 1.1) — ninguna de las personas naturales de la muestra tiene una.
6. **Discrepancia real de NIT entre RUT y Cámara de Comercio** (el rechazo bloqueante de
   `cruzar_rut_camara_comercio`) — solo probado con datos sintéticos, nunca con un par de
   documentos reales que de verdad no correspondan al mismo tercero.
7. **Cámara de Comercio con la sección de litigios/embargos poblada** — ya documentado como
   limitación (Módulo 3, sección 17.6 del notebook).
8. **Un trámite real que alcance el 95% y apruebe automático.** `900.***.**66` quedó cerca (94.2%
   tras la corrección del campo "banco") pero no lo cruzó — sigue sin existir un caso real (no
   sintético) que confirme el camino de aprobación automática de punta a punta.

**Nota de gobernanza de datos:** para cualquier documento o resultado que se muestre en el informe o sustentación, enmascarar parcialmente los campos sensibles (ej. "NIT: 900.***.***-1").

**Entorno de desarrollo y pruebas:** todo el trabajo (extracción, cruce, cálculo de métricas) se realiza en Google Colab, sin desplegar un sitio público. Si más adelante se evalúa publicar un demo con dominio propio, esa decisión se tomará junto con el director/asesor asignado, considerando en ese momento qué datos serían apropiados para un entorno público (ver nota de gobernanza de datos arriba).

---

## 8. Orden sugerido de construcción (alineado al cronograma de 4 meses)

**Fase 1 — Núcleo MVP (ver alcance en 0.1):**
1. Modelo de datos maestro unificado + diseño de la base de datos simulada (ERP), incluyendo desde ya las columnas de código/versión/timestamp (ver 0.2), aunque el MVP no las explote a fondo
2. Módulo de extracción (Módulo 2) — empezar por PDF nativo, luego sumar solo los 2-3 escenarios de robustez priorizados
3. Módulo de cruce y consolidación (Módulo 3)
4. Score de confiabilidad y enrutamiento (Módulo 4)
5. Integración de compliance y antecedentes simulados
6. Repositorio documental (Módulo 6) — puede construirse en paralelo al Módulo 2, ya que ambos dependen de la carga inicial (Módulo 1)
7. Evaluación con métricas (CER, F1, tiempos) sobre el núcleo MVP

**Fase 2 — Diseño extendido (si el tiempo lo permite, después de validar el núcleo):**
8. Formulario por fases más completo (Módulo 1) y/o panel de administración básico
9. Ciclo de corrección con estado simple (sin versionamiento completo de archivos)
10. Redacción final del informe, incluyendo el diseño extendido como trabajo futuro si no alcanza a construirse

---

## 9. Cómo llevar esto a Claude Code

Al iniciar cada sesión de trabajo, entregar:
1. El contexto general (resumen de este documento)
2. El módulo específico a construir ese día, con sus campos objetivo, entradas y salidas esperadas
3. Los documentos de prueba correspondientes a ese módulo

Evitar pedir "todo el pipeline" de una vez — construir y validar un módulo antes de avanzar al siguiente.
