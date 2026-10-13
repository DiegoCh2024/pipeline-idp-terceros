# -*- coding: utf-8 -*-
"""Estadística de las fases de evaluación, contra valores conocidos (calculados con R / tablas) y propiedades."""
import importlib.util
import math
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("estadistica", os.path.join(RAIZ, "scripts", "evaluacion", "estadistica.py"))
est = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(est)


def test_wilson_valores_conocidos():
    bajo, alto = est.wilson(5, 10)
    assert bajo == pytest.approx(0.2366, abs=1e-3) and alto == pytest.approx(0.7634, abs=1e-3)
    bajo, alto = est.wilson(0, 10)
    assert bajo == pytest.approx(0.0, abs=1e-12) and alto == pytest.approx(0.2775, abs=1e-3)
    assert est.wilson(0, 0) == (None, None)


def test_wilson_nunca_sale_de_0_y_1_y_se_estrecha_con_n():
    for k, n in ((0, 5), (5, 5), (1, 1)):
        bajo, alto = est.wilson(k, n)
        assert 0 <= bajo <= alto <= 1
    a, b = est.wilson(80, 100)
    c, d = est.wilson(800, 1000)
    assert (d - c) < (b - a)


def test_prueba_binomial_exacta_valores_conocidos():
    assert est.prueba_binomial(7, 10, 0.5) == pytest.approx(0.34375)       # binom.test(7, 10)
    assert est.prueba_binomial(5, 10, 0.5) == pytest.approx(1.0)
    assert est.prueba_binomial(0, 10, 0.5) == pytest.approx(2 / 1024)
    # P(X >= 8) con p = 0,3: 45·0,3^8·0,7^2 + 10·0,3^9·0,7 + 0,3^10; la cola inferior no tiene valores tan improbables
    assert est.prueba_binomial(8, 10, 0.3) == pytest.approx(0.0015904, abs=1e-6)


@pytest.mark.parametrize("x,gl,esperado", [(3.841459, 1, 0.05), (5.991465, 2, 0.05), (11.070498, 5, 0.05), (6.634897, 1, 0.01)])
def test_chi2_sf_valores_criticos_conocidos(x, gl, esperado):
    assert est.chi2_sf(x, gl) == pytest.approx(esperado, abs=1e-5)


def test_chi_cuadrado_de_bondad_de_ajuste():
    estadistico, gl, p = est.chi_cuadrado_bondad([20, 30, 50], [33.333333, 33.333333, 33.333334])
    assert gl == 2 and estadistico == pytest.approx(14.0, abs=1e-3) and p == pytest.approx(0.000912, abs=1e-5)
    with pytest.raises(ValueError):
        est.chi_cuadrado_bondad([1, 2], [5, 5])


def test_wilcoxon_exacto_todas_positivas():
    r = est.wilcoxon_pareado([1, 2, 3, 4, 5])
    assert r["w_mas"] == 15 and r["w_menos"] == 0 and r["p"] == pytest.approx(2 / 32) and r["metodo"] == "exacta"


def test_wilcoxon_ejemplo_de_depresion_de_la_documentacion_de_r():
    x = [1.83, 0.50, 1.62, 2.48, 1.68, 1.88, 1.55, 3.06, 1.30]
    y = [0.878, 0.647, 0.598, 2.05, 1.06, 1.29, 1.06, 3.14, 1.29]
    r = est.wilcoxon_pareado([a - b for a, b in zip(x, y)])
    assert r["w_mas"] == 40 and r["p"] == pytest.approx(0.0390625, abs=1e-6)   # wilcox.test(x, y, paired = TRUE)


def test_wilcoxon_descarta_los_ceros_y_usa_la_aproximacion_con_empates():
    r = est.wilcoxon_pareado([0, 0, 2, 2, 2, 3, -1, 4, 5, 6, 7, 8])
    assert r["n"] == 10 and r["metodo"] == "aproximación normal" and 0 < r["p"] < 0.05
    assert est.wilcoxon_pareado([0, 0, 0])["n"] == 0


def test_wilcoxon_simetrico_no_rechaza():
    r = est.wilcoxon_pareado([-3, -2, -1, 1, 2, 3])
    assert r["p"] == pytest.approx(1.0) and r["r"] == pytest.approx(0.0)


def test_tamano_del_efecto_crece_con_la_consistencia():
    fuerte = est.wilcoxon_pareado(list(range(1, 21)))
    debil = est.wilcoxon_pareado([5, -4, 3, -2, 1, 6, -7, 2, -3, 4, -1, 5])
    assert fuerte["r"] > debil["r"]


def test_diferencia_minima_detectable():
    d = est.diferencia_minima_detectable(2.0, 20)
    assert d == pytest.approx((1.959964 + 0.841621) * 2.0 / math.sqrt(20) / math.sqrt(0.955), rel=1e-4)
    assert est.diferencia_minima_detectable(2.0, 80) < d
    assert est.diferencia_minima_detectable(2.0, 1) is None


def test_bootstrap_es_repetible_y_cubre_el_estadistico():
    datos = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    media = lambda xs: sum(xs) / len(xs)
    a = est.bootstrap(datos, media, remuestreos=500, semilla=1)
    b = est.bootstrap(datos, media, remuestreos=500, semilla=1)
    c = est.bootstrap(datos, media, remuestreos=500, semilla=2)
    assert a == b and a != c
    assert a[0] < 5.5 < a[1]
    assert est.bootstrap([], media) == (None, None)


def test_bootstrap_se_estrecha_con_mas_datos():
    media = lambda xs: sum(xs) / len(xs)
    chico = est.bootstrap(list(range(10)), media, remuestreos=400)
    grande = est.bootstrap(list(range(10)) * 20, media, remuestreos=400)
    assert (grande[1] - grande[0]) < (chico[1] - chico[0])


def test_auc_casos_limite():
    assert est.auc([0.9, 0.8, 0.2, 0.1], [1, 1, 0, 0]) == 1.0
    assert est.auc([0.1, 0.2, 0.8, 0.9], [1, 1, 0, 0]) == 0.0
    assert est.auc([0.5, 0.5, 0.5, 0.5], [1, 1, 0, 0]) == 0.5
    assert est.auc([0.9, 0.8], [1, 1]) is None


def test_brier_y_curva_de_confiabilidad():
    assert est.brier([1, 0, 1], [1, 0, 1]) == 0.0
    assert est.brier([0.5, 0.5], [1, 0]) == 0.25
    filas = est.curva_de_confiabilidad([i / 100 for i in range(100)], [1 if i >= 50 else 0 for i in range(100)], grupos=10)
    assert len(filas) == 10 and filas[0]["observado"] == 0.0 and filas[-1]["observado"] == 1.0
    assert sum(f["n"] for f in filas) == 100


def test_curva_precision_recall():
    puntos = est.curva_precision_recall([0.9, 0.8, 0.7, 0.6], [1, 1, 0, 1])
    por_umbral = {u: (p, r) for u, p, r in puntos}
    assert por_umbral[0.8] == (1.0, pytest.approx(2 / 3)) and por_umbral[0.6] == (0.75, 1.0)


def test_resumen_numerico():
    r = est.resumen_numerico([1, 2, 3, 4])
    assert r["n"] == 4 and r["mediana"] == 2.5 and r["media"] == 2.5 and r["minimo"] == 1 and r["maximo"] == 4
    assert est.resumen_numerico([])["media"] is None
