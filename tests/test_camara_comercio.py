# -*- coding: utf-8 -*-
"""
Pruebas del cruce RUT <-> Cámara de Comercio (regla bloqueante: mismo NIT).
Usa diccionarios ya "parseados" sintéticos en vez de PDFs reales, porque
esta función opera sobre el resultado de la extracción, no sobre texto.
"""
from idp_terceros.camara_comercio import cruzar_rut_camara_comercio


def _resultado_con_nit(nit):
    return {"campos": {"nit": {"valor": nit}}}


def test_sin_camara_de_comercio_no_bloquea():
    resultado = cruzar_rut_camara_comercio(_resultado_con_nit("900150015"), None)
    assert resultado["aplica"] is False


def test_nit_coincide():
    rut_res = _resultado_con_nit("900150015")
    cc_res = _resultado_con_nit("900150015")
    resultado = cruzar_rut_camara_comercio(rut_res, cc_res)
    assert resultado["aplica"] is True
    assert resultado["coincide"] is True
    assert resultado["estado"] == "OK"


def test_nit_no_coincide_se_rechaza():
    rut_res = _resultado_con_nit("900150015")
    cc_res = _resultado_con_nit("800111222")
    resultado = cruzar_rut_camara_comercio(rut_res, cc_res)
    assert resultado["coincide"] is False
    assert resultado["estado"] == "RECHAZADO"
    assert resultado["mensaje_usuario"] is not None


def test_falta_nit_en_alguno_de_los_dos():
    rut_res = _resultado_con_nit(None)
    cc_res = _resultado_con_nit("900150015")
    resultado = cruzar_rut_camara_comercio(rut_res, cc_res)
    assert resultado["coincide"] is None
