# -*- coding: utf-8 -*-
"""C2 y C3: calibración del puntaje y del umbral con un criterio de costo; el conjunto reservado se mide una sola vez."""
import csv
import importlib.util
import os
import random

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("calibrar_umbral", os.path.join(RAIZ, "scripts", "evaluacion", "calibrar_umbral.py"))
cal = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cal)


def _t(i, puntaje, correcto, conjunto="desarrollo", origen="real", **extra):
    return {"id": f"T{i:03d}", "conjunto": conjunto, "origen": origen, "puntaje": puntaje, "correcto": correcto, **extra}


def _separable():
    """Los correctos puntúan 94 a 99 y los incorrectos 70 a 89: un puntaje que sí discrimina."""
    return ([_t(i, 94 + (i % 6), 1) for i in range(40)] + [_t(100 + i, 70 + i, 0) for i in range(20)])


def _inutil():
    """El puntaje no dice nada: correctos e incorrectos mezclados a todos los niveles."""
    rng = random.Random(3)
    return [_t(i, rng.randint(80, 99), rng.randint(0, 1)) for i in range(80)]


# ---------------------------------------------------------------------------------------------
# Etiqueta
# ---------------------------------------------------------------------------------------------

def test_un_tramite_es_correcto_solo_si_todos_los_campos_criticos_coinciden():
    campos = ["nit", "razon_social", "numero_cuenta"]
    gold = {"nit": "900.123.456", "razon_social": "Empresa Ñandú S.A.S.", "numero_cuenta": "0123456789"}
    pred = {"nit": "900123456", "razon_social": "EMPRESA NANDU SAS", "numero_cuenta": "0123456789"}
    assert cal.etiquetar_tramite(gold, pred, campos) == 1
    assert cal.etiquetar_tramite(gold, {**pred, "numero_cuenta": "0123456780"}, campos) == 0
    assert cal.etiquetar_tramite(gold, {**pred, "nit": None}, campos) == 0


def test_un_campo_que_el_documento_no_trae_no_cuenta():
    gold = {"nit": "900123456", "numero_cuenta": None}
    assert cal.etiquetar_tramite(gold, {"nit": "900123456", "numero_cuenta": "999"}, ["nit", "numero_cuenta"]) == 1


# ---------------------------------------------------------------------------------------------
# Barrido y umbral
# ---------------------------------------------------------------------------------------------

def test_barrido_cuenta_aprobados_falsas_aprobaciones_y_revisiones_evitadas():
    tramites = [_t(1, 95, 1), _t(2, 93, 0), _t(3, 90, 1), _t(4, 85, 0)]
    b = {f["umbral"]: f for f in cal.barrido_de_umbrales(tramites)}
    assert b[92]["aprobados"] == 2 and b[92]["falsas_aprobaciones"] == 1 and b[92]["tasa_falsas"] == 0.5
    assert b[92]["revisiones_evitadas"] == 0.5 and b[92]["incorrectos_detenidos"] == 0.5
    assert b[94]["aprobados"] == 1 and b[94]["tasa_falsas"] == 0.0
    assert b[99]["aprobados"] == 0 and b[99]["tasa_falsas"] is None


def test_el_umbral_recomendado_es_el_menor_que_cumple_el_maximo():
    d = cal.calibrar_desarrollo(_separable(), max_falsas=0.02)
    # a 89 queda un incorrecto entre 41 aprobados (2,4 %, sobre el 2 %); a 90 ya no hay ninguno
    assert d["recomendado"]["umbral"] == 90 and d["recomendado"]["tasa_falsas"] == 0.0


def test_con_un_maximo_mas_estricto_o_mas_laxo_el_umbral_cambia():
    tramites = _separable() + [_t(300, 91, 0)]
    estricto = cal.calibrar_desarrollo(tramites, max_falsas=0.0)["recomendado"]["umbral"]
    laxo = cal.calibrar_desarrollo(tramites, max_falsas=0.5)["recomendado"]["umbral"]
    assert laxo <= estricto


def test_si_el_puntaje_no_discrimina_no_hay_umbral_y_se_dice():
    d = cal.calibrar_desarrollo(_inutil(), max_falsas=0.02)
    assert d["recomendado"] is None
    texto = cal.informe_md({"todos": d})
    assert "ninguno" in texto and "no discrimina" in texto and "confianzas medidas" in texto


def test_un_umbral_sin_aprobados_no_se_recomienda():
    tramites = [_t(1, 85, 1), _t(2, 80, 1)]
    assert cal.calibrar_desarrollo(tramites)["recomendado"] is None or cal.calibrar_desarrollo(tramites)["recomendado"]["aprobados"] > 0


def test_auc_y_brier_distinguen_un_puntaje_util_de_uno_inutil():
    util, inutil = cal.calibrar_desarrollo(_separable()), cal.calibrar_desarrollo(_inutil())
    assert util["auc"] == 1.0 and inutil["auc"] < 0.7
    assert util["brier"] < util["brier_sin_informacion"] + 0.3


def test_se_reporta_por_origen_sin_mezclar_reales_y_sinteticos():
    tramites = _separable() + [_t(500 + i, 99, 1, origen="sintetico") for i in range(10)]
    r = cal.calibrar_por_origen(tramites)
    assert set(r) == {"todos", "real", "sintetico"}
    assert r["real"]["n"] == 60 and r["sintetico"]["n"] == 10 and r["todos"]["n"] == 70


def test_el_conjunto_reservado_no_entra_en_la_calibracion():
    tramites = _separable() + [_t(900 + i, 99, 0, conjunto="reservado") for i in range(5)]
    assert cal.calibrar_por_origen(tramites)["todos"]["n"] == 60


# ---------------------------------------------------------------------------------------------
# Reservado: una sola vez
# ---------------------------------------------------------------------------------------------

def test_matriz_de_confusion_en_el_reservado_con_intervalos():
    reservado = [_t(1, 96, 1, "reservado"), _t(2, 95, 1, "reservado"), _t(3, 94, 0, "reservado"),
                 _t(4, 80, 0, "reservado"), _t(5, 70, 1, "reservado"), _t(6, 99, 1, "desarrollo")]
    m = cal.aplicar_a_reservado(reservado, 94)
    assert (m["aprobado_correcto"], m["aprobado_incorrecto"], m["revision_correcto"], m["revision_incorrecto"]) == (2, 1, 1, 1)
    assert m["n"] == 5 and m["tasa_falsas"] == pytest.approx(1 / 3) and m["incorrectos_detenidos"] == 0.5
    assert m["tasa_falsas_ic"][0] < m["tasa_falsas"] < m["tasa_falsas_ic"][1]


def test_el_umbral_solo_se_aplica_una_vez(tmp_path):
    ruta = str(tmp_path / "bloqueo.json")
    cal.registrar_aplicacion(94, ruta, commit="abc")
    with pytest.raises(cal.YaAplicado):
        cal.registrar_aplicacion(95, ruta)


def test_la_aplicacion_al_reservado_exige_la_etiqueta_y_se_bloquea_una_segunda_vez(tmp_path, monkeypatch, capsys):
    ruta = tmp_path / "t.csv"
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "conjunto", "origen", "puntaje", "correcto"])
        for t in _separable() + [_t(900 + i, 96, 1, "reservado") for i in range(5)]:
            w.writerow([t["id"], t["conjunto"], t["origen"], t["puntaje"], t["correcto"]])
    monkeypatch.setattr(cal.verificar_congelamiento, "exigir", lambda: "abc123")
    monkeypatch.setattr(cal, "RUTA_BLOQUEO", str(tmp_path / "bloqueo.json"))
    salida = str(tmp_path / "informe.md")
    assert cal.main([str(ruta), "--aplicar-a-reservado", "--salida", salida]) == 0
    assert "Conjunto reservado" in open(salida, encoding="utf-8").read()
    assert cal.main([str(ruta), "--aplicar-a-reservado", "--salida", salida]) == 4
    assert "ya se aplicó" in capsys.readouterr().err


def test_sin_etiqueta_la_aplicacion_al_reservado_aborta(tmp_path, monkeypatch):
    ruta = tmp_path / "t.csv"
    ruta.write_text("id,conjunto,origen,puntaje,correcto\nT1,desarrollo,real,95,1\n", encoding="utf-8")
    original = cal.verificar_congelamiento.exigir
    monkeypatch.setattr(cal.verificar_congelamiento, "exigir", lambda: original(str(tmp_path)))
    with pytest.raises(SystemExit) as e:
        cal.main([str(ruta), "--aplicar-a-reservado"])
    assert e.value.code == 2


# ---------------------------------------------------------------------------------------------
# Entrada, campos ajustados e informe
# ---------------------------------------------------------------------------------------------

def test_el_csv_invalido_informa_todos_los_problemas(tmp_path):
    ruta = tmp_path / "t.csv"
    ruta.write_text("id,conjunto,origen,puntaje,correcto\nT1,prueba,real,95,1\nT2,desarrollo,copiado,150,2\n", encoding="utf-8")
    with pytest.raises(ValueError) as e:
        cal.leer_tramites(str(ruta))
    mensaje = str(e.value)
    assert "conjunto" in mensaje and "origen" in mensaje and "entre 0 y 100" in mensaje and "0 o 1" in mensaje


def test_el_puntaje_con_coma_decimal_se_lee(tmp_path):
    ruta = tmp_path / "t.csv"
    ruta.write_text("id,conjunto,origen,puntaje,correcto\nT1,desarrollo,real,94.8,1\nT2,desarrollo,real,\"93,5\",0\n", encoding="utf-8")
    assert [t["puntaje"] for t in cal.leer_tramites(str(ruta))] == [94.8, 93.5]


def test_campos_ajustados_compara_las_tasas_de_error():
    tramites = [_t(i, 95, 1, campos_corregidos_revisor=0) for i in range(8)] + \
               [_t(20, 95, 0, campos_corregidos_revisor=2), _t(21, 95, 1, campos_corregidos_revisor=1)]
    r = cal.penalizacion_por_campos_ajustados(tramites)
    assert r["con_ajustes"]["n"] == 2 and r["con_ajustes"]["tasa"] == 0.5 and r["sin_ajustes"]["tasa"] == 0.0
    assert cal.penalizacion_por_campos_ajustados([_t(1, 95, 1)]) is None


def test_el_informe_cuenta_la_secuencia_95_92_y_derivado():
    texto = cal.informe_md(cal.calibrar_por_origen(_separable()))
    assert "95 %" in texto and "92 %" in texto and "11 de octubre de 2026" in texto and "No cambia `config/parametros.yaml`" in texto
