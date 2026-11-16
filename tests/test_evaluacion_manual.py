# -*- coding: utf-8 -*-
"""C1 y M3: comparación pareada del prototipo con el procesamiento manual (prueba de McNemar exacta) sobre el conjunto de prueba.

Cada campo de cada documento es un par (prototipo, manual) con resultado acierto o fallo. Datos inventados y calculados a mano."""
import importlib.util
import json
import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar():
    spec = importlib.util.spec_from_file_location("comparar_con_manual_t", os.path.join(RAIZ, "scripts", "evaluacion", "comparar_con_manual.py"))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["comparar_con_manual_t"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


DOCS = [{"doc_id": f"D{i}", "tipo_documento": "rut"} for i in range(1, 7)] + [{"doc_id": "D7", "tipo_documento": "certificacion_bancaria"}]
CORREO = "contacto@" + "ejemplo.test"


def _caso(proto_bien, manual_bien):
    """Seis RUT con la ciudad como único campo comparado: `proto_bien` y `manual_bien` dicen en cuáles acierta cada uno."""
    gold = {(f"D{i}", "ciudad"): "BOGOTA" for i in range(1, 7)}
    pred = {(f"D{i}", "ciudad"): ("Bogotá" if i in proto_bien else "CALI") for i in range(1, 7)}
    manual = {(f"D{i}", "ciudad"): ("bogota" if i in manual_bien else "MEDELLIN") for i in range(1, 7)}
    return gold, pred, manual


def test_la_tabla_de_cuatro_casillas_y_el_valor_p_exacto():
    cm = _cargar()
    # el prototipo acierta en los seis; lo manual solo en D1: b = 5 discordantes a favor del prototipo, c = 0
    r = cm.analizar(DOCS, *_caso({1, 2, 3, 4, 5, 6}, {1}), remuestreos=200)
    t = r["conjunto"]
    assert (t["ambos_aciertan"], t["solo_prototipo"], t["solo_manual"], t["ambos_fallan"]) == (1, 5, 0, 0)
    assert t["pares"] == 6 and t["p"] == pytest.approx(2 * 0.5 ** 5)
    assert t["exactitud_prototipo"] == 1.0 and t["exactitud_manual"] == pytest.approx(1 / 6)
    assert t["diferencia"] == pytest.approx(5 / 6) and t["diferencia_ic"][0] <= t["diferencia"] <= t["diferencia_ic"][1]


def test_sin_pares_discordantes_no_hay_diferencia_que_contrastar():
    cm = _cargar()
    t = cm.analizar(DOCS, *_caso({1, 2, 3}, {1, 2, 3}), remuestreos=200)["conjunto"]
    assert (t["solo_prototipo"], t["solo_manual"]) == (0, 0) and t["p"] == 1.0
    assert (t["ambos_aciertan"], t["ambos_fallan"]) == (3, 3)


def test_la_diferencia_puede_favorecer_a_lo_manual():
    cm = _cargar()
    t = cm.analizar(DOCS, *_caso({1}, {1, 2, 3, 4, 5, 6}), remuestreos=200)["conjunto"]
    assert (t["solo_prototipo"], t["solo_manual"]) == (0, 5) and t["diferencia"] == pytest.approx(-5 / 6)


def test_solo_se_comparan_los_campos_que_tienen_fila_de_digitacion_y_valor_en_el_documento():
    cm = _cargar()
    gold = {("D1", "ciudad"): "BOGOTA", ("D1", "correo_electronico"): CORREO, ("D1", "razon_social"): None,
            ("D2", "ciudad"): "CALI"}
    pred = {("D1", "ciudad"): "BOGOTA", ("D1", "correo_electronico"): CORREO, ("D2", "ciudad"): "CALI"}
    manual = {("D1", "ciudad"): "BOGOTA", ("D1", "razon_social"): "ALGO"}          # sin fila para el correo ni para D2
    r = cm.analizar(DOCS, gold, pred, manual, remuestreos=100)
    assert r["conjunto"]["pares"] == 1 and r["campos_sin_digitacion"] == 2 and r["documentos_comparados"] == 1


def test_una_celda_vacia_en_la_digitacion_es_un_fallo_de_lo_manual():
    cm = _cargar()
    gold = {("D1", "ciudad"): "BOGOTA", ("D2", "ciudad"): "CALI"}
    pred = dict(gold)
    manual = {("D1", "ciudad"): None, ("D2", "ciudad"): "  "}
    t = cm.analizar(DOCS, gold, pred, manual, remuestreos=100)["conjunto"]
    assert t["solo_prototipo"] == 2 and t["exactitud_manual"] == 0.0


def test_se_compara_con_las_mismas_reglas_de_la_evaluacion():
    cm = _cargar()
    gold = {("D1", "razon_social"): "EMPRESA ALFA SAS", ("D1", "nit"): "900123456"}
    pred = {("D1", "razon_social"): "Empresa Álfa S.A.S.", ("D1", "nit"): "900.123.456"}
    manual = {("D1", "razon_social"): "empresa alfa s.a.s", ("D1", "nit"): "900 123 456"}
    t = cm.analizar(DOCS, gold, pred, manual, remuestreos=100)["conjunto"]
    assert t["ambos_aciertan"] == 2


def test_los_campos_de_alto_riesgo_se_contrastan_aparte_y_son_los_de_la_tabla_3():
    cm = _cargar()
    gold = {("D1", "nit"): "900123456", ("D1", "ciudad"): "BOGOTA", ("D7", "numero_cuenta"): "0123456789", ("D7", "banco"): "BANCO UNO"}
    pred = dict(gold)
    manual = {("D1", "nit"): "900123457", ("D1", "ciudad"): "BOGOTA", ("D7", "numero_cuenta"): "0123456780", ("D7", "banco"): "BANCO UNO"}
    r = cm.analizar(DOCS, gold, pred, manual, remuestreos=100)
    assert r["alto_riesgo"]["pares"] == 2 and r["alto_riesgo"]["solo_prototipo"] == 2
    assert r["conjunto"]["pares"] == 4 and r["pruebas_realizadas"] == 2
    assert set(r["por_campo"]) == {"nit", "ciudad", "numero_cuenta", "banco"}
    assert r["por_campo"]["nit"]["solo_prototipo"] == 1 and "p" not in r["por_campo"]["nit"]


def test_el_informe_no_trae_valores_ni_codigos_de_documento(tmp_path):
    cm = _cargar()
    r = cm.analizar(DOCS, *_caso({1, 2, 3, 4, 5, 6}, {1}), remuestreos=100)
    texto = cm.informe_md(r, valido=False)
    assert "McNemar" in texto and "no es una evaluación válida" in texto
    for prohibido in ("BOGOTA", "Bogotá", "MEDELLIN", "CALI", "D1", "D6"):
        assert prohibido not in texto


def test_de_punta_a_punta_lee_el_libro_y_los_json(tmp_path):
    from openpyxl import load_workbook
    cm = _cargar()
    oe4 = cm.oe4
    libro = str(tmp_path / "verificacion.xlsx")
    oe4.crear_plantilla(libro)
    wb = load_workbook(libro)
    carpeta = tmp_path / "json"
    carpeta.mkdir()
    for i in range(1, 7):
        wb["Documentos"].append([f"D{i}", "rut", "juridica", "nativo", ""])
        wb["Campos_verificados"].append([f"D{i}", "ciudad", "BOGOTA", "verificado"])
        wb["Digitacion_manual"].append([f"D{i}", "ciudad", "BOGOTA" if i == 1 else "CALI"])
        (carpeta / f"D{i}.json").write_text(json.dumps({"campos": {"ciudad": {"valor": "Bogotá"}}}), encoding="utf-8")
    wb.save(libro)
    salida = str(tmp_path / "oe4_manual.md")
    assert cm.main([libro, str(carpeta), "--salida", salida, "--sin-congelamiento", "--remuestreos", "100"]) == 0
    texto = open(salida, encoding="utf-8").read()
    assert "Pares comparados: 6" in texto and "0,0625" in texto


def test_sin_digitacion_manual_lo_dice_y_no_inventa(tmp_path):
    from openpyxl import load_workbook
    cm = _cargar()
    libro = str(tmp_path / "verificacion.xlsx")
    cm.oe4.crear_plantilla(libro)
    wb = load_workbook(libro)
    wb["Documentos"].append(["D1", "rut", "juridica", "nativo", ""])
    wb["Campos_verificados"].append(["D1", "ciudad", "BOGOTA", "verificado"])
    wb.save(libro)
    (tmp_path / "json").mkdir()
    salida = str(tmp_path / "oe4_manual.md")
    assert cm.main([libro, str(tmp_path / "json"), "--salida", salida, "--sin-congelamiento"]) == 0
    assert "No hay digitación manual" in open(salida, encoding="utf-8").read()
