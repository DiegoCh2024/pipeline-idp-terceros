# -*- coding: utf-8 -*-
"""Los casos sembrados (Tabla K1) y el puntaje (Tablas M1 y M2) se calcularon antes de congelar la versión 1; se reproducen con
la versión 2 y se comparan con lo registrado."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("reproducir_con_v2_t",
                                               os.path.join(RAIZ, "scripts", "evaluacion", "reproducir_con_v2.py"))
rv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rv)


def test_los_casos_sembrados_se_comparan_sin_los_casos_individuales():
    a = {"resumen": {"limpios": 200}, "por_defecto": {"E01": {"detectados": 25}}, "casos": [1, 2]}
    b = {"resumen": {"limpios": 200}, "por_defecto": {"E01": {"detectados": 25}}, "casos": [3]}
    assert rv.k1_igual(a, b)
    b["por_defecto"]["E01"]["detectados"] = 24
    assert not rv.k1_igual(a, b)


def test_se_leen_las_lineas_del_puntaje():
    texto = ("Personas jurídicas limpias, pago por transferencia: n=30 mínimo=94.8 mediana=94.8 máximo=94.8 | >= 95: 0 | "
             ">= 92: 30\n  razón social distinta en la cámara: mediana=90.5 | aprobarían solos: 0 de 30\n")
    p = rv.leer_puntaje(texto)
    assert p["Personas jurídicas limpias, pago por transferencia"] == {"n": 30, "minimo": 94.8, "mediana": 94.8,
                                                                      "maximo": 94.8, "ge_95": 0, "ge_92": 30}
    assert p["razón social distinta en la cámara"] == {"mediana": 90.5, "aprobarian_solos": 0, "de": 30}
