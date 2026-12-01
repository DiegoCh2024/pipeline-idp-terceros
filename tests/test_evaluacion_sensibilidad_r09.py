# -*- coding: utf-8 -*-
"""Revisión de la asesora del 27 de noviembre de 2026, tarea R09: el par excluido como cota inferior, el método de cada intervalo y
Wilcoxon rotulado sin ajustar. Datos inventados."""
import importlib.util
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sens():
    spec = importlib.util.spec_from_file_location("sens_r09", os.path.join(RAIZ, "scripts", "evaluacion", "sensibilidad_tiempos.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules["sens_r09"] = m
    spec.loader.exec_module(m)
    return m


def _fila(par, via, minutos, observaciones="", gestor="S01", orden=1):
    return {"tramite_id": f"{par}-{gestor}", "par": par, "gestor": gestor, "via": via, "minutos": minutos, "orden": orden,
            "observaciones": observaciones}


TIEMPOS = [_fila("PAR-01", "manual", 4.0), _fila("PAR-01", "asistida", 2.0, orden=2),
           _fila("PAR-02", "manual", 3.0, orden=2), _fila("PAR-02", "asistida", 2.5),
           _fila("PAR-03", "manual", 5.0), _fila("PAR-03", "asistida", 1.0, orden=2),
           _fila("PAR-04", "manual", None, "excluido: secciones sin anotar"), _fila("PAR-04", "asistida", 1.0, orden=2)]
SECCIONES = [{"par": "PAR-04", "codigo_sesion": "S01", "via": "manual", "con_soporte_documental": "si", "minutos": 1.0},
             {"par": "PAR-04", "codigo_sesion": "S01", "via": "manual", "con_soporte_documental": "si", "minutos": 0.5},
             {"par": "PAR-04", "codigo_sesion": "S01", "via": "manual", "con_soporte_documental": "no", "minutos": 2.0},
             {"par": "PAR-01", "codigo_sesion": "S01", "via": "manual", "con_soporte_documental": "si", "minutos": 9.0}]


def test_r09_el_excluido_entra_con_la_suma_de_sus_secciones_con_soporte_como_cota_inferior():
    s = _sens()
    pares = s.pares_con_excluidos_como_cota(TIEMPOS, SECCIONES)
    assert len(pares) == 4
    m, a, _, _ = pares["PAR-04-S01"]
    assert (m, a) == (1.5, 1.0)                     # sin la sección sin soporte ni las de otro par
    assert s.pares_con_excluidos_como_cota(TIEMPOS[:6], SECCIONES).keys() == s.at.parear(TIEMPOS[:6]).keys()


def test_r09_el_analisis_de_pares_usa_el_mismo_metodo_que_el_principal():
    s = _sens()
    sin_excluido = s.analisis_de_pares(s.at.parear(TIEMPOS), remuestreos=500)
    principal = s.at.analizar_tiempos(TIEMPOS, remuestreos=500)
    assert sin_excluido["n"] == principal["n"] == 3
    assert sin_excluido["mediana_diferencia"] == principal["mediana_diferencia"]
    assert tuple(sin_excluido["mediana_diferencia_ic"]) == tuple(principal["mediana_diferencia_ic"])
    assert sin_excluido["wilcoxon"]["p"] == principal["wilcoxon"]["p"]


def test_r09_el_informe_dice_el_metodo_de_cada_intervalo_y_rotula_wilcoxon_sin_ajustar():
    s = _sens()
    texto = "\n".join(s.metodos_md())
    for frase in ("bootstrap percentil", str(s.at.REMUESTREOS), str(s.at.SEMILLA), "Walsh", "aproximación normal", "sin ajustar"):
        assert frase in texto
    bloque = "\n".join(s._bloque("x", {"suficiente": True, "n": 3, "mediana_manual": 4.0, "mediana_asistida": 2.0,
                                        "mediana_diferencia": 1.5, "mediana_diferencia_ic": (0.5, 3.0), "proporcion_que_ahorra": 1.0,
                                        "wilcoxon": {"metodo": "exacta", "p": 0.25, "r": 0.9}}))
    assert "sin ajustar" in bloque
