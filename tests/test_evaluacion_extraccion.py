# -*- coding: utf-8 -*-
"""C1 y M3: evaluación de la extracción con intervalos, por estrato, con análisis de errores y exigencia de OCR real."""
import importlib.util
import json
import os
import random

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("evaluar_extraccion", os.path.join(RAIZ, "scripts", "evaluacion", "evaluar_extraccion.py"))
ev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ev)
oe4 = ev.oe4

VALOR_SECRETO = "razon verificada confidencial 12345"


def _docs(n, tipo="rut", fuente="nativo", desde=1):
    return [{"doc_id": f"D{i:03d}", "tipo_documento": tipo, "tipo_persona": "juridica", "fuente": fuente}
            for i in range(desde, desde + n)]


def _gold_y_pred(documentos, malos=(), faltantes=()):
    gold, pred = {}, {}
    for d in documentos:
        i = d["doc_id"]
        for campo, valor in (("nit", "9001234" + i[1:]), ("razon_social", "EMPRESA " + i), ("ciudad", "Bogotá")):
            gold[(i, campo)] = valor
            pred[(i, campo)] = valor
        if i in malos:
            pred[(i, "nit")] = "000000000"
        if i in faltantes:
            pred[(i, "razon_social")] = None
    return gold, pred


# ---------------------------------------------------------------------------------------------
# Conteos
# ---------------------------------------------------------------------------------------------

def test_los_conteos_por_documento_coinciden_con_el_evaluador_global():
    rng = random.Random(4)
    docs = _docs(12)
    gold, pred = _gold_y_pred(docs, malos={"D003", "D007"}, faltantes={"D005"})
    pred[("D009", "ciudad")] = "Medellín"
    pred[("D010", "correo_electronico")] = "sobrante@ejemplo.test"       # no existe en el documento
    conteos = [ev.contar_documento(d["doc_id"], gold, pred) for d in docs]
    m = ev.metricas(conteos)
    por_campo, global_, cer, wer = oe4.evaluar_campos(gold, pred)
    assert (m["precision"], m["recall"], m["f1"]) == (global_["precision"], global_["recall"], global_["f1"])
    assert m["cer"] == pytest.approx(cer) and m["wer"] == pytest.approx(wer)
    assert rng.random() >= 0   # el generador solo mantiene la prueba determinista


def test_extraccion_perfecta_cumple_con_intervalo_estrecho():
    docs = _docs(10)
    gold, pred = _gold_y_pred(docs)
    r = ev.analizar(docs, gold, pred, remuestreos=200)
    m = r["por_estrato"][("rut", "nativo")]
    assert m["f1"] == 1.0 and m["cumple"] is True and m["f1_ic"] == (1.0, 1.0) and m["exactitud"] == 1.0
    assert m["exactitud_ic"][0] < 1.0 == m["exactitud_ic"][1] or m["exactitud_ic"][1] == pytest.approx(1.0)
    assert r["total_errores"] == 0


def test_con_errores_baja_el_f1_y_se_marca_no_cumple_con_su_intervalo():
    docs = _docs(20)
    gold, pred = _gold_y_pred(docs, malos={f"D{i:03d}" for i in range(1, 9)})
    m = ev.analizar(docs, gold, pred, remuestreos=300)["por_estrato"][("rut", "nativo")]
    assert m["f1"] < ev.UMBRAL_F1 and m["cumple"] is False
    assert m["f1_ic"][0] < m["f1"] < m["f1_ic"][1]


def test_el_criterio_solo_se_marca_en_pdf_con_texto():
    docs = _docs(6) + _docs(6, fuente="escaneado", desde=7)
    gold, pred = _gold_y_pred(docs, malos={"D008", "D009"})
    r = ev.analizar(docs, gold, pred, remuestreos=100)
    assert r["por_estrato"][("rut", "nativo")]["cumple"] is True
    assert r["por_estrato"][("rut", "escaneado")]["cumple"] is None


def test_el_intervalo_incluye_el_criterio_con_pocos_documentos():
    docs = _docs(4)
    gold, pred = _gold_y_pred(docs, malos={"D001"})
    assert ev.analizar(docs, gold, pred, remuestreos=300)["por_estrato"][("rut", "nativo")]["ic_incluye_criterio"] is True


def test_el_bootstrap_es_repetible_con_la_semilla_fija():
    docs = _docs(15)
    gold, pred = _gold_y_pred(docs, malos={"D002", "D004"})
    a = ev.analizar(docs, gold, pred, remuestreos=200)["por_estrato"][("rut", "nativo")]["f1_ic"]
    b = ev.analizar(docs, gold, pred, remuestreos=200)["por_estrato"][("rut", "nativo")]["f1_ic"]
    assert a == b


def test_los_estratos_separan_tipo_de_documento_y_fuente():
    docs = _docs(3) + _docs(3, tipo="certificacion_bancaria", desde=4) + _docs(3, fuente="escaneado", desde=7)
    gold, pred = _gold_y_pred(docs)
    assert set(ev.analizar(docs, gold, pred, remuestreos=50)["por_estrato"]) == {
        ("rut", "nativo"), ("certificacion_bancaria", "nativo"), ("rut", "escaneado")}


# ---------------------------------------------------------------------------------------------
# Análisis de errores
# ---------------------------------------------------------------------------------------------

def test_causa_probable_clasifica_ocr_plantilla_nueva_y_regla():
    dev = {"cb": {"Banco A"}}
    assert ev.causa_probable("cb", "escaneado", "Banco A", dev) == "OCR"
    assert ev.causa_probable("cb", "nativo", "Banco Nuevo", dev) == "plantilla nueva"
    assert ev.causa_probable("cb", "nativo", "Banco A", dev) == "regla"
    assert ev.causa_probable("rut", "nativo", None, dev) == "regla"


def test_los_errores_se_agrupan_con_su_causa_usando_el_inventario():
    docs = _docs(4, tipo="certificacion_bancaria")
    gold, pred = _gold_y_pred(docs, malos={"D001", "D002", "D003"})
    inventario = {"documentos": [
        {"id": "D090", "tipo": "cb", "conjunto": "desarrollo", "emisor": "Banco A"},
        {"id": "D001", "tipo": "cb", "conjunto": "reservado", "emisor": "Banco A"},
        {"id": "D002", "tipo": "cb", "conjunto": "reservado", "emisor": "Banco Nuevo"},
        {"id": "D003", "tipo": "cb", "conjunto": "reservado", "emisor": "Banco Nuevo"},
    ]}
    errores = dict(ev.analizar(docs, gold, pred, inventario, remuestreos=50)["errores"])
    assert errores[("certificacion_bancaria", "nit", "valor distinto", "nativo", "regla")] == 1
    assert errores[("certificacion_bancaria", "nit", "valor distinto", "nativo", "plantilla nueva")] == 2


def test_el_informe_no_copia_ningun_valor_verificado():
    docs = _docs(3)
    gold, pred = _gold_y_pred(docs, malos={"D001"})
    gold[("D001", "razon_social")] = VALOR_SECRETO
    texto = ev.informe_md(ev.analizar(docs, gold, pred, remuestreos=50))
    assert VALOR_SECRETO not in texto and "9001234" not in texto


def test_el_informe_declara_cuando_no_es_una_evaluacion_valida():
    docs = _docs(3)
    gold, pred = _gold_y_pred(docs)
    r = ev.analizar(docs, gold, pred, remuestreos=50)
    assert "No es una evaluación válida" in ev.informe_md(r, valido=False)
    assert "No es una evaluación válida" not in ev.informe_md(r, valido=True)


# ---------------------------------------------------------------------------------------------
# OCR real
# ---------------------------------------------------------------------------------------------

def test_sin_escaneados_no_se_exige_entorno(tmp_path):
    assert ev.exigir_ocr_real(str(tmp_path), _docs(2)) is None


def test_con_escaneados_y_sin_entorno_se_bloquea(tmp_path):
    with pytest.raises(ev.OcrNoReal):
        ev.exigir_ocr_real(str(tmp_path), _docs(2, fuente="escaneado"))


def test_con_escaneados_y_sin_version_de_tesseract_se_bloquea(tmp_path):
    (tmp_path / "entorno.json").write_text(json.dumps({"tesseract": {"version": None, "idiomas": None}}), encoding="utf-8")
    with pytest.raises(ev.OcrNoReal):
        ev.exigir_ocr_real(str(tmp_path), _docs(2, fuente="escaneado"))


def test_con_tesseract_real_se_devuelve_el_entorno(tmp_path):
    entorno = {"python": "3.11.0", "tesseract": {"version": "tesseract 5.3.0", "idiomas": ["spa"]}}
    (tmp_path / "entorno.json").write_text(json.dumps(entorno), encoding="utf-8")
    assert ev.exigir_ocr_real(str(tmp_path), _docs(2, fuente="escaneado")) == entorno


def test_distribucion_de_la_confianza_del_ocr(tmp_path):
    docs = _docs(4, fuente="escaneado")
    for d, v in zip(docs, (45.0, 62.5, 71.0, 88.0)):
        (tmp_path / f"{d['doc_id']}.json").write_text(json.dumps({"confianza_ocr_documento": v}), encoding="utf-8")
    r = ev.distribucion_confianza_ocr(str(tmp_path), docs)
    assert r["n"] == 4 and r["bajo_el_umbral"] == 1 and r["mediana"] == pytest.approx(66.75)
    assert ev.distribucion_confianza_ocr(str(tmp_path), _docs(2)) is None


# ---------------------------------------------------------------------------------------------
# De punta a punta
# ---------------------------------------------------------------------------------------------

def test_de_punta_a_punta_con_ensayo_sin_congelamiento(tmp_path, capsys):
    from openpyxl import load_workbook
    libro = str(tmp_path / "verificacion.xlsx")
    oe4.crear_plantilla(libro)
    wb = load_workbook(libro)
    docs = _docs(6)
    gold, pred = _gold_y_pred(docs, malos={"D002"})
    carpeta = tmp_path / "json"
    carpeta.mkdir()
    for d in docs:
        wb["Documentos"].append([d["doc_id"], d["tipo_documento"], d["tipo_persona"], d["fuente"], ""])
        for campo in ("nit", "razon_social", "ciudad"):
            wb["Campos_verificados"].append([d["doc_id"], campo, gold[(d["doc_id"], campo)]])
        (carpeta / f"{d['doc_id']}.json").write_text(json.dumps({
            "campos": {c: {"valor": pred[(d["doc_id"], c)]} for c in ("nit", "razon_social", "ciudad")},
            "parametros": {"hash": "abc123abc123abcd"}}), encoding="utf-8")
    wb.save(libro)
    salida = tmp_path / "informe.md"
    codigo = ev.main([libro, str(carpeta), "--sin-congelamiento", "--salida", str(salida), "--inventario", str(tmp_path / "no.yaml")])
    texto = salida.read_text(encoding="utf-8")
    assert codigo == 0 and "No es una evaluación válida" in texto and "abc123abc123abcd" in texto and "## Por estrato" in texto


def test_sin_la_etiqueta_la_evaluacion_se_bloquea(tmp_path, monkeypatch):
    original = ev.verificar_congelamiento.exigir
    monkeypatch.setattr(ev.verificar_congelamiento, "exigir", lambda: original(str(tmp_path)))  # una carpeta sin etiqueta
    with pytest.raises(SystemExit) as e:
        ev.main([str(tmp_path / "x.xlsx"), str(tmp_path)])
    assert e.value.code == 2
