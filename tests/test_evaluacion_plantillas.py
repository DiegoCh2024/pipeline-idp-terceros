# -*- coding: utf-8 -*-
"""N-14 (ronda 2 de correcciones): la exactitud de los certificados y certificaciones se separa según su plantilla esté o no
representada en el kit con que se desarrolló el prototipo, para cumplir lo que promete el marco teórico."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("evaluar_extraccion_plantillas",
                                               os.path.join(RAIZ, "scripts", "evaluacion", "evaluar_extraccion.py"))
ev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ev)


def _docs(ids, tipo="certificacion_bancaria"):
    return [{"doc_id": i, "tipo_documento": tipo, "tipo_persona": "juridica", "fuente": "nativo"} for i in ids]


def _gold_y_pred(documentos, malos=()):
    gold, pred = {}, {}
    for d in documentos:
        i = d["doc_id"]
        for campo, valor in (("nit", "9001234" + i[1:]), ("razon_social", "EMPRESA " + i), ("ciudad", "Bogotá")):
            gold[(i, campo)] = valor
            pred[(i, campo)] = "000000000" if (i in malos and campo == "nit") else valor
    return gold, pred


INVENTARIO = {"documentos": [
    {"id": "D090", "tipo": "cb", "conjunto": "desarrollo", "emisor": "Banco A"},
    {"id": "D001", "tipo": "cb", "conjunto": "reservado", "emisor": "Banco A"},
    {"id": "D002", "tipo": "cb", "conjunto": "reservado", "emisor": "Banco A"},
    {"id": "D003", "tipo": "cb", "conjunto": "reservado", "emisor": "Banco Nuevo"},
    {"id": "D004", "tipo": "cb", "conjunto": "reservado", "emisor": "Banco Nuevo"},
]}


def test_plantilla_en_kit_usa_el_campo_explicito_y_si_no_lo_deriva_del_emisor():
    dev = {"cb": {"Banco A"}}
    assert ev.plantilla_en_kit({"tipo": "cb", "emisor": "Banco A"}, dev) == "si"
    assert ev.plantilla_en_kit({"tipo": "cb", "emisor": "Banco Nuevo"}, dev) == "no"
    # El autor puede marcarla a mano: una cámara del kit con un formato distinto cuenta como plantilla nueva
    assert ev.plantilla_en_kit({"tipo": "cb", "emisor": "Banco A", "plantilla_en_kit": "no"}, dev) == "no"
    assert ev.plantilla_en_kit({"tipo": "cb", "emisor": "Banco Nuevo", "plantilla_en_kit": True}, dev) == "si"
    assert ev.plantilla_en_kit({"tipo": "rut", "emisor": None}, dev) is None


def test_la_exactitud_se_separa_por_plantilla():
    docs = _docs(["D001", "D002", "D003", "D004"])
    gold, pred = _gold_y_pred(docs, malos={"D003", "D004"})
    r = ev.analizar(docs, gold, pred, INVENTARIO, remuestreos=50)
    assert set(r["por_plantilla"]) == {"si", "no"}
    assert r["por_plantilla"]["si"]["documentos"] == 2 and r["por_plantilla"]["no"]["documentos"] == 2
    assert r["por_plantilla"]["si"]["f1"] == 1.0 and r["por_plantilla"]["no"]["f1"] < 1.0


def test_el_campo_explicito_tambien_decide_la_causa_probable():
    docs = _docs(["D001", "D002"])
    gold, pred = _gold_y_pred(docs, malos={"D001", "D002"})
    inventario = {"documentos": [
        {"id": "D090", "tipo": "cb", "conjunto": "desarrollo", "emisor": "Banco A"},
        {"id": "D001", "tipo": "cb", "conjunto": "reservado", "emisor": "Banco A", "plantilla_en_kit": "no"},
        {"id": "D002", "tipo": "cb", "conjunto": "reservado", "emisor": "Banco A"},
    ]}
    errores = dict(ev.analizar(docs, gold, pred, inventario, remuestreos=50)["errores"])
    assert errores[("certificacion_bancaria", "nit", "valor distinto", "nativo", "plantilla nueva")] == 1
    assert errores[("certificacion_bancaria", "nit", "valor distinto", "nativo", "regla")] == 1


def test_el_informe_muestra_la_exactitud_por_plantilla():
    docs = _docs(["D001", "D002", "D003", "D004"])
    gold, pred = _gold_y_pred(docs, malos={"D003"})
    texto = ev.informe_md(ev.analizar(docs, gold, pred, INVENTARIO, remuestreos=50))
    assert "## Según la plantilla" in texto
    assert "| Plantilla del kit | 2 |" in texto and "| Plantilla nueva | 2 |" in texto


def test_sin_inventario_no_hay_desglose_por_plantilla():
    docs = _docs(["D001", "D002"])
    gold, pred = _gold_y_pred(docs)
    r = ev.analizar(docs, gold, pred, remuestreos=50)
    assert r["por_plantilla"] == {}
    assert "## Según la plantilla" not in ev.informe_md(r)
