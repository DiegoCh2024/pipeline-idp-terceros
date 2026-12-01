# -*- coding: utf-8 -*-
"""Rango intercuartil de los tiempos y intervalo de Wilson de la exactitud manual (correcciones del asesor, borrador 102)."""
import importlib.util
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("ric_y_wilson", os.path.join(RAIZ, "scripts", "evaluacion", "ric_y_wilson.py"))
ryw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ryw)


def test_cuartiles_con_el_metodo_lineal_de_numpy():
    assert ryw.cuartiles([1, 2, 3, 4]) == pytest.approx((1.75, 3.25))
    assert ryw.cuartiles([5]) == (5, 5)
    assert ryw.cuartiles([3, 1, 2]) == pytest.approx((1.5, 2.5))     # ordena antes de interpolar


def test_cuartiles_coinciden_con_numpy_si_esta_instalado():
    np = pytest.importorskip("numpy")
    datos = [-2.43, -0.1, 0.62, 1.52, 1.9, 2.67, 3.42, 4.2, 7.0]
    assert ryw.cuartiles(datos) == pytest.approx(tuple(np.percentile(datos, [25, 75])))


def test_wilson_de_una_proporcion_conocida():
    bajo, alto = ryw.wilson(285, 377)
    assert round(bajo, 3) == 0.710 and round(alto, 3) == 0.797
    assert ryw.wilson(0, 10)[0] == 0.0


def test_resumen_exige_reproducir_la_mediana_publicada():
    grupo = ryw.resumir([1.0, 2.0, 3.0], mediana_publicada=2.0)
    assert grupo == {"n": 3, "mediana": 2.0, "q1": 1.5, "q3": 2.5}
    with pytest.raises(ValueError, match="no reproduce"):
        ryw.resumir([1.0, 2.0, 3.0], mediana_publicada=2.1)


def test_diferencias_por_tipo_de_persona_salen_de_los_estratos():
    difs = {"E1": [-1.0, 0.0], "E2": [1.0], "E3": [2.0, 3.0], "E4": [4.0]}
    tipos = ryw.diferencias_por_tipo(difs)
    assert sorted(tipos["natural"]) == [-1.0, 0.0, 1.0] and sorted(tipos["juridica"]) == [2.0, 3.0, 4.0]


def test_minutos_por_grupo_de_secciones_como_resumir_piloto():
    secciones = [
        {"par": "1", "segundos": 60, "con_soporte_documental": "Sí", "seccion": "x"},
        {"par": "1", "segundos": 30, "con_soporte_documental": "no", "seccion": "y"},
        {"par": "2", "segundos": 120, "con_soporte_documental": "si", "seccion": "x"},
        {"par": "2", "segundos": 0, "con_soporte_documental": "no", "seccion": "y"},      # sección en 0:00: no se hizo
        {"par": "3", "segundos": 90, "con_soporte_documental": "aparte", "seccion": "z"},
    ]
    grupos = ryw.minutos_por_grupo(secciones, lambda s, c: {"si": "Con", "no": "Sin", "aparte": "Carga"}[c],
                                   ["Con", "Sin", "Carga", "Total del trámite"])
    assert sorted(grupos["Con"]) == [1.0, 2.0]
    assert "Sin" not in grupos and "Carga" not in grupos           # un grupo con un solo trámite no se publica
    assert sorted(grupos["Total del trámite"]) == [1.5, 1.5, 2.0]


def test_formato_en_espanol_y_en_ingles():
    assert ryw.rango_texto({"q1": 0.4, "q3": 2.904}) == "0,40 a 2,90"
    assert ryw.rango_texto({"q1": 0.4, "q3": 2.904}, ingles=True) == "0.40 to 2.90"
