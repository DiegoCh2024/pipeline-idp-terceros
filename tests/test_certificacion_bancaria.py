# -*- coding: utf-8 -*-
"""
Pruebas del extractor de certificación bancaria. No existía un archivo
dedicado para este módulo -- se agrega ahora, a partir de dos bugs reales
encontrados con un quinto formato de banco (texto sintético reconstruido
sobre la misma estructura, nunca el documento real ni datos de un
proveedor real).
"""
from idp_terceros import certificacion_bancaria as cb


# ---------------------------------------------------------------------
# _extraer_nombre_identificacion_cb
# ---------------------------------------------------------------------

def test_formato_clasico_se_permite_informar():
    texto = (
        "BANCOLOMBIA se permite informar que JUAN CARLOS PEREZ GOMEZ "
        "identificado con C.C. 123456789 tiene los siguientes productos..."
    )
    nombre, tipo_doc, numero = cb._extraer_nombre_identificacion_cb(texto)
    assert nombre == "JUAN CARLOS PEREZ GOMEZ"
    assert tipo_doc == "CC"
    assert numero == "123456789"


def test_formato_nuevo_con_ni_sin_t_y_conector_cliente():
    """
    Bug real encontrado: un quinto formato de banco usa "NI" (sin la T) en vez
    de "NIT", con el conector "Que el (los) cliente(s)". Antes esto devolvía
    (None, None, None) -- ni siquiera el tipo+número de identificación se
    reconocía, así que tampoco había nombre que extraer.
    """
    texto = (
        "HACE CONSTAR:\n"
        "Que el (los) cliente(s)\n"
        "EMPRESA DE PRUEBA SAS Identificado con NI 900000111\n"
        "Actualmente tiene(n) el producto Cuenta Ahorros..."
    )
    nombre, tipo_doc, numero = cb._extraer_nombre_identificacion_cb(texto)
    assert nombre == "EMPRESA DE PRUEBA SAS"
    assert tipo_doc == "NIT"
    assert numero == "900000111"


def test_ni_minuscula_como_conjuncion_no_genera_falso_positivo():
    """
    "NI" solo se reconoce en mayúscula (ver (?-i:NI) en _PATRON_ID_CB) -- en
    minúscula es la conjunción española común ("ni uno ni otro"), y con
    IGNORECASE habría generado falsos positivos en cualquier documento.
    Este texto no tiene ningún NIT/CC real, solo la palabra "ni" seguida
    casualmente de dígitos en otro contexto (un número de folio, no una
    identificación) -- no debe reconocerse como tipo+número de documento.
    """
    texto = "El trámite no aplica ni 12345 veces ni ninguna otra, sin identificación de por medio."
    nombre, tipo_doc, numero = cb._extraer_nombre_identificacion_cb(texto)
    assert tipo_doc is None
    assert numero is None


def test_sin_identificacion_reconocible_devuelve_none():
    texto = "Un texto cualquiera sin ningún dato de identificación reconocible."
    assert cb._extraer_nombre_identificacion_cb(texto) == (None, None, None)


def test_no_confunde_el_nit_del_banco_en_el_membrete_con_el_del_cliente():
    """
    Bug real encontrado con un sexto banco (BBVA): el membrete imprime el NIT del propio
    banco ("BBVA COLOMBIA\\nNIT 860.003.020-1") antes de llegar al cliente real, más abajo
    en el texto ("identificado(a) con número ..."). Buscar el patrón de identificación en
    todo el documento encontraba el NIT del banco primero -- el titular quedaba "BBVA
    COLOMBIA" en vez del cliente real. Corregido anclando la búsqueda a partir del último
    conector conocido, que nunca aparece antes del membrete.
    """
    texto = (
        "BBVA COLOMBIA\n"
        "NIT 860.003.020-1\n\n"
        "CERTIFICA\n\n"
        "Que EMPRESA SINTETICA GAMMA SAS identificado(a) con número 800.123.123 se encuentra\n"
        "vinculado(a) a nuestra entidad a través de la Cuenta Corriente No 00770141000100010123\n"
        "aperturada el 26 de junio de 2002, cuenta activa.\n"
    )
    nombre, tipo_doc, numero = cb._extraer_nombre_identificacion_cb(texto)
    assert nombre == "EMPRESA SINTETICA GAMMA SAS"
    assert tipo_doc == "NIT"
    assert numero == "800123123"


def test_numero_sin_tipo_especificado_se_normaliza_a_nit():
    """Mismo hallazgo de BBVA, aislado: el documento no dice "NIT" ni "CC", solo "número" --
    se asume NIT porque en la única muestra real con esta redacción el titular es una
    persona jurídica (razón social con "SAS"), que no puede tener cédula."""
    assert cb._normalizar_tipo_doc_cb("número") == "NIT"
    assert cb._normalizar_tipo_doc_cb("NÚMERO") == "NIT"


# ---------------------------------------------------------------------
# _extraer_fecha_expedicion_cb
# ---------------------------------------------------------------------

def test_fecha_prioriza_contexto_de_expide_sobre_fecha_anterior():
    """
    Bug real: un documento trae primero "Fecha de apertura: 8 de Septiembre
    de 2018" (fecha de apertura de la cuenta, irrelevante para vigencia) y
    solo al final la fecha real de expedición, junto a "se expide". Tomar la
    primera fecha del documento completo habría devuelto 2018 en vez de la
    fecha real.
    """
    texto = (
        "Fecha de apertura: 8 de Septiembre de 2018\n"
        "Esta constancia se expide con destino a QUIEN INTERESE, "
        "el día Jueves, 01 de Octubre de 2026."
    )
    fecha = cb._extraer_fecha_expedicion_cb(texto)
    assert (fecha.year, fecha.month, fecha.day) == (2026, 10, 1)


def test_fecha_sin_palabra_expide_usa_la_primera_fecha_del_documento():
    """Comportamiento preexistente, sin cambios: si no aparece "expide" en
    ninguna parte, se sigue tomando la primera fecha reconocida (funciona
    para los formatos ya calibrados que no usan esa palabra)."""
    texto = "Certificación expedida el 13 de agosto de 2026 con destino a quien interese."
    fecha = cb._extraer_fecha_expedicion_cb(texto)
    assert (fecha.year, fecha.month, fecha.day) == (2026, 8, 13)


def test_fecha_formato_extendido_banco_de_bogota():
    texto = "Se expide en Bogotá el día 14 del mes de Septiembre del año 2026 con destino a..."
    fecha = cb._extraer_fecha_expedicion_cb(texto)
    assert (fecha.year, fecha.month, fecha.day) == (2026, 9, 14)


def test_fecha_formato_numerico():
    texto = "CHIA, CUNDINAMARCA, 26/08/2026"
    fecha = cb._extraer_fecha_expedicion_cb(texto)
    assert (fecha.year, fecha.month, fecha.day) == (2026, 8, 26)


# ---------------------------------------------------------------------
# parsear_certificacion_bancaria — integración de los dos fixes juntos
# ---------------------------------------------------------------------

def test_parsear_formato_nuevo_extrae_titular_y_fecha_correctos():
    texto = (
        "HACE CONSTAR:\n"
        "Que el (los) cliente(s)\n"
        "EMPRESA DE PRUEBA SAS Identificado con NI 900000111\n"
        "Actualmente tiene(n) el producto Cuenta Ahorros, radicado(a) en la oficina CENTRO\n"
        "Cuenta de Ahorros\n"
        "Número: 12345678901\n"
        "Fecha de apertura: 8 de Septiembre de 2018\n"
        "Estado: Cuenta activa\n"
        "Esta constancia se expide con destino a QUIEN INTERESE, "
        "el día Jueves, 01 de Octubre de 2026.\n"
    )
    r = cb.parsear_certificacion_bancaria(texto, fuente="nativo")
    assert r["campos"]["nombre_titular"]["valor"] == "EMPRESA DE PRUEBA SAS"
    assert r["campos"]["tipo_identificacion_titular"]["valor"] == "NIT"
    assert r["campos"]["numero_identificacion_titular"]["valor"] == "900000111"
    assert r["campos"]["fecha_expedicion"]["valor"] == "01-10-2026"


# ---------------------------------------------------------------------
# extraer_certificacion_bancaria — fallback de OCR dirigido al membrete
# cuando el banco solo aparece como logo (imagen), no como texto nativo.
# Bug real encontrado con un documento de Banco Caja Social: el cuerpo del
# texto nativo es completo (titular, cuenta, fecha de expedición), pero el
# nombre del banco no se menciona en ningún lado salvo el logo del
# membrete -- una imagen, invisible para la extracción nativa de texto.
# ---------------------------------------------------------------------

_TEXTO_NATIVO_SIN_NOMBRE_DE_BANCO = (
    "HACE CONSTAR:\n"
    "Que el (los) cliente(s)\n"
    "EMPRESA DE PRUEBA SAS Identificado con NI 900000111\n"
    "Actualmente tiene(n) el producto Cuenta Ahorros, radicado(a) en la oficina CENTRO\n"
    "ANDINO, con las siguientes características:\n"
    "Cuenta de Ahorros\n"
    "Número: 20000000001\n"
    "Fecha de apertura: 8 de Septiembre de 2018\n"
    "Estado: Cuenta activa\n"
    "Esta constancia se expide con destino a QUIEN INTERESE, realizada en la Oficina 0019\n"
    "VENECIA de la ciudad de BOGOTA, el día Jueves, 01 de Octubre de 2026.\n"
    "Cordialmente,\n"
    "Vicepresidencia de Banca Masiva\n"
)


class _PaginaFalsa:
    def __init__(self, texto):
        self._texto = texto

    def extract_text(self):
        return self._texto


class _PdfFalso:
    def __init__(self, paginas_texto):
        self.pages = [_PaginaFalsa(t) for t in paginas_texto]

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def test_banco_solo_en_logo_se_recupera_con_ocr_de_membrete(monkeypatch):
    import pdfplumber
    import pdf2image
    import pytesseract

    monkeypatch.setattr(pdfplumber, "open", lambda ruta: _PdfFalso([_TEXTO_NATIVO_SIN_NOMBRE_DE_BANCO]))
    monkeypatch.setattr(pdf2image, "convert_from_path", lambda ruta, dpi=300: ["imagen_falsa"])
    monkeypatch.setattr(
        pytesseract, "image_to_string",
        lambda imagen, lang=None, config=None: "Banco\nCaja Social\nSu banco amigo.",
    )

    # Fecha de referencia fija: la certificación de ejemplo es del 1 de octubre de 2026 y vence a los 30 días; sin ella la prueba
    # dependía del reloj y empezó a fallar en noviembre.
    from datetime import datetime
    r = cb.extraer_certificacion_bancaria("falso.pdf", fecha_referencia=datetime(2026, 10, 5))

    assert r["estado"] == "OK"
    assert r["fuente"] == "nativo"  # el resto de los campos se mantiene nativo
    assert r["campos"]["banco"]["valor"] == "BANCO CAJA SOCIAL"
    assert r["campos"]["banco"]["fuente"] == "ocr_membrete"
    assert r["campos"]["banco"]["confianza"] == 0.6
    assert not any("identificar el banco" in a for a in r["advertencias"])
    # el resto de los campos, extraídos de forma nativa, no se ve afectado
    assert r["campos"]["nombre_titular"]["valor"] == "EMPRESA DE PRUEBA SAS"


def test_banco_ya_en_texto_nativo_no_dispara_ocr_de_membrete(monkeypatch):
    import pdfplumber
    import pdf2image

    texto_con_banco = "BANCOLOMBIA se permite informar que " + _TEXTO_NATIVO_SIN_NOMBRE_DE_BANCO
    monkeypatch.setattr(pdfplumber, "open", lambda ruta: _PdfFalso([texto_con_banco]))

    def _convert_from_path_no_deberia_llamarse(*_args, **_kwargs):
        raise AssertionError("no debería intentarse OCR si el banco ya se identificó de forma nativa")

    monkeypatch.setattr(pdf2image, "convert_from_path", _convert_from_path_no_deberia_llamarse)

    r = cb.extraer_certificacion_bancaria("falso.pdf")

    assert r["campos"]["banco"]["valor"] == "BANCOLOMBIA"
    assert r["campos"]["banco"]["fuente"] == "nativo"


def test_extraer_banco_normaliza_sa_del_cuerpo_al_nombre_canonico():
    """
    Bug real encontrado con 2 certificaciones Bancolombia reales distintas: el documento
    dice literalmente "Bancolombia S.A. se permite informar...", y probar esa plantilla
    ANTES que el catálogo devolvía el texto crudo "BANCOLOMBIA S.A." en vez del nombre
    canónico "BANCOLOMBIA" que ya devuelve el catálogo -- dos certificaciones reales del
    mismo banco quedaban con valores de "banco" distintos entre sí, justo lo que el ERP no
    puede tener (necesita un identificador de banco consistente). Se corrigió probando el
    catálogo primero, dejando la plantilla solo como respaldo para un banco que la use pero
    aún no esté catalogado.
    """
    texto = "Bancolombia S.A. se permite informar que EMPRESA DE PRUEBA SAS identificado(a) con NIT 900000111..."
    assert cb._extraer_banco(texto) == "BANCOLOMBIA"


def test_numero_cuenta_largo_no_se_trunca():
    """
    Bug real encontrado con un cuarto documento de Davivienda: el tope máximo de dígitos del
    patrón (antes 15, elegido sin un caso real que lo necesitara más largo) truncaba en
    silencio un número de cuenta real de 16 dígitos -- "0771234509876543" quedaba en
    "077123450987654", sin ningún error ni advertencia. Peor que "no encontrado": un número
    de cuenta incorrecto presentado con confianza alta es un dato dañado que parece válido.
    """
    texto = (
        "Por medio de la presente hacemos constar que nuestro cliente EMPRESA DE PRUEBA SAS "
        "con NIT 900000111 posee en el Banco Davivienda:\n"
        "CUENTA CORRIENTE\n"
        "Número 0771234509876543\n"
        "Cordialmente,\nBANCO DAVIVIENDA"
    )
    _tipo, numero = cb._extraer_producto_bancario(texto)
    assert numero == "0771234509876543"


def test_banco_no_identificable_ni_en_texto_ni_en_ocr_mantiene_advertencia(monkeypatch):
    import pdfplumber
    import pdf2image
    import pytesseract

    monkeypatch.setattr(pdfplumber, "open", lambda ruta: _PdfFalso([_TEXTO_NATIVO_SIN_NOMBRE_DE_BANCO]))
    monkeypatch.setattr(pdf2image, "convert_from_path", lambda ruta, dpi=300: ["imagen_falsa"])
    monkeypatch.setattr(
        pytesseract, "image_to_string",
        lambda imagen, lang=None, config=None: "texto de membrete ilegible, sin ningún banco reconocible",
    )

    r = cb.extraer_certificacion_bancaria("falso.pdf")

    assert r["campos"]["banco"]["valor"] is None
    assert any("identificar el banco" in a for a in r["advertencias"])
