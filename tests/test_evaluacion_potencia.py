# -*- coding: utf-8 -*-
"""D-04′ (ronda 5): además de la precisión, el tamaño del conjunto de prueba se justifica con la potencia de la regla del límite
inferior, el tamaño efectivo del micro-F1 por el agrupamiento de los campos y el tamaño para McNemar (Connor, 1987)."""
import importlib.util
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("tamano_potencia_t", os.path.join(RAIZ, "scripts", "evaluacion", "tamano_conjunto_prueba.py"))
tc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tc)


def test_la_regla_del_limite_inferior_exige_unos_240_documentos():
    # p0 = 0,90, p1 = 0,95, alfa unilateral 0,025 y potencia 0,80 (aproximación normal): 238,03, se redondea hacia arriba
    assert tc.n_por_potencia(0.90, 0.95) == 239


def test_la_potencia_con_238_es_de_ochenta_por_ciento_y_con_141_menor():
    assert tc.potencia_con_n(0.90, 0.95, 239) == pytest.approx(0.80, abs=0.01)
    assert tc.potencia_con_n(0.90, 0.95, 141) < 0.80


def test_el_tamano_efectivo_crece_con_los_campos_y_baja_con_la_correlacion():
    assert tc.n_efectivo(100, 1, 0.3) == pytest.approx(100)
    assert tc.n_efectivo(100, 7, 0.0) == pytest.approx(700)
    assert tc.n_efectivo(100, 7, 0.2) < tc.n_efectivo(100, 7, 0.1)
    assert tc.documentos_para_n_efectivo(238, 7, 0.2) == 75     # 238 × (1 + 6 × 0,2) / 7 = 74,8


def test_connor_con_mas_discordantes_exige_mas_pares():
    assert tc.n_connor(0.20, 0.05) > tc.n_connor(0.10, 0.05) > 0


def test_el_calculo_trae_los_cuatro_bloques():
    d = tc.calcular()
    assert {"minimo_para_semiamplitud", "potencia", "micro_f1", "connor"} <= set(d)
    assert d["potencia"]["n_requerido"] == 239
