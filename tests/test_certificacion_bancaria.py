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
