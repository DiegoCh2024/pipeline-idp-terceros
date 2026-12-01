# -*- coding: utf-8 -*-
"""La medición de tiempos se hizo con la versión 1 del prototipo y la exactitud se evalúa con la 2: se comprueba que, con los
documentos de la medición, las dos versiones dan la misma salida."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("equivalencia_versiones_t",
                                               os.path.join(RAIZ, "scripts", "evaluacion", "equivalencia_versiones.py"))
ev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ev)


def test_salidas_iguales_cuentan_como_identicas():
    a = {"MED-001_BANCO.pdf": {"estado": "OK", "campos": {"numero_cuenta": {"valor": "1"}}}}
    r = ev.comparar(a, {k: dict(v) for k, v in a.items()})
    assert r == {"documentos": 1, "identicos": 1, "distintos": []}


def test_una_diferencia_se_informa_por_documento():
    a = {"X_BANCO.pdf": {"estado": "OK"}, "Y_BANCO.pdf": {"estado": "OK"}}
    b = {"X_BANCO.pdf": {"estado": "OK"}, "Y_BANCO.pdf": {"estado": "DOCUMENTO_NO_VALIDO"}}
    r = ev.comparar(a, b)
    assert r["identicos"] == 1 and r["distintos"] == ["Y_BANCO.pdf"]


def test_un_documento_que_falta_en_una_version_es_distinto():
    r = ev.comparar({"X_BANCO.pdf": {"estado": "OK"}}, {})
    assert r["distintos"] == ["X_BANCO.pdf"]


def test_la_version_2_acepta_el_texto_de_una_certificacion_y_rechaza_un_rut():
    import sys
    sys.path.insert(0, os.path.join(RAIZ, "src"))
    from idp_terceros.certificacion_bancaria import validar_tipo_certificacion
    certificacion = "Banco Ejemplo certifica que el titular tiene una cuenta de ahorros número 123 activa."
    assert validar_tipo_certificacion(certificacion) is None
    rut = "Formulario del Registro Único Tributario. Cuenta de ahorros."
    assert validar_tipo_certificacion(rut)["estado"] == "DOCUMENTO_NO_VALIDO"
