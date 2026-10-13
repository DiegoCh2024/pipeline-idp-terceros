# -*- coding: utf-8 -*-
"""M5: calendario de festivos de Colombia y concentración de trámites al cierre del mes."""
import importlib.util
import os
import random
from datetime import date, timedelta

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, "scripts", "evaluacion", ruta))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


cal = _cargar("calendario_colombia_t", "calendario_colombia.py")
con = _cargar("analizar_concentracion_t", "analizar_concentracion.py")


# ---------------------------------------------------------------------------------------------
# Calendario
# ---------------------------------------------------------------------------------------------

def test_festivos_de_2026_son_los_del_calendario_oficial():
    esperados = {date(2026, m, d) for m, d in [(1, 1), (1, 12), (3, 23), (4, 2), (4, 3), (5, 1), (5, 18), (6, 8), (6, 15), (6, 29),
                                              (7, 20), (8, 7), (8, 17), (10, 12), (11, 2), (11, 16), (12, 8), (12, 25)]}
    assert cal.festivos(2026) == esperados


def test_festivos_de_2025_incluyen_la_coincidencia_del_30_de_junio():
    esperados = {date(2025, m, d) for m, d in [(1, 1), (1, 6), (3, 24), (4, 17), (4, 18), (5, 1), (6, 2), (6, 23), (6, 30), (7, 20),
                                              (8, 7), (8, 18), (10, 13), (11, 3), (11, 17), (12, 8), (12, 25)]}
    assert cal.festivos(2025) == esperados


@pytest.mark.parametrize("anio,pascua", [(2024, date(2024, 3, 31)), (2025, date(2025, 4, 20)), (2026, date(2026, 4, 5)), (2027, date(2027, 3, 28))])
def test_domingo_de_pascua(anio, pascua):
    assert cal.pascua(anio) == pascua


def test_los_festivos_trasladados_caen_en_lunes():
    for anio in (2024, 2025, 2026, 2027):
        for mes, dia in ((1, 6), (3, 19), (6, 29), (8, 15), (10, 12), (11, 1), (11, 11)):
            movido = cal._al_lunes_siguiente(date(anio, mes, dia))
            assert movido.weekday() == 0 and movido in cal.festivos(anio) and 0 <= (movido - date(anio, mes, dia)).days <= 6


def test_dias_habiles():
    assert cal.es_habil(date(2026, 10, 9)) is True            # viernes
    assert cal.es_habil(date(2026, 10, 10)) is False          # sábado
    assert cal.es_habil(date(2026, 10, 12)) is False          # festivo (lunes)
    assert len(cal.dias_habiles_del_mes(2026, 10)) == 21      # 22 días entre semana menos el festivo del 12 de octubre
    assert cal.dias_del_mes(2026, 2) == 28 and cal.dias_del_mes(2024, 2) == 29 and cal.dias_del_mes(2026, 12) == 31


def test_el_quinto_dia_habil_desde_el_final():
    # octubre de 2026 termina en sábado 31: los hábiles finales son lun 26, mar 27, mié 28, jue 29 y vie 30
    assert cal.inicio_de_los_ultimos_n_habiles(2026, 10, 5) == date(2026, 10, 26)


# ---------------------------------------------------------------------------------------------
# Proporciones esperadas con los días reales
# ---------------------------------------------------------------------------------------------

def test_la_proporcion_esperada_depende_de_los_dias_del_mes_y_no_es_un_23_fijo():
    assert con.esperada(2026, 2, "ultimos_7_dias") == pytest.approx(7 / 28)
    assert con.esperada(2026, 1, "ultimos_7_dias") == pytest.approx(7 / 31)
    assert con.esperada(2026, 4, "ultimos_7_dias") == pytest.approx(7 / 30)


def test_la_ventana_de_cinco_habiles_cubre_mas_de_cinco_dias_calendario_si_hay_fin_de_semana():
    inicio, ultimo = con.ventana(2026, 10, "ultimos_5_habiles")
    assert (inicio, ultimo) == (date(2026, 10, 26), date(2026, 10, 31))
    assert con.esperada(2026, 10, "ultimos_5_habiles") == pytest.approx(6 / 31)


# ---------------------------------------------------------------------------------------------
# Análisis
# ---------------------------------------------------------------------------------------------

def _fechas_uniformes(meses, por_mes, semilla=1):
    rng = random.Random(semilla)
    fechas = []
    for anio, mes in meses:
        dias = cal.dias_del_mes(anio, mes)
        fechas += [date(anio, mes, rng.randint(1, dias)) for _ in range(por_mes)]
    return fechas


def test_con_fechas_uniformes_no_hay_concentracion():
    r = con.analizar(_fechas_uniformes([(2026, m) for m in range(4, 10)], 200))
    g = r["global"]["ultimos_7_dias"]
    assert g["p_binomial"] > 0.05 and abs(g["observada"] - g["esperada"]) < 0.04
    assert g["wilson"][0] < g["esperada"] < g["wilson"][1]


def test_con_una_concentracion_clara_las_pruebas_la_detectan():
    fechas = []
    for mes in range(4, 10):
        dias = cal.dias_del_mes(2026, mes)
        fechas += [date(2026, mes, dias - (i % 7)) for i in range(60)] + [date(2026, mes, 1 + (i % 20)) for i in range(40)]
    g = con.analizar(fechas)["global"]["ultimos_7_dias"]
    assert g["observada"] == pytest.approx(0.6) and g["p_binomial"] < 1e-6 and g["chi"]["p"] < 1e-6


def test_la_esperada_global_pondera_cada_mes_por_su_numero_de_tramites():
    fechas = [date(2026, 2, 1)] * 10 + [date(2026, 1, 1)] * 30
    g = con.analizar(fechas)["global"]["ultimos_7_dias"]
    assert g["esperada"] == pytest.approx((10 * 7 / 28 + 30 * 7 / 31) / 40)


def test_el_binomial_de_probabilidades_distintas_coincide_con_la_clasica_si_son_iguales():
    est = con.est
    assert est.poisson_binomial_p([0.5] * 10, 7) == pytest.approx(est.prueba_binomial(7, 10, 0.5))
    assert est.poisson_binomial_p([0.3] * 10, 8) == pytest.approx(est.prueba_binomial(8, 10, 0.3))
    with pytest.raises(ValueError):
        est.poisson_binomial_p([0.5] * 3, 5)


def test_el_chi_cuadrado_avisa_si_un_esperado_es_menor_que_5():
    fechas = [date(2026, 3, 31)] * 3 + [date(2026, 3, 10)] * 2
    texto = con.informe_md(con.analizar(fechas))
    assert "menor que 5" in texto


def test_por_dia_del_mes_y_por_mes_se_cuentan():
    r = con.analizar([date(2026, 4, 30), date(2026, 4, 30), date(2026, 5, 1)])
    assert r["por_dia_del_mes"][30] == 2 and r["por_dia_del_mes"][1] == 1
    assert [f["n"] for f in r["por_mes"]["ultimos_7_dias"]] == [2, 1]


# ---------------------------------------------------------------------------------------------
# Entrada, informe y línea de comandos
# ---------------------------------------------------------------------------------------------

def test_lee_varios_formatos_de_fecha_y_filtra(tmp_path):
    ruta = tmp_path / "i.csv"
    ruta.write_text("fecha_inicio,flujo\n2026-04-30,gestion_interna\n30/04/2026,gestion_interna\n2026-05-01,vinculacion\n", encoding="utf-8")
    assert con.leer_fechas(str(ruta)) == [date(2026, 4, 30)] * 2 + [date(2026, 5, 1)]
    assert con.leer_fechas(str(ruta), filtro=("flujo", "gestion_interna")) == [date(2026, 4, 30)] * 2


def test_una_fecha_ilegible_se_informa_con_su_fila(tmp_path):
    ruta = tmp_path / "i.csv"
    ruta.write_text("fecha_inicio\n2026-04-30\nayer\n", encoding="utf-8")
    with pytest.raises(ValueError) as e:
        con.leer_fechas(str(ruta))
    assert "fila 3" in str(e.value)


def test_de_punta_a_punta_escribe_informe_y_figura(tmp_path):
    ruta = tmp_path / "i.csv"
    fechas = _fechas_uniformes([(2026, m) for m in range(4, 8)], 60)
    ruta.write_text("fecha_inicio\n" + "\n".join(f.isoformat() for f in fechas) + "\n", encoding="utf-8")
    salida = tmp_path / "oe1.md"
    assert con.main([str(ruta), "--salida", str(salida)]) == 0
    texto = salida.read_text(encoding="utf-8")
    assert "Prueba binomial exacta" in texto and "Chi-cuadrado" in texto and "Supuestos" in texto
    assert (tmp_path / "oe1.png").stat().st_size > 1000
