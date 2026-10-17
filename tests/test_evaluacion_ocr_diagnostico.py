# -*- coding: utf-8 -*-
"""C1/M3: diagnóstico del OCR sobre escaneos y fotografías sintéticos (no es una calibración: no cambia ningún parámetro)."""
import importlib.util
import os
import re

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar():
    spec = importlib.util.spec_from_file_location(
        "diagnostico_ocr_sintetico_t", os.path.join(RAIZ, "scripts", "evaluacion", "diagnostico_ocr_sintetico.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


diag = _cargar()

NIT_SINTETICO = "123456789"   # relleno evidente, declarado en la lista blanca del escáner


def _tercero(codigo="SYN-0001", juridica=True):
    return {
        "codigo": codigo, "tipo_persona": "juridica" if juridica else "natural",
        "nit": NIT_SINTETICO, "dv": "3", "nombre": "Comercial Ejemplo S.A.S.",
        "titular": "Comercial Ejemplo S.A.S.", "id_titular": NIT_SINTETICO, "banco": "Banco Ficticio",
        "tipo_cuenta": "AHORROS", "numero_cuenta": "0123456789",
        "archivos": {f"{doc}_{modo}": "x.pdf" for modo in ("escaneo", "foto")
                     for doc in ("rut", "camara", "certificacion_bancaria")},
    }


def _rut_ok(**cambios):
    r = {"estado": "OK_OCR", "tipo_persona": "juridica",
         "campos": {"nit": {"valor": NIT_SINTETICO}, "dv": {"valor": "3"},
                    "razon_social": {"valor": "COMERCIAL EJEMPLO S.A.S."}}}
    r.update(cambios)
    return r


def _banco_ok():
    return {"estado": "OK", "confianza_ocr_documento": 94.0,
            "campos": {"nombre_titular": {"valor": "Comercial Ejemplo S.A.S"},
                       "numero_identificacion_titular": {"valor": NIT_SINTETICO + "-3"},
                       "banco": {"valor": "Banco Ficticio"}, "tipo_cuenta": {"valor": "AHORROS"},
                       "numero_cuenta": {"valor": "0123456789"}}}


# ---------------------------------------------------------------------------------------------
# Comparación campo por campo
# ---------------------------------------------------------------------------------------------

def test_comparar_rut_cuenta_cada_campo_por_separado():
    ok = diag.comparar_rut(_tercero(), _rut_ok())
    assert ok == {"tipo_persona": True, "nit": True, "dv": True, "nombre": True}
    mal = diag.comparar_rut(_tercero(), _rut_ok(campos={"nit": {"valor": "000123456"}, "dv": {"valor": "3"}}))
    assert mal["nit"] is False and mal["dv"] is True and mal["nombre"] is False


def test_comparar_rut_cuando_no_se_leyo_nada_todo_es_fallo():
    r = {"estado": "OCR_BAJA_CONFIANZA", "confianza_ocr_documento": 18.0}
    assert set(diag.comparar_rut(_tercero(), r).values()) == {False}


def test_comparar_banco_tolera_punto_final_y_digito_de_verificacion_pegado():
    res = diag.comparar_banco(_tercero(), _banco_ok())
    assert res == {"titular": True, "id_titular": True, "banco": True, "tipo_cuenta": True, "numero_cuenta": True}


# ---------------------------------------------------------------------------------------------
# Resumen de una modalidad
# ---------------------------------------------------------------------------------------------

def test_diagnosticar_cuenta_aciertos_estados_y_confianza_sin_tocar_el_disco():
    terceros = [_tercero("SYN-0001"), _tercero("SYN-0002"), _tercero("SYN-0003", juridica=False)]
    for t in terceros[2:]:
        del t["archivos"]["camara_escaneo"], t["archivos"]["camara_foto"]
    extractores = {
        "rut": lambda ruta: _rut_ok(),
        "camara": lambda ruta: {"estado": "PENDIENTE_OCR"},
        "banco": lambda ruta: _banco_ok(),
    }
    r = diag.diagnosticar(terceros, "carpeta", "escaneo", extractores)
    assert r["terceros"] == 3
    assert r["aciertos"]["rut.nit"] == {"casos": 3, "aciertos": 3}
    assert r["estados"]["camara"] == {"PENDIENTE_OCR": 2}, "la persona natural no tiene cámara"
    assert r["estados"]["banco"] == {"OK": 3}
    assert r["confianza"]["banco"] == {"n": 3, "minima": 94.0, "mediana": 94.0, "maxima": 94.0}


def test_diagnosticar_cuenta_los_fallos_cuando_el_ocr_no_alcanza_la_confianza():
    t = [_tercero()]
    extractores = {"rut": lambda ruta: {"estado": "OCR_BAJA_CONFIANZA", "confianza_ocr_documento": 20.0},
                   "camara": lambda ruta: {"estado": "PENDIENTE_OCR"},
                   "banco": lambda ruta: {"estado": "OCR_BAJA_CONFIANZA", "confianza_ocr_documento": 22.0}}
    r = diag.diagnosticar(t, "carpeta", "foto", extractores)
    assert r["aciertos"]["rut.nit"] == {"casos": 1, "aciertos": 0}
    assert r["estados"]["rut"] == {"OCR_BAJA_CONFIANZA": 1}
    assert r["confianza"]["rut"]["maxima"] == 20.0


# ---------------------------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------------------------

def _resumen_de_prueba():
    t = [_tercero()]
    ext = {"rut": lambda ruta: _rut_ok(), "camara": lambda ruta: {"estado": "PENDIENTE_OCR"}, "banco": lambda ruta: _banco_ok()}
    return {"escaneo": diag.diagnosticar(t, "c", "escaneo", ext), "foto": diag.diagnosticar(t, "c", "foto", ext)}


ENTORNO = {"python": "3.13", "tesseract": {"version": "tesseract 5.x", "idiomas": ["eng", "spa"]}, "poppler": "pdftoppm 26"}


def test_el_informe_declara_que_no_es_una_calibracion_y_sus_limites():
    md = diag.informe_md(_resumen_de_prueba(), ENTORNO, semilla=2026, cantidad=1)
    assert "No es una calibración" in md
    assert "plantilla" in md and "PENDIENTE_OCR" in md, "debe explicar el límite de la plantilla del RUT y de la cámara"
    assert "umbral" in md.lower() and "60" in md
    assert "sintétic" in md.lower()


def test_el_informe_no_trae_valores_de_los_documentos():
    md = diag.informe_md(_resumen_de_prueba(), ENTORNO, semilla=2026, cantidad=1)
    assert NIT_SINTETICO not in md
    assert not re.search(r"\d{9,}", md), "ninguna secuencia larga de dígitos"


def test_main_sin_tesseract_termina_con_un_mensaje_claro(monkeypatch, capsys):
    monkeypatch.setattr(diag, "tesseract_disponible", lambda: False)
    monkeypatch.setattr(diag, "exigir_congelamiento", lambda: "abc1234")
    assert diag.main(["--salida", "no_importa"]) == 3
    assert "Tesseract" in capsys.readouterr().err


def test_main_aborta_si_el_codigo_no_es_el_congelado(monkeypatch):
    def _bloquea():
        raise SystemExit(2)
    monkeypatch.setattr(diag, "exigir_congelamiento", _bloquea)
    with pytest.raises(SystemExit) as e:
        diag.main(["--salida", "no_importa"])
    assert e.value.code == 2


def test_el_informe_dice_si_hay_casos_a_ambos_lados_del_umbral():
    umbrales = {"rut": 60, "certificacion": 60}
    cruza = {"foto": {"terceros": 2, "aciertos": {}, "estados": {},
                      "confianza": {"rut": {"n": 2, "minima": 20.0, "mediana": 59.5, "maxima": 93.0}, "banco": {"n": 0}}}}
    lejos = {"foto": {"terceros": 2, "aciertos": {}, "estados": {},
                      "confianza": {"rut": {"n": 2, "minima": 20.0, "mediana": 21.0, "maxima": 22.0},
                                    "banco": {"n": 2, "minima": 94.0, "mediana": 95.0, "maxima": 96.0}}}}
    assert diag.cruzan_el_umbral(cruza, umbrales) == [("foto", "rut")]
    assert diag.cruzan_el_umbral(lejos, umbrales) == []
    assert "a ambos lados del umbral" in diag.informe_md(cruza, ENTORNO, 2026, 2, umbrales)
    assert "no hay casos cerca" in diag.informe_md(lejos, ENTORNO, 2026, 2, umbrales)
