# -*- coding: utf-8 -*-
"""
Pruebas de las funciones de validación puras del extractor de RUT
(no requieren PDFs reales — usan solo texto sintético/códigos).
"""
from idp_terceros import rut


# ---------------------------------------------------------------------
# validar_tipo_documento — casos por contexto (hallazgo del cruce contra
# el instructivo DIAN IN-CAC-0237: 31/33/43/61 son válidos para
# representantes/socios pero NO para la casilla 25 del titular).
# ---------------------------------------------------------------------

def test_tipo_documento_valido_sin_contexto():
    resultado = rut.validar_tipo_documento("13")  # cédula de ciudadanía
    assert resultado["valido"] is True


def test_tipo_documento_31_invalido_en_casilla_25():
    resultado = rut.validar_tipo_documento("31", contexto="casilla_25")
    assert resultado["valido"] is False
    assert "casilla 25" in resultado["advertencia"]


def test_tipo_documento_31_valido_sin_contexto_casilla_25():
    # El mismo código sí es válido para representantes/socios (casillas 100/111)
    resultado = rut.validar_tipo_documento("31")
    assert resultado["valido"] is True


def test_tipo_documento_obsoleto():
    codigo_obsoleto = next(iter(rut.CODIGOS_TIPO_DOCUMENTO_OBSOLETOS))
    resultado = rut.validar_tipo_documento(codigo_obsoleto)
    assert resultado["valido"] is False
    assert "ya no está habilitado" in resultado["advertencia"]


def test_tipo_documento_no_reconocido():
    resultado = rut.validar_tipo_documento("999")
    assert resultado["valido"] is False
    assert resultado["descripcion"] is None


def test_tipo_documento_representante_11_y_12_invalidos():
    for codigo in rut.CODIGOS_TIPO_DOCUMENTO_NO_VALIDOS_REPRESENTANTE:
        resultado = rut.validar_tipo_documento(codigo, contexto="representante")
        assert resultado["valido"] is False


# ---------------------------------------------------------------------
# detectar_pais_extranjero — regla del proyecto: solo proveedores
# nacionales (Colombia); documentos de otros países no se procesan.
# ---------------------------------------------------------------------

def test_detecta_documento_mexicano():
    texto = "Estados Unidos Mexicanos - Registro Federal de Contribuyentes, CURP: ABCD800101HDFXXX01"
    assert rut.detectar_pais_extranjero(texto) == "MÉXICO"


def test_no_detecta_pais_en_texto_colombiano():
    texto = "República de Colombia - Dirección de Impuestos y Aduanas Nacionales - RUT"
    assert rut.detectar_pais_extranjero(texto) is None


def test_no_detecta_falso_positivo_en_texto_vacio():
    assert rut.detectar_pais_extranjero("") is None


# ---------------------------------------------------------------------
# calcular_dv_nit — dígito de verificación oficial DIAN
# ---------------------------------------------------------------------

def test_calcular_dv_nit_caso_conocido():
    # 900150015 -> DV 8 (algoritmo oficial DIAN, módulo 11 con pesos primos)
    assert rut.calcular_dv_nit("900150015") == 8


# ---------------------------------------------------------------------
# Catálogo de estado actual (casilla 89) — consistencia estructural
# ---------------------------------------------------------------------

def test_codigos_riesgo_disolucion_estan_en_el_catalogo():
    for codigo in rut.CODIGOS_ESTADO_RIESGO_DISOLUCION:
        assert codigo in rut.CATALOGO_ESTADO_ACTUAL, (
            f"El código de riesgo '{codigo}' no existe en CATALOGO_ESTADO_ACTUAL — "
            "revisar CODIGOS_ESTADO_RIESGO_DISOLUCION."
        )


def test_catalogo_estado_actual_no_esta_vacio():
    assert len(rut.CATALOGO_ESTADO_ACTUAL) == 114


# ---------------------------------------------------------------------
# validar_vigencia_rut — regla bloqueante: RUT vencido si supera 90 días
# ---------------------------------------------------------------------

def test_vigencia_rut_sin_fecha():
    resultado = rut.validar_vigencia_rut(None)
    assert resultado["vigente"] is None


def test_vigencia_rut_reciente():
    from datetime import datetime, timedelta

    hoy = datetime.now()
    hace_10_dias = (hoy - timedelta(days=10)).strftime("%d-%m-%Y")
    resultado = rut.validar_vigencia_rut(hace_10_dias, fecha_referencia=hoy)
    assert resultado["vigente"] is True


def test_vigencia_rut_vencido():
    from datetime import datetime, timedelta

    hoy = datetime.now()
    hace_100_dias = (hoy - timedelta(days=100)).strftime("%d-%m-%Y")
    resultado = rut.validar_vigencia_rut(hace_100_dias, fecha_referencia=hoy)
    assert resultado["vigente"] is False
