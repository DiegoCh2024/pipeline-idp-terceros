# -*- coding: utf-8 -*-
"""
Pruebas del script de evaluación del OE4 (scripts/evaluar_oe4.py). Datos sintéticos: valores
calculados a mano para comprobar Precision, Recall, F1, CER, WER, captura de personas, tiempos y SUS.
"""
import importlib.util
import json
import os

import pytest

_RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "evaluar_oe4.py")
_spec = importlib.util.spec_from_file_location("evaluar_oe4", _RUTA)
oe4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(oe4)


def test_normalizar_trata_sas_y_s_a_s_como_iguales_y_los_ids_como_digitos():
    assert oe4.normalizar("razon_social", "Empresa Álfa S.A.S.") == oe4.normalizar("razon_social", "EMPRESA ALFA SAS")
    assert oe4.normalizar("nit", "900.123.456-7") == "9001234567"
    assert oe4.normalizar("ciudad", "  ") is None and oe4.normalizar("ciudad", None) is None


def test_precision_recall_f1_cer_y_wer_calculados_a_mano():
    gold = {("D1", "nit"): "900123456", ("D1", "razon_social"): "EMPRESA ALFA SAS",
            ("D1", "ciudad"): "Bogotá", ("D1", "telefono_1"): "3101234567"}
    pred = {("D1", "nit"): "900123456", ("D1", "razon_social"): "EMPRESA ALFA S.A.S.",
            ("D1", "ciudad"): None, ("D1", "telefono_1"): "3101234568",
            ("D1", "correo_electronico"): "a@b.co"}  # este campo no existe en el documento

    por_campo, g, cer, wer = oe4.evaluar_campos(gold, pred)

    assert (g["tp"], g["fp"], g["fn"]) == (2, 2, 2)  # correctos; telefono errado + correo inventado; ciudad ausente + telefono errado
    assert g["precision"] == 0.5 and g["recall"] == 0.5 and g["f1"] == 0.5
    assert por_campo["ciudad"]["fn"] == 1 and por_campo["correo_electronico"]["fp"] == 1
    assert cer == pytest.approx(7 / 41)   # 6 caracteres de "BOGOTA" + 1 del teléfono, sobre 41 de referencia
    assert wer == pytest.approx(1 / 4)    # solo campos de texto: falta la palabra "BOGOTA" de 4 palabras


def test_extraccion_perfecta_da_f1_de_1():
    gold = {("D1", "nit"): "900123456", ("D1", "banco"): "BANCOLOMBIA"}
    _, g, cer, wer = oe4.evaluar_campos(gold, dict(gold))
    assert g["f1"] == 1.0 and cer == 0 and wer == 0


def test_captura_de_representantes_y_socios():
    resultado = oe4.evaluar_personas({"D1": {"111", "222", "333"}}, {"D1": {"111", "222", "999"}})
    assert resultado["capturadas"] == 2 and resultado["esperadas"] == 3
    assert resultado["recall"] == pytest.approx(2 / 3) and resultado["precision"] == pytest.approx(2 / 3)


def test_personas_de_resultado_une_representantes_y_socios():
    resultado = {"representantes": [{"numero_identificacion": "111"}], "socios": [{"numero_identificacion": "222"}, {}]}
    assert oe4.personas_de_resultado(resultado) == {"111", "222"}


def test_los_socios_del_rut_se_cuentan_por_su_identificacion_sin_el_dv():
    """El extractor del RUT entrega a los socios en `identificacion_raw` (número y, si es NIT, el DV pegado). La verdad lleva el
    número sin el DV, como lo escribe una persona a partir de las casillas del RUT."""
    resultado = {"socios": [{"identificacion_raw": "9001234567", "tipo_documento_codigo": "31"},     # NIT con DV
                            {"identificacion_raw": "52123456", "tipo_documento_codigo": "13"}]}      # cédula, sin DV
    assert oe4.personas_de_resultado(resultado) == {"900123456", "52123456"}


def test_puntaje_sus():
    assert oe4.puntaje_sus([5, 1] * 5) == 100
    assert oe4.puntaje_sus([3] * 10) == 50
    with pytest.raises(ValueError):
        oe4.puntaje_sus([5] * 9)


def test_resumen_de_tiempos_con_diferencia_pareada():
    filas = [
        {"tramite_id": "T1", "via": "manual", "minutos": 14}, {"tramite_id": "T2", "via": "manual", "minutos": 16},
        {"tramite_id": "T1", "via": "asistida", "minutos": 9}, {"tramite_id": "T2", "via": "asistida", "minutos": 10},
    ]
    r = oe4.resumen_tiempos(filas)
    assert r["manual"]["mediana"] == 15 and r["asistida"]["mediana"] == 9.5
    assert r["diferencia_pareada"] == {"n": 2, "mediana_minutos_ahorrados": 5.5}


def test_plantilla_de_excel_y_evaluacion_de_punta_a_punta(tmp_path):
    from openpyxl import load_workbook

    ruta = tmp_path / "verificacion.xlsx"
    oe4.crear_plantilla(str(ruta))
    wb = load_workbook(ruta)
    assert {"Documentos", "Campos_verificados", "Digitacion_manual", "SUS", "Tiempos"} <= set(wb.sheetnames)

    wb["Documentos"].append(["D1", "rut", "juridica", "nativo", ""])
    for campo, valor in (("nit", "900123456"), ("razon_social", "EMPRESA ALFA SAS"), ("ciudad", "Bogotá")):
        wb["Campos_verificados"].append(["D1", campo, valor])
    for campo, valor in (("nit", "900123456"), ("razon_social", "EMPRESA ALFA SA"), ("ciudad", "Bogota")):  # lo digitado a mano
        wb["Digitacion_manual"].append(["D1", campo, valor])
    for ident in ("111", "222"):
        wb["Personas_verificadas"].append(["D1", ident, "representante"])
    wb["Personas_manual"].append(["D1", "111"])
    wb["SUS"].append(["R1", "analista"] + [5, 1] * 5 + ["si"])
    wb.save(ruta)

    carpeta = tmp_path / "json"
    carpeta.mkdir()
    (carpeta / "D1.json").write_text(json.dumps({
        "campos": {"nit": {"valor": "900123456"}, "razon_social": {"valor": "EMPRESA ALFA S.A.S."},
                   "ciudad": {"valor": "Bogotá, D.C."}, "campo_no_critico": {"valor": "x"}},
        "representantes": [{"numero_identificacion": "111"}, {"numero_identificacion": "222"}],
    }), encoding="utf-8")

    res = oe4.evaluar(oe4.cargar_verificacion(str(ruta)), str(carpeta))

    por_campo, g_proto, _, _ = res["campos"]["prototipo"]
    assert por_campo["nit"]["f1"] == 1.0 and por_campo["razon_social"]["f1"] == 1.0
    assert por_campo["ciudad"]["f1"] == 0.0           # "Bogotá, D.C." no es "Bogotá"
    assert "campo_no_critico" not in por_campo
    _, g_manual, _, _ = res["campos"]["manual"]
    assert g_manual["tp"] == 2 and g_manual["fp"] == 1  # razon_social "SA" difiere; ciudad coincide tras normalizar
    assert res["personas"]["prototipo"]["recall"] == 1.0 and res["personas"]["manual"]["recall"] == 0.5
    assert res["sus"][0]["puntaje"] == 100
