# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Pipeline_IDP_Terceros.ipynb (celdas 48, 50, 52, 54)
# Regenerar con: python scripts/build_src_from_notebook.py

from .parametros import PARAMETROS
import re
from datetime import datetime, timedelta
from .rut import detectar_pais_extranjero
from .camara_comercio import _MESES

VIGENCIA_MAXIMA_DIAS_CB = PARAMETROS["vigencias_dias"]["certificacion_bancaria"]

# Catálogo de bancos conocidos — necesario porque no todos los formatos de
# certificación bancaria nombran el banco de forma explícita y estandarizada
# (ver limitación del documento real de Itaú, donde el nombre del banco no
# aparece en el texto salvo mencionado de pasada y con ruido de OCR).
# Los patrones toleran confusiones típicas de OCR (ej. "l" por "I").
#
# Los primeros 16 vienen de documentos reales de prueba. El resto se agregó a
# partir del registro oficial "Entidades Vigiladas" de la Superintendencia
# Financiera de Colombia (consultado 01-10-2026, 31 bancos con licencia activa
# a esa fecha) para no depender solo de la muestra de documentos disponible --
# sin esto, un banco real pero no visto antes en una prueba (ej. Lulo Bank,
# Revolut) quedaría con el campo "banco" en confianza 0 aunque su nombre
# aparezca tal cual en el documento. Estos bancos adicionales están tomados de
# una fuente oficial, no de un documento real propio -- quedan pendientes de
# confirmar contra una certificación bancaria real de cada uno.
BANCOS_CONOCIDOS_PATRONES = {
    "BANCOLOMBIA": r"\b(?:Bancolombia)\b",
    "ITAÚ": r"\b(?:[lI]ta[uú])\b",
    "DAVIVIENDA": r"\b(?:Davivienda)\b",
    "BBVA": r"\b(?:BBVA)\b",
    "BANCO DE BOGOTÁ": r"\b(?:Banco\s+de\s+Bogot[aá])\b",
    "BANCO POPULAR": r"\b(?:Banco\s+Popular)\b",
    "BANCO AGRARIO": r"\b(?:Banco\s+Agrario|Banagrario)\b",
    "AV VILLAS": r"\b(?:AV\s*Villas)\b",
    "BANCO CAJA SOCIAL": r"\b(?:Caja\s+Social)\b",
    "SCOTIABANK COLPATRIA": r"\b(?:Colpatria|Scotiabank)\b",
    "GNB SUDAMERIS": r"\b(?:GNB\s+Sudameris)\b",
    "BANCO FALABELLA": r"\b(?:Falabella)\b",
    "BANCO PICHINCHA": r"\b(?:Pichincha)\b",
    "BANCOOMEVA": r"\b(?:Bancoomeva)\b",
    "BANCO W": r"\b(?:\bBanco\s+W\b)\b",
    "CONFIAR": r"(?-i:\bCONFIAR\b)|\bConfiar\s+(?:Cooperativa|Coop)\b",
    # --- resto del registro oficial Superfinanciera (sin documento real de prueba aún) ---
    "CITIBANK": r"\b(?:Citibank)\b",
    "BANCO DE OCCIDENTE": r"\b(?:Banco\s+de\s+Occidente)\b",
    "DAVIBANK": r"\b(?:Davibank)\b",
    "BAN100": r"\b(?:Ban\s*100)\b",
    "BANCAMÍA": r"\b(?:Bancam[ií]a)\b",
    "FINANDINA": r"\b(?:Finandina)\b",
    "COOPCENTRAL": r"\b(?:Coopcentral)\b",
    "BANCO SANTANDER": r"\b(?:Banco\s+Santander)\b",
    "BANCO MUNDO MUJER": r"\b(?:Mundo\s+Mujer)\b",
    "MIBANCO": r"\b(?:\bMibanco\b)\b",
    "BANCO SERFINANZA": r"\b(?:Serfinanza)\b",
    "BANCO JP MORGAN": r"\b(?:J\.?P\.?\s*Morgan)\b",
    "LULO BANK": r"\b(?:Lulo\s*Bank)\b",
    "BANCO BTG PACTUAL": r"\b(?:BTG\s*Pactual)\b",
    "BANCO UNIÓN": r"\b(?:Banco\s+Uni[oó]n)\b",
    "BANCO CONTACTAR": r"\b(?:Banco\s+Contactar)\b",
    "REVOLUT": r"\b(?:Revolut)\b",
}

# Umbral de confianza de OCR a nivel de documento completo — mismo patrón
# usado para el RUT escaneado. Calibrado sobre solo 3 muestras reales (89.6,
# 87.7, 93.7 de confianza media) que en este caso resultaron todas "buenas"
# a nivel de documento completo: el problema real de estos 3 documentos no
# es legibilidad general, sino que la TABLA de producto (número de cuenta)
# se corrompe de forma localizada aunque el resto del texto salga limpio.
# Este umbral queda como piso de seguridad general, no como el mecanismo que
# resuelve el problema real de esta tabla — ver limitaciones.
OCR_CONFIANZA_MINIMA_DOCUMENTO_CB = PARAMETROS["ocr"]["confianza_minima_certificacion"]

# Frases conectoras conocidas entre el nombre del titular y la identificación
# — 5 bancos reales de prueba, 5 verbos/fórmulas distintas ("informar",
# "certificar", "hacemos constar", con o sin "nuestro cliente", y "que el
# (los) cliente(s)"). Se buscan como ancla para recortar el nombre, no como
# parte rígida de un único patrón — así una sexta variante de verbo no calza
# igual de mal que si todo dependiera de una sola frase exacta.
_CONECTORES_NOMBRE_CB = [
    r"se permite informar que",
    r"a solicitud del interesado informa que",
    r"hacemos constar que nuestro cliente",
    r"hacemos constar que",
    r"certificar que nuestro cliente",
    r"que el \(los\) cliente\(s\)",
    r"CERTIFICA\s*Que",
]

# Tipo + número de identificación del titular — se busca a partir del
# ÚLTIMO conector conocido (ver _CONECTORES_NOMBRE_CB), nunca desde el
# inicio del documento completo. Hallazgo real (sexto banco, BBVA): buscar
# en todo el documento encontraba primero el NIT del propio banco, impreso
# en su membrete ("BBVA COLOMBIA NIT 860.003.020-1") -- el titular quedaba
# identificado como el banco mismo, no como el cliente real, que aparece
# más abajo ("identificado(a) con número..."). Anclar la búsqueda a partir
# del conector evita mirar el membrete en absoluto.
#
# "Cédula" se acepta con o sin tilde y con o sin "de ciudadanía" (Banco de
# Bogotá la escribe completa; otros usan "C.C."/"CC"). "NI" (sin la T) se
# encontró en un quinto banco real -- un documento real, no una errata
# esperada, así que se agrega como alias de NIT. Se fuerza sensible a
# mayúsculas solo para esa alternativa ((?-i:NI)) porque "ni" en minúscula
# es una palabra común del español (conjunción) y con IGNORECASE habría
# generado falsos positivos en cualquier documento. "Número" a secas (sin
# NIT/CC/Cédula) es el otro hallazgo real de BBVA -- el documento no dice
# si es NIT o CC; se acepta como tipo ambiguo y se normaliza en
# _normalizar_tipo_doc_cb (ver ahí el razonamiento).
_PATRON_ID_CB = re.compile(
    r"\b(NIT|N\.I\.T\.|C\.?C\.?|C[ée]dula(?:\s+de\s+[Cc]iudadan[ií]a)?|(?-i:NI)|n[uú]mero)\b\.?\s*"
    r"(?:Nro\.?|n[uú]mero)?\s*[:\.]?\s*([\d][\d\.\s]{4,20}\d|\d{6,15})",
    re.IGNORECASE,
)


def _normalizar_tipo_doc_cb(texto_tipo):
    # "NI" (sin la T) es el alias real encontrado en un quinto banco -- también
    # cuenta como NIT, no como cédula.
    tipo_normalizado = texto_tipo.upper()
    if "NIT" in tipo_normalizado or tipo_normalizado == "NI":
        return "NIT"
    if "NUMERO" in tipo_normalizado or "N\u00daMERO" in tipo_normalizado:
        # BBVA (hallazgo real): el documento no dice si es NIT o CC, solo
        # "identificado(a) con número X". En la única muestra real con esta
        # redacción el titular es una persona jurídica (razón social con
        # "SAS"), que en Colombia no puede tener cédula -- se asume NIT. Si
        # algún día aparece un documento real de persona natural con esta
        # misma redacción ambigua, esta regla quedaría mal calibrada para
        # ese caso y habría que distinguir por el nombre del titular.
        return "NIT"
    return "CC"


# Palabras que, en la razón social del titular, indican una persona jurídica. Con «número» a secas como tipo de
# identificación, solo con una de ellas se asume NIT; si no, el tipo queda AMBIGUO (una persona natural también
# podría estar «identificada con número ...»).
_PALABRAS_PERSONA_JURIDICA_CB = {
    "SAS", "SA", "LTDA", "LIMITADA", "SCA", "SCS", "EU", "CIA", "FUNDACION", "CORPORACION", "COOPERATIVA",
    "ASOCIACION", "SOCIEDAD", "CONSORCIO",
}


def _parece_persona_juridica_cb(nombre):
    normal = (nombre or "").upper().replace("Ó", "O").replace(".", "").replace(",", " ")
    palabras = set(normal.split())
    return bool(palabras & _PALABRAS_PERSONA_JURIDICA_CB) or " S EN C" in f" {normal} "


def _es_numero_de_cuenta_cb(texto, m):
    """True si el «número» que captó el patrón de identificación en realidad acompaña a la palabra cuenta o producto."""
    if not re.match(r"n[uú]mero", m.group(1), re.IGNORECASE):
        return False
    antes = texto[max(0, m.start() - 60):m.start()]
    despues = texto[m.end():m.end() + 40]
    return bool(re.search(r"(?:cuenta|producto)[^.\n]{0,40}$", antes, re.IGNORECASE)
                or re.match(r"\s*(?:de\s+(?:la\s+|su\s+)?)?(?:cuenta|producto)", despues, re.IGNORECASE))


def _extraer_nombre_identificacion_cb(texto):
    """
    Calibrado contra 7 certificaciones bancarias reales de 4 bancos con
    plantillas muy distintas (Bancolombia, Itaú, Banco de Bogotá,
    Davivienda, BBVA). En vez de un único patrón rígido "conector + nombre +
    identificado(a) con + tipo + número" (que solo cubría Bancolombia/Itaú
    y fallaba por completo en Banco de Bogotá y Davivienda, con verbos y
    conectores distintos), se separan las dos partes:
      1) localizar el ÚLTIMO conector conocido (_CONECTORES_NOMBRE_CB) y
         buscar tipo+número de identificación SOLO a partir de ahí -- nunca
         desde el inicio del documento completo (ver nota en _PATRON_ID_CB:
         buscar en todo el documento puede encontrar primero un NIT que no
         es del cliente, ej. el del propio banco impreso en su membrete);
      2) tomar el nombre como el texto entre ese conector y la
         identificación, recortando cualquier cola tipo "identificado(a)
         con..." o "... con" (Davivienda ni siquiera usa la palabra
         "identificado").
    """
    patron_conectores = "|".join(_CONECTORES_NOMBRE_CB)
    conectores = list(re.finditer(patron_conectores, texto, re.IGNORECASE))
    inicio = conectores[-1].end() if conectores else 0

    m = None
    for candidato in _PATRON_ID_CB.finditer(texto, inicio):
        if _es_numero_de_cuenta_cb(texto, candidato):
            continue
        m = candidato
        break
    if not m:
        return None, None, None
    tipo_doc = _normalizar_tipo_doc_cb(m.group(1))
    numero = re.sub(r"\D", "", m.group(2))

    nombre_candidato = texto[inicio:m.start()].replace("\n", " ")
    # cortar desde "identificad..." (identificado/identificada/identificado(a))
    # hasta el final, y si no aparece esa palabra (caso Davivienda), cortar
    # al menos un "con" colgante justo antes de la identificación.
    nombre_candidato = re.sub(r",?\s*identificad.*$", "", nombre_candidato,
                               flags=re.IGNORECASE | re.DOTALL)
    nombre_candidato = re.sub(r"\s+con\s*$", "", nombre_candidato, flags=re.IGNORECASE)
    nombre_candidato = " ".join(nombre_candidato.split()).strip(" ,.")

    if re.match(r"n[uú]mero", m.group(1), re.IGNORECASE) and not _parece_persona_juridica_cb(nombre_candidato):
        tipo_doc = "AMBIGUO"
    return (nombre_candidato or None), tipo_doc, numero


def _extraer_banco(texto):
    """
    Busca primero en el catálogo de bancos conocidos (en todo el documento) y
    solo si ninguno calza cae a la plantilla explícita de Bancolombia ("{BANCO}
    se permite informar..."), devolviendo lo que haya capturado tal cual.

    Bug real encontrado con 2 certificaciones Bancolombia reales (NIT
    900150015 y una segunda persona natural): el documento dice literalmente
    "Bancolombia S.A. se permite informar...", así que probar la plantilla
    primero devolvía el texto crudo "BANCOLOMBIA S.A." en vez del nombre
    canónico "BANCOLOMBIA" que sí devuelve el catálogo -- dos certificaciones
    reales del mismo banco quedaban con valores distintos en el campo "banco",
    lo cual es justo lo que el ERP no puede tener (necesita un identificador de
    banco consistente, no texto libre que varía según cómo redactó cada carta).
    Probar el catálogo primero normaliza cualquier variante conocida (con o sin
    "S.A.", mayúsculas, etc.) a un único nombre canónico; la plantilla queda
    como respaldo solo para un banco que use esta frase pero todavía no esté en
    el catálogo (ej. Itaú no la usa en absoluto, así que nunca pasaba por aquí).

    El nombre del banco y "se permite informar" siempre quedan en la MISMA
    línea física del documento real (el saludo "A quien pueda interesar"
    está en la línea anterior) — se usa un espacio literal, no \\s, para que
    la captura no cruce el salto de línea y arrastre el saludo previo.
    """
    # Gana el banco que aparece primero en el documento (el membrete o el encabezado), no el primero del
    # diccionario: un banco nombrado en un pie legal no debe ganarle al del encabezado.
    coincidencias = []
    for nombre_canonico, patron in BANCOS_CONOCIDOS_PATRONES.items():
        m = re.search(patron, texto, re.IGNORECASE)
        if m:
            coincidencias.append((m.start(), nombre_canonico))
    if coincidencias:
        return min(coincidencias)[1]
    m = re.search(r"([A-ZÁÉÍÓÚÑa-z\. ]{2,40}?) se permite informar", texto)
    if m:
        return " ".join(m.group(1).split()).upper()
    return None


_PATRON_FECHA_TEXTO_EXTENDIDA = re.compile(
    r"d[ií]a\s+(\d{1,2})\s+del\s+mes\s+de\s+(\w+)\s+del\s+a[ñn]o\s+(\d{4})",
    re.IGNORECASE,
)
_PATRON_FECHA_TEXTO_SIMPLE = re.compile(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", re.IGNORECASE)
_PATRON_FECHA_NUMERICA = re.compile(r"\b(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})\b")


def _primera_fecha_en(fragmento):
    m = _PATRON_FECHA_TEXTO_EXTENDIDA.search(fragmento)
    if m:
        mes = _MESES.get(m.group(2).lower())
        if mes:
            return datetime(int(m.group(3)), mes, int(m.group(1)))

    m = _PATRON_FECHA_TEXTO_SIMPLE.search(fragmento)
    if m:
        mes = _MESES.get(m.group(2).lower())
        if mes:
            return datetime(int(m.group(3)), mes, int(m.group(1)))

    m = _PATRON_FECHA_NUMERICA.search(fragmento)
    if m:
        try:
            return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None

    return None


def _extraer_fecha_expedicion_cb(texto):
    """
    Calibrado contra 6 documentos reales con 3 formatos de fecha distintos:
      - "D de MES de AAAA" (Bancolombia, Itaú) — ej. "13 de agosto de 2026".
      - "el día D del mes de MES del año AAAA" (Banco de Bogotá) — mismo
        formato pero con "del mes"/"del año" intercalados, que la versión
        simple no reconocía.
      - Numérico DD/MM/AAAA (Davivienda) — ej. "26/08/2026", casi siempre en
        el encabezado ("CHIA, CUNDINAMARCA, 26/08/2026").

    Hallazgo con un documento real adicional (quinto formato de banco): el
    supuesto original — "la fecha de expedición siempre aparece antes que
    cualquier otra fecha en la carta" — NO se cumple en todos los formatos. Un
    documento real trae primero "Fecha de apertura: 8 de Septiembre de 2018"
    (la apertura de la cuenta, años atrás) y solo hasta el final la fecha de
    expedición real, junto a la frase "esta constancia se expide ... el día
    [fecha]". Tomar la primera fecha del documento habría devuelto 2018 en vez
    de la fecha real de expedición.

    Por eso ahora se busca primero una fecha dentro de una ventana de 200
    caracteres después de la palabra "expide"/"expedición" (ancla de alta
    confianza cuando existe) y solo si no aparece se cae al comportamiento
    anterior — probar las 3 patrones en todo el documento y tomar la primera
    coincidencia, que sigue siendo correcto para los formatos que no
    mencionan "expide" explícitamente. Verificado contra los 8 certificados
    bancarios reales del proyecto: solo 2 contienen "expide" -- uno es este
    hallazgo, el otro (Banco de Bogotá) ya daba la fecha correcta con ambos
    métodos, así que no cambia su resultado.
    """
    m_ancla = re.search(r"expid\w*", texto, re.IGNORECASE)
    if m_ancla:
        fecha = _primera_fecha_en(texto[m_ancla.start():m_ancla.start() + 200])
        if fecha:
            return fecha

    return _primera_fecha_en(texto)


def _extraer_producto_bancario(texto):
    """
    Tipo de cuenta: búsqueda literal de "cuenta corriente"/"cuenta de
    ahorros" — funcionó en 2 de los 3 documentos reales; en el tercero
    (OCR más corrupto) ni siquiera esa frase se pudo reconocer.

    Número de cuenta: SOLO se acepta un número que aparezca justo después
    de la palabra "Corriente"/"Ahorros" en el texto (ancla al tipo de
    cuenta) — de lo contrario, en documentos donde la celda de número de
    producto se perdió en el OCR, el primer número disponible después del
    tipo de cuenta suele ser en realidad la FECHA DE APERTURA (ej.
    "2014/10/17"), no el número de cuenta. Anclar al tipo de cuenta y
    exigir un mínimo de 6 dígitos contiguos evita capturar fragmentos de
    fecha (2014, 10, 17 por separado, ninguno llega a 6 dígitos) como si
    fueran el número de cuenta — se prefiere reportar "no encontrado" a
    inventar un número.

    Bug real encontrado con un cuarto documento de Davivienda: el tope
    máximo de dígitos (15, elegido sin un caso real que lo necesitara más
    largo) truncaba en silencio un número de cuenta real de 16 dígitos
    ("0771234509876543" quedaba en "077123450987654", sin ningún error ni
    advertencia) — peor que "no encontrado", porque un número de cuenta
    incorrecto presentado con confianza alta es un dato dañado que parece
    válido. Se subió el tope a 20 dígitos (cubre los formatos largos
    conocidos en Colombia) sin perder la discriminación contra fechas, que
    ya la da el mínimo de 6.
    """
    # re.IGNORECASE es necesario aquí: Davivienda escribe el producto en
    # MAYÚSCULA SOSTENIDA ("CUENTA DE AHORROS DAMAS") — sin esta bandera,
    # "[Aa]horros?" no matchea "AHORROS" (solo la primera letra tenía
    # flexibilidad de mayúscula/minúscula, el resto del patrón era literal
    # en minúscula) y el campo salía vacío incluso con texto nativo limpio.
    tipo_cuenta = None
    if re.search(r"cuenta\s*corriente", texto, re.IGNORECASE):
        tipo_cuenta = "CUENTA_CORRIENTE"
    elif re.search(r"cuenta\s*(?:de)?\s*ahorros?", texto, re.IGNORECASE):
        tipo_cuenta = "CUENTA_AHORROS"

    # Ancla al tipo de cuenta y exige 6-20 dígitos contiguos para no
    # capturar una fecha de apertura como si fuera el número de cuenta (ver
    # docstring de la función) — tolera un nombre de producto propietario
    # de por medio (ej. "Cuenta de Ahorros LibreAhorro No. 000123456").
    numero_cuenta = None
    m = re.search(r"(?:corriente|ahorros?)\D{0,25}?(\d{6,20})", texto, re.IGNORECASE)
    if m:
        numero_cuenta = m.group(1)

    return tipo_cuenta, numero_cuenta


def validar_vigencia_certificacion_bancaria(fecha_expedicion, fecha_referencia=None):
    """Regla BLOQUEANTE (ficha 1.1), política de la organización: vigente si expedición <= 30 días — mismo límite que Cámara de Comercio."""
    if not fecha_expedicion:
        return {"vigente": None, "dias_transcurridos": None,
                "motivo": "No se encontró la fecha de expedición del certificado"}
    fecha_ref = fecha_referencia if fecha_referencia is not None else datetime.now()
    if not hasattr(fecha_ref, "hour"):  # una fecha sin hora (date) se toma a medianoche
        fecha_ref = datetime(fecha_ref.year, fecha_ref.month, fecha_ref.day)
    dias = (fecha_ref - fecha_expedicion).days
    if dias < 0:
        return {
            "vigente": None, "dias_transcurridos": dias,
            "limite_dias": VIGENCIA_MAXIMA_DIAS_CB,
            "motivo": ("La fecha de expedición es posterior a la fecha actual — probable error "
                       "de lectura, no una fecha real. Revisar manualmente."),
        }
    return {
        "vigente": dias <= VIGENCIA_MAXIMA_DIAS_CB,
        "dias_transcurridos": dias,
        "limite_dias": VIGENCIA_MAXIMA_DIAS_CB,
    }

def parsear_certificacion_bancaria(texto, fuente="nativo", fecha_referencia=None):
    """
    Calibrado contra 6 certificaciones bancarias reales de 4 bancos
    distintos: Bancolombia (3, escaneadas y nativa), Itaú (1, escaneada),
    Banco de Bogotá (1, nativa) y Davivienda (1, nativa). Cada banco redacta
    la carta con su propia plantilla (verbo, orden de campos, mayúsculas) —
    ver _extraer_nombre_identificacion_cb, _extraer_fecha_expedicion_cb y
    _extraer_producto_bancario para el detalle de qué variante resuelve cada
    una.
    """
    r = {"campos": {}, "advertencias": []}

    def campo(nombre, valor, categoria, confianza):
        r["campos"][nombre] = {"valor": valor, "categoria": categoria,
                                "confianza": confianza, "fuente": fuente}

    nombre, tipo_doc, numero_doc = _extraer_nombre_identificacion_cb(texto)
    conf_base = 0.85 if fuente == "nativo" else 0.6
    campo("nombre_titular", nombre, "A", conf_base if nombre else 0.0)
    campo("tipo_identificacion_titular", tipo_doc, "A",
          0.0 if not tipo_doc else (round(conf_base * 0.5, 2) if tipo_doc == "AMBIGUO" else conf_base))
    campo("numero_identificacion_titular", numero_doc, "A", conf_base if numero_doc else 0.0)
    if not nombre:
        r["advertencias"].append("No se pudo extraer nombre/identificación del titular del texto reconocido.")

    banco = _extraer_banco(texto)
    campo("banco", banco, "A", conf_base if banco else 0.0)
    if not banco:
        r["advertencias"].append("No se pudo identificar el banco (no coincide con ninguna plantilla ni catálogo conocido).")

    fecha_exp = _extraer_fecha_expedicion_cb(texto)
    campo("fecha_expedicion", fecha_exp.strftime("%d-%m-%Y") if fecha_exp else None,
          "A", conf_base if fecha_exp else 0.0)
    r["vigencia"] = validar_vigencia_certificacion_bancaria(fecha_exp, fecha_referencia)
    if not fecha_exp:
        r["advertencias"].append("No se pudo extraer la fecha de expedición.")

    tipo_cuenta, numero_cuenta = _extraer_producto_bancario(texto)
    campo("tipo_cuenta", tipo_cuenta, "B", round(conf_base - 0.1, 2) if tipo_cuenta else 0.0)
    campo("numero_cuenta", numero_cuenta, "B", round(conf_base - 0.2, 2) if numero_cuenta else 0.0)
    if not numero_cuenta:
        r["advertencias"].append(
            "No se pudo leer el número de cuenta con confianza — la tabla de producto es la parte "
            "más propensa a corromperse en el OCR de este tipo de documento; requiere confirmación "
            "manual contra el documento (ver limitaciones)."
        )

    return r

# =====================================================================
# VALIDACIÓN DEL TIPO DE DOCUMENTO (C6, 16 nov 2026)
# =====================================================================
# Igual que el certificado de cámara, la certificación bancaria rechaza lo que no parece serlo. Antes aceptaba un RUT, un
# certificado de cámara y documentos de otro tipo (Tabla G10 y ensayo de la Tabla G2). Dos reglas generales:
#   - en cualquier fuente, se rechaza el documento que trae el encabezado de otro tipo (formulario del RUT o certificado de
#     existencia y representación legal);
#   - en PDF con texto, además, se rechaza el que no trae el vocabulario de una cuenta bancaria (cuenta o cta., y ahorros o
#     corriente). Con OCR esta segunda regla no se aplica: un escaneo puede romper esas palabras y se rechazaría una
#     certificación válida.
import unicodedata as _unicodedata_cb

_ENCABEZADOS_DE_OTRO_TIPO_CB = ("registro unico tributario", "existencia y representacion legal")


def _sin_tildes_cb(texto):
    texto = _unicodedata_cb.normalize("NFD", (texto or "").lower())
    return "".join(c for c in texto if _unicodedata_cb.category(c) != "Mn")


def validar_tipo_certificacion(texto, fuente="nativo"):
    """None si el texto puede ser una certificación bancaria; si no, el resultado DOCUMENTO_NO_VALIDO."""
    plano = _sin_tildes_cb(texto)
    otro_tipo = any(m in plano for m in _ENCABEZADOS_DE_OTRO_TIPO_CB)
    sin_cuenta = (fuente == "nativo"
                  and not (re.search(r"\bcuenta\b|\bcta\b", plano) and re.search(r"ahorro|corriente", plano)))
    if not (otro_tipo or sin_cuenta):
        return None
    return {
        "estado": "DOCUMENTO_NO_VALIDO",
        "motivo_bloqueo": "no_es_certificacion_bancaria",
        "mensaje_usuario": (
            "El documento no parece ser una certificación bancaria "
            + ("(trae el encabezado de otro tipo de documento)" if otro_tipo
               else "(no menciona una cuenta de ahorros ni una cuenta corriente)")
            + ". Verifique que cargó el archivo correcto."
        ),
    }


# =====================================================================
# ORQUESTADOR
# =====================================================================

def extraer_certificacion_bancaria(pdf_path, dpi=300, fecha_referencia=None):
    """
    Igual patrón que extraer_rut/extraer_camara_comercio: distingue archivo
    protegido con contraseña de archivo corrupto. A diferencia de RUT y
    Cámara de Comercio (donde el PDF nativo fue el primer escenario
    calibrado), aquí las 3 muestras reales disponibles son las 3
    escaneadas — el camino OCR es el único calibrado contra un documento
    real por ahora; el camino nativo reutiliza los mismos patrones de texto
    sin haberlos confirmado contra una muestra nativa real.
    """
    import pdfplumber
    from pdfplumber.utils.exceptions import PdfminerException

    try:
        with pdfplumber.open(pdf_path) as pdf:
            paginas = [(p.extract_text() or "") for p in pdf.pages]
    except PdfminerException as e:
        causa_original = e.args[0] if e.args else None
        if type(causa_original).__name__ == "PDFPasswordIncorrect":
            return {
                "archivo": pdf_path,
                "estado": "BLOQUEADO",
                "motivo_bloqueo": "archivo_protegido_con_contrasena",
                "mensaje_usuario": (
                    "El archivo PDF está protegido con contraseña y no puede procesarse. Debe "
                    "cargar nuevamente el documento sin protección para continuar con el trámite."
                ),
            }
        return {
            "archivo": pdf_path,
            "estado": "ERROR",
            "motivo_bloqueo": "archivo_no_procesable",
            "mensaje_usuario": "El archivo no pudo abrirse como PDF válido. Verifique el archivo y cárguelo nuevamente.",
            "detalle_tecnico": str(causa_original),
        }

    pais_extranjero = detectar_pais_extranjero(paginas[0] if paginas else "", zona="certificacion")
    if pais_extranjero:
        return {
            "archivo": pdf_path,
            "estado": "PAIS_NO_SOPORTADO",
            "pais_detectado": pais_extranjero,
            "mensaje_usuario": (
                f"Este documento menciona a {pais_extranjero}, no a Colombia. El proyecto "
                "solo procesa proveedores nacionales (Colombia) — no se puede procesar."
            ),
        }

    if paginas and len(paginas[0].strip()) >= 200:
        no_valido = validar_tipo_certificacion("\n".join(paginas), fuente="nativo")
        if no_valido:
            return dict(no_valido, archivo=pdf_path)
        resultado = {"archivo": pdf_path, "estado": "OK", "fuente": "nativo"}
        resultado.update(parsear_certificacion_bancaria(paginas[0], fuente="nativo", fecha_referencia=fecha_referencia))

        # Hallazgo con un documento real (Banco Caja Social, NIT 900150008-6): el nombre
        # del banco a veces solo aparece en el logo del membrete -- una imagen, no texto
        # -- aunque el resto de la carta tenga texto nativo completo y nunca mencione el
        # nombre del banco en ningún otro lugar del cuerpo. El camino nativo no ve
        # imágenes, así que el campo "banco" queda en None sin importar qué tan bueno sea
        # el catálogo de patrones. Si pasó eso, se hace un segundo intento dirigido SOLO a
        # este campo, vía OCR sobre la página completa (el logo incluido) -- sin descartar
        # el resto de los datos ya extraídos de forma nativa, que son más confiables.
        if resultado["campos"]["banco"]["valor"] is None:
            import pytesseract
            from pdf2image import convert_from_path

            paginas_img = convert_from_path(pdf_path, dpi=dpi)
            if paginas_img:
                texto_membrete = pytesseract.image_to_string(paginas_img[0], lang="spa", config="--psm 6")
                banco_ocr = _extraer_banco(texto_membrete)
                if banco_ocr:
                    resultado["campos"]["banco"] = {
                        "valor": banco_ocr, "categoria": "A", "confianza": 0.6, "fuente": "ocr_membrete",
                    }
                    resultado["advertencias"] = [
                        a for a in resultado["advertencias"] if "identificar el banco" not in a
                    ]
    else:
        import pytesseract
        from pdf2image import convert_from_path

        paginas_img = convert_from_path(pdf_path, dpi=dpi)
        if not paginas_img:
            return {"archivo": pdf_path, "estado": "ERROR", "mensaje_usuario": "No se pudo rasterizar el PDF."}
        imagen = paginas_img[0]
        data = pytesseract.image_to_data(imagen, lang="spa", config="--psm 6", output_type=pytesseract.Output.DICT)
        confs = [int(c) for c in data["conf"] if int(c) >= 0]
        confianza_doc = (sum(confs) / len(confs)) if confs else 0.0

        if confianza_doc < OCR_CONFIANZA_MINIMA_DOCUMENTO_CB:
            texto_crudo = pytesseract.image_to_string(imagen, lang="spa", config="--psm 6")
            return {
                "archivo": pdf_path,
                "estado": "OCR_BAJA_CONFIANZA",
                "confianza_ocr_documento": round(confianza_doc, 1),
                "umbral_minimo": OCR_CONFIANZA_MINIMA_DOCUMENTO_CB,
                "mensaje_usuario": (
                    "El documento escaneado tiene calidad de imagen insuficiente para extracción "
                    "automática confiable. Requiere digitación manual."
                ),
                "texto_ocr_crudo": texto_crudo,
            }

        texto = pytesseract.image_to_string(imagen, lang="spa", config="--psm 6")

        pais_extranjero = detectar_pais_extranjero(texto, zona="certificacion")
        if pais_extranjero:
            return {
                "archivo": pdf_path,
                "estado": "PAIS_NO_SOPORTADO",
                "pais_detectado": pais_extranjero,
                "confianza_ocr_documento": round(confianza_doc, 1),
                "mensaje_usuario": (
                    f"Este documento menciona a {pais_extranjero}, no a Colombia. El proyecto "
                    "solo procesa proveedores nacionales (Colombia) — no se puede procesar."
                ),
            }
        no_valido = validar_tipo_certificacion(texto, fuente="ocr")
        if no_valido:
            return dict(no_valido, archivo=pdf_path, confianza_ocr_documento=round(confianza_doc, 1))
        resultado = {
            "archivo": pdf_path, "estado": "OK", "fuente": "ocr",
            "confianza_ocr_documento": round(confianza_doc, 1),
        }
        resultado.update(parsear_certificacion_bancaria(texto, fuente="ocr", fecha_referencia=fecha_referencia))
        resultado["advertencias"].append(
            "Extracción vía OCR (documento escaneado): todos los campos tienen confianza reducida "
            "y deben confirmarse manualmente antes de actualizar el ERP."
        )

    vigencia = resultado.get("vigencia") or {}
    if vigencia.get("vigente") is False:
        resultado["estado"] = "RECHAZADO"
        resultado["motivo_bloqueo"] = "documento_vencido"
        resultado["mensaje_usuario"] = (
            f"La certificación bancaria tiene {vigencia['dias_transcurridos']} días desde su "
            f"expedición (máximo permitido: {vigencia['limite_dias']} días) — documento vencido, "
            "debe reemplazarse por uno actualizado."
        )

    return resultado
