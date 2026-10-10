# -*- coding: utf-8 -*-
"""
Casos sembrados: el criterio de aceptación de los paquetes es cero omisiones silenciosas en los defectos que se pueden
detectar. Todo es sintético (semilla fija). Los defectos que por diseño no se pueden detectar se siembran igual y se
verifica que se reporten como tales, para que la medición no dé una falsa tranquilidad.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import casos_sembrados as cs  # noqa: E402


@pytest.fixture(scope="module")
def evaluacion():
    return cs.evaluar(cs.construir_conjunto(semilla=5, n_limpios=40, n_por_defecto=8))


def test_el_conjunto_es_reproducible_con_la_misma_semilla():
    a = [(c["id"], c["defecto"], c["spec"]["nit"]) for c in cs.construir_conjunto(3, 5, 2)]
    b = [(c["id"], c["defecto"], c["spec"]["nit"]) for c in cs.construir_conjunto(3, 5, 2)]
    assert a == b


def test_los_casos_limpios_no_generan_falsas_alarmas(evaluacion):
    assert evaluacion["resumen"]["casos_limpios"] == 40 and evaluacion["resumen"]["falsas_alarmas"] == 0


def test_cero_omisiones_silenciosas_en_los_defectos_detectables(evaluacion):
    r = evaluacion["resumen"]
    assert r["casos_detectables"] > 0
    assert r["omisiones_silenciosas_detectables"] == 0 and r["defectos_detectables_que_pasaron_como_listo"] == 0


def test_cada_defecto_detectable_tiene_casos_y_se_detecta_en_todos(evaluacion):
    for identificador, d in evaluacion["por_defecto"].items():
        if d["detectable"] and not d["parcial"]:
            assert d["casos"] > 0, identificador
            assert d["detectados"] == d["casos"], (identificador, d["descripcion"])


def test_los_defectos_indetectables_por_diseno_salen_como_listos_y_se_reportan_aparte(evaluacion):
    r = evaluacion["resumen"]
    assert r["casos_indetectables_por_diseno"] > 0
    assert r["indetectables_que_pasaron_como_listo"] == r["casos_indetectables_por_diseno"]


def test_el_digito_de_verificacion_uno_deja_pasar_algunos_cambios_de_un_digito():
    """Límite del módulo 11 de la DIAN: con DV 1, el resto 1 y el resto 10 dan el mismo dígito."""
    from idp_terceros.rut import calcular_dv_nit
    nit = "821885128"
    assert calcular_dv_nit(nit) == 1
    colisiones = [m for i in range(len(nit)) for d in "0123456789" if d != nit[i]
                  for m in [nit[:i] + d + nit[i + 1:]] if calcular_dv_nit(m) == 1]
    assert colisiones
