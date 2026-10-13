# -*- coding: utf-8 -*-
"""M4: tiempos pareados manual y asistido, SUS y línea base medida frente a la declarada."""
import importlib.util
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("analizar_tiempos", os.path.join(RAIZ, "scripts", "evaluacion", "analizar_tiempos.py"))
at = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(at)


def _filas(manual, asistida, ordenes=None):
    filas = []
    for i, (m, a) in enumerate(zip(manual, asistida)):
        om, oa = ordenes[i] if ordenes else (None, None)
        filas.append({"tramite_id": f"T{i}", "via": "manual", "minutos": m, "orden": om})
        filas.append({"tramite_id": f"T{i}", "via": "asistida", "minutos": a, "orden": oa})
    return filas


def test_la_diferencia_es_por_tramite_y_solo_cuentan_los_que_tienen_las_dos_vias():
    filas = _filas([10, 12, 14], [6, 7, 9]) + [{"tramite_id": "T9", "via": "manual", "minutos": 30}]
    r = at.analizar_tiempos(filas, remuestreos=100)
    assert r["n"] == 3 and r["trámites_con_una_sola_via"] == 1
    assert r["mediana_diferencia"] == 5 and r["mediana_manual"] == 12 and r["mediana_asistida"] == 7
    assert r["proporcion_que_ahorra"] == 1.0


def test_wilcoxon_tamano_del_efecto_y_intervalo():
    manual = [10 + i for i in range(12)]
    asistida = [m - 3 - (i % 3) for i, m in enumerate(manual)]
    r = at.analizar_tiempos(_filas(manual, asistida), remuestreos=300)
    assert r["wilcoxon"]["p"] < 0.01 and r["wilcoxon"]["r"] > 0.8
    assert r["mediana_diferencia_ic"][0] <= r["mediana_diferencia"] <= r["mediana_diferencia_ic"][1]


def test_sin_pares_suficientes_se_dice_y_no_se_inventa():
    assert at.analizar_tiempos(_filas([10], [5]))["suficiente"] is False
    assert at.analizar_tiempos([{"tramite_id": "T1", "via": "manual", "minutos": 9}])["suficiente"] is False
    texto = at.informe_md(at.analizar_tiempos(_filas([10], [5])), {"n": 0})
    assert "No hay datos suficientes" in texto and "No hay respuestas completas del SUS" in texto


def test_dice_explicitamente_cuando_el_n_no_alcanza():
    r = at.analizar_tiempos(_filas([10, 9, 11, 10, 12, 8], [9, 10, 10, 9, 13, 8]), remuestreos=100)
    assert r["n_alcanza"] is False
    assert "El n no alcanza" in at.informe_md(r, {"n": 0})


def test_la_diferencia_minima_detectable_baja_con_mas_tramites():
    chico = at.analizar_tiempos(_filas(list(range(10, 20)), [m - 2 - (m % 3) for m in range(10, 20)]), remuestreos=50)
    grande = at.analizar_tiempos(_filas(list(range(10, 50)), [m - 2 - (m % 3) for m in range(10, 50)]), remuestreos=50)
    assert grande["diferencia_minima_detectable"] < chico["diferencia_minima_detectable"]


# ---------------------------------------------------------------------------------------------
# SUS
# ---------------------------------------------------------------------------------------------

def _sus(*respuestas, prefiere="si"):
    return {f"p{i + 1}": r for i, r in enumerate(respuestas)} | {"prefiere_cargar_archivos": prefiere}


def test_sus_puntaje_por_participante_media_y_comparacion_con_68():
    mejor = _sus(5, 1, 5, 1, 5, 1, 5, 1, 5, 1)           # 100
    peor = _sus(1, 5, 1, 5, 1, 5, 1, 5, 1, 5, prefiere="no")  # 0
    medio = _sus(4, 2, 4, 2, 4, 2, 4, 2, 4, 2)           # 75
    r = at.analizar_sus([mejor, peor, medio], remuestreos=100)
    assert r["puntajes"] == [100.0, 0.0, 75.0] and r["n"] == 3 and r["media"] == pytest.approx(58.333, abs=1e-2)
    assert r["por_encima_de_la_referencia"] == 2 and r["referencia"] == 68
    assert r["prefieren_cargar_archivos"] == 2 and r["respondieron_preferencia"] == 3


def test_sus_ignora_las_filas_incompletas():
    incompleta = _sus(5, 1, 5, 1, 5, 1, 5, 1, 5, None)
    assert at.analizar_sus([incompleta])["n"] == 0


def test_sus_informa_n_y_advierte_la_poca_potencia():
    texto = at.informe_md({"suficiente": False, "n": 0}, at.analizar_sus([_sus(4, 2, 4, 2, 4, 2, 4, 2, 4, 2)] * 5, remuestreos=50))
    assert "n = 5" in texto and "poca potencia" in texto


# ---------------------------------------------------------------------------------------------
# Línea base y orden
# ---------------------------------------------------------------------------------------------

def test_linea_base_medida_frente_a_la_declarada():
    r = at.comparar_con_declarado([5, 6, 7], (14, 16))
    assert r["mediana_medida"] == 6 and r["dentro_del_rango"] is False and r["diferencia_con_el_piso"] == -8
    assert at.comparar_con_declarado([15], (14, 16))["dentro_del_rango"] is True
    assert at.comparar_con_declarado([], (14, 16)) is None


def test_el_orden_se_alterna_y_se_detecta_el_desbalance():
    alternado = _filas([10, 12, 11, 13], [6, 7, 8, 9], ordenes=[(1, 2), (2, 1), (1, 2), (2, 1)])
    r = at.analizar_orden(alternado)
    assert r["manual_primero"] == 2 and r["asistida_primero"] == 2 and r["balanceado"] is True
    sesgado = _filas([10] * 6, [6] * 6, ordenes=[(1, 2)] * 6)
    assert at.analizar_orden(sesgado)["balanceado"] is False
    assert at.analizar_orden(_filas([10, 12], [6, 7])) is None


def test_la_plantilla_trae_la_columna_orden():
    oe4 = at.oe4
    assert "orden" in oe4.HOJAS["Tiempos"]


# ---------------------------------------------------------------------------------------------
# Figura y línea de comandos
# ---------------------------------------------------------------------------------------------

def test_de_punta_a_punta_escribe_informe_y_figura(tmp_path):
    from openpyxl import load_workbook
    libro = str(tmp_path / "verificacion.xlsx")
    at.oe4.crear_plantilla(libro)
    wb = load_workbook(libro)
    for i, (m, a, orden) in enumerate([(14, 9, (1, 2)), (12, 8, (2, 1)), (16, 10, (1, 2)), (13, 9, (2, 1)), (15, 11, (1, 2))]):
        wb["Tiempos"].append([f"T{i}", "manual", m, "gestion_interna", "juridica", "", orden[0]])
        wb["Tiempos"].append([f"T{i}", "asistida", a, "gestion_interna", "juridica", "", orden[1]])
    wb["SUS"].append(["R1", "analista"] + [4, 2] * 5 + ["si"])
    wb.save(libro)
    salida = tmp_path / "informe.md"
    assert at.main([libro, "--declarado", "14", "16", "--salida", str(salida)]) == 0
    texto = salida.read_text(encoding="utf-8")
    assert "Mediana de la diferencia" in texto and "Línea base medida" in texto and "Orden de las dos vías" in texto
    assert (tmp_path / "informe.png").stat().st_size > 1000
