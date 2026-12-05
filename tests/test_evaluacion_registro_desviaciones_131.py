# -*- coding: utf-8 -*-
"""Verificación externa del borrador 130, puntos 1, 2 y 4: el estado de cada criterio que genera registro_desviaciones.py
(docs/medicion-2026-11-16-desviaciones.md) sigue a la Tabla 20 del borrador 131. La diferencia de exactitud separa el contraste
con el formulario impreso de la cota de lo guardado; los escenarios se cuentan por condición distinta, y los controles con casos
sembrados incluyen la carga y no cumplen el criterio del plan."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rd():
    spec = importlib.util.spec_from_file_location("rd_131", os.path.join(RAIZ, "scripts", "evaluacion", "registro_desviaciones.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _fila(criterios, inicio):
    return next(f for f in criterios if f[0].startswith(inicio))


def test_los_criterios_siguen_a_la_tabla_20_del_borrador_131():
    rd = _rd()
    criterios = rd.tabla_criterios(rd.cifras())
    exactitud = _fila(criterios, "Diferencia de exactitud")
    assert exactitud[1].startswith("Frente al formulario impreso: 0,244 (IC 95 % 0,205 a 0,281)")
    assert "frente a lo guardado en la plataforma: entre 0 y 0,202 (cota_plataforma.json)" in exactitud[1]
    assert "no es desfavorable en ninguno de los dos extremos de lo guardado" in exactitud[2]
    escenarios = _fila(criterios, "Errores de alto riesgo")
    assert "4 de 29 condiciones distintas con un error se aprueban solas" in escenarios[2]
    controles = _fila(criterios, "Controles con casos sembrados")
    assert "Carga: 18 de 25 documentos de otro tipo detectados (causales_sembradas_v1.json)" in controles[1]
    assert controles[2].startswith("No se cumple el criterio del plan (todos detectados, sin falsas alarmas)")
    assert "7 documentos de otro tipo ni 1 defecto parcialmente detectable" in controles[2]
    texto = " ".join(x for f in criterios for x in f)
    assert "Se cumple en lo detectable" not in texto and "de 30 combinaciones" not in texto
