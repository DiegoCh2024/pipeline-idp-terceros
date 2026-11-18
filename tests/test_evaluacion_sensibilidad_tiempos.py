# -*- coding: utf-8 -*-
"""M4: análisis de sensibilidad de la medición de tiempos (sin la sesión con una desviación, por estrato, antes y después de la
pausa, diferencia mínima de interés y meta). Solo agregados: ninguna tabla ni código por gestor. Datos inventados."""
import importlib.util
import json
import os
import re
import sys
from datetime import datetime

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, "scripts", "evaluacion", archivo))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


kit_m = _cargar("armar_kit_sens_t", "armar_kit_medicion.py")
ha = _cargar("hoja_de_apuntes_sens_t", "hoja_de_apuntes.py")
aac = _cargar("apuntes_a_captura_sens_t", "apuntes_a_captura.py")


def _sens():
    return _cargar("sensibilidad_tiempos_t", "sensibilidad_tiempos.py")


@pytest.fixture(scope="module")
def captura(tmp_path_factory):
    """Manual: secciones de 0:30 (con soporte: 1,5 min en natural, sin representantes; 2,0 en jurídica). Asistida: 0:30 en S01 y
    1:00 en las demás. Alertas 1 y un campo corregido en cada asistido."""
    from openpyxl import load_workbook
    base = tmp_path_factory.mktemp("sens")
    kit = str(base / "kit")
    kit_m.armar(kit, 3101, datetime(2026, 10, 18), excluidos_nit=frozenset(), gestores=4)
    apuntes = str(base / "apuntes.xlsx")
    ha.generar(kit, apuntes)
    wb = load_workbook(apuntes)
    for codigo in ("S01", "S02", "S03", "S04"):
        for fila in wb[codigo].iter_rows(min_row=ha.PRIMERA_FILA):
            if not isinstance(fila[0].value, int):
                continue
            if fila[3].value == "MANUAL":
                natural = fila[2].value in ("E1", "E2")
                for k, col in enumerate(ha.SOLO_MANUAL):
                    fila[col - 1].value = None if (natural and k == 1) else "0:30"
            else:
                fila[ha.COL_TOTAL - 1].value = "0:30" if codigo == "S01" else "1:00"
                fila[ha.SOLO_ASISTIDA[1] - 1].value = 1
                fila[ha.SOLO_ASISTIDA[2] - 1].value = 1
            fila[ha.COL_INCOMPLETO - 1].value = "no"
    wb["SUS_respuestas"]["C2"] = 4
    wb.save(apuntes)
    salida = str(base / "captura.xlsx")
    aac.convertir(kit, apuntes, salida, ajustes={"total_manual_suma_de_secciones": True})
    return salida


def test_el_analisis_principal_y_sin_la_sesion_con_desviacion(captura):
    s = _sens()
    r = s.analizar(captura, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=200)
    assert r["principal"]["n"] == 40 and r["sin_sesion"]["n"] == 30
    assert r["sin_sesion"]["mediana_asistida"] == 1.0
    assert r["principal"]["mediana_asistida"] == 1.0
    assert r["sin_sesion"]["proporcion_que_ahorra"] == 1.0


def test_por_estrato_con_diez_pares_cada_uno(captura):
    s = _sens()
    r = s.analizar(captura, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=200)
    e = r["por_estrato"]
    assert set(e) == {"E1", "E2", "E3", "E4"} and all(v["pares"] == 10 for v in e.values())
    assert e["E1"]["mediana_manual"] == 1.5 and e["E3"]["mediana_manual"] == 2.0
    assert e["E1"]["mediana_asistida"] == 1.0


def test_antes_y_despues_de_la_pausa_suman_todos_los_pares(captura):
    s = _sens()
    r = s.analizar(captura, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=200)
    m = r["por_mitad"]
    assert set(m) == {"antes de la pausa", "después de la pausa"}
    assert m["antes de la pausa"]["pares"] + m["después de la pausa"]["pares"] == 40


def test_la_diferencia_minima_de_interes_y_la_meta_se_juzgan_con_el_intervalo(captura):
    s = _sens()
    r = s.analizar(captura, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=200)
    d = r["delta"]
    assert d["pares_con_diferencia_mayor_o_igual"] == 0 and d["limite_inferior_supera_delta"] is False
    assert r["meta"]["mediana_asistida_en_la_meta"] is True


def test_alertas_y_campos_corregidos_se_cuentan_desde_las_observaciones(captura):
    s = _sens()
    r = s.analizar(captura, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=200)
    a = r["alertas"]
    assert a["tramites_asistidos"] == 40 and a["con_alertas_anotadas"] == 40
    assert a["con_al_menos_una_alerta"] == 40 and a["campos_corregidos"] == 40


def test_el_informe_no_trae_codigos_de_sesion_ni_de_par(captura, tmp_path):
    s = _sens()
    salida = str(tmp_path / "sensibilidad.md")
    assert s.main([captura, "--excluir-sesion", "S01", "--motivo", "el gestor dejó de revisar los campos señalados",
                   "--salida", salida, "--remuestreos", "200"]) == 0
    texto = open(salida, encoding="utf-8").read()
    assert not re.search(r"\bS0\d\b", texto) and not re.search(r"PAR-\d", texto)
    assert "dejó de revisar" in texto and "Por estrato" in texto
    datos = json.load(open(os.path.splitext(salida)[0] + ".json", encoding="utf-8"))
    assert not re.search(r"\bS0\d\b", json.dumps(datos)) and "pares" not in datos["principal"]


def test_la_meta_sale_del_inventario():
    s = _sens()
    assert s.meta_del_inventario() == (1.0, 1.5)


def test_la_composicion_manual_deja_fuera_los_pares_excluidos(captura, tmp_path):
    from openpyxl import load_workbook
    copia = str(tmp_path / "captura_excluida.xlsx")
    wb = load_workbook(captura)
    ws = wb["Tiempos_detalle"]
    enc = [c.value for c in ws[1]]
    primera = next(f for f in ws.iter_rows(min_row=2) if f[0].value)
    primera[enc.index("observaciones")].value = "excluido: secciones sin anotar"
    wb.save(copia)
    r = _sens().analizar(copia, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=100)
    assert r["principal"]["n"] == 39 and r["composicion_manual"]["tramites"] == 39


def test_el_json_trae_el_rango_de_las_diferencias_y_el_resumen_por_gestor_solo_agregado(captura):
    r = _sens().analizar(captura, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=100)
    assert r["rango_diferencia"] == [0.5, 1.5]
    g = r["por_gestor"]
    assert g["n_gestores"] == 4 and g["con_mediana_positiva"] == 4 and "medianas" not in g


def test_el_json_trae_las_diferencias_de_cada_estrato_ordenadas_y_sin_codigos(captura):
    # Para la figura de la tesis: una diferencia por par, agrupada por estrato, sin el par ni la sesión
    r = _sens().analizar(captura, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=100)
    d = r["diferencias_por_estrato"]
    assert set(d) == set(r["por_estrato"])
    for e, lista in d.items():
        assert len(lista) == r["por_estrato"][e]["pares"] and lista == sorted(lista)
        assert all(isinstance(x, float) for x in lista)
    assert sum(len(v) for v in d.values()) == r["principal"]["n"]


def test_hodges_lehmann_y_prueba_de_signos_con_valores_conocidos():
    # Revisión del 17 nov (I-02 e I-03): estimador de Hodges-Lehmann con su intervalo y prueba de signos entre sesiones
    s = _sens()
    estimacion, (bajo, alto) = s.hodges_lehmann([1.0, 2.0, 3.0])          # promedios de Walsh: 1; 1,5; 2; 2; 2,5; 3
    assert estimacion == 2.0 and bajo <= estimacion <= alto
    assert s.prueba_de_signos(4, 4) == pytest.approx(0.125)
    assert s.prueba_de_signos(0, 4) == pytest.approx(0.125)
    assert s.prueba_de_signos(3, 4) == pytest.approx(0.625)


def test_el_json_trae_hodges_lehmann_signos_entre_sesiones_y_rango_del_sus(captura):
    r = _sens().analizar(captura, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=100)
    hl = r["hodges_lehmann"]
    assert set(hl) == {"principal", "sin_sesion"}
    assert hl["principal"]["n"] == r["principal"]["n"] and hl["sin_sesion"]["n"] == r["sin_sesion"]["n"]
    assert hl["principal"]["ic"][0] <= hl["principal"]["estimacion"] <= hl["principal"]["ic"][1]
    sg = r["prueba_de_signos_entre_sesiones"]
    assert (sg["sesiones"], sg["a_favor_de_la_asistida"]) == (4, 4) and sg["p"] == pytest.approx(0.125)
    assert "puntajes" not in r["sus"]
    if r["sus"].get("n"):                       # la hoja de prueba no trae respuestas completas del SUS
        assert r["sus"]["minimo"] <= r["sus"]["media"] <= r["sus"]["maximo"]


def test_el_rango_del_sus_sale_de_los_puntajes_sin_publicarlos(captura, tmp_path):
    from openpyxl import load_workbook
    ruta = str(tmp_path / "con_sus.xlsx")
    wb = load_workbook(captura)
    ws = wb["SUS"]
    columnas = [c.value for c in ws[1]]
    for k, respuestas in enumerate(([5, 1] * 5, [4, 2] * 5)):
        fila = {"respondiente": f"R{k}", **{f"p{i + 1}": v for i, v in enumerate(respuestas)}}
        ws.append([fila.get(c) for c in columnas])
    wb.save(ruta)
    r = _sens().analizar(ruta, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=100)
    assert (r["sus"]["minimo"], r["sus"]["maximo"]) == (75.0, 100.0) and "puntajes" not in r["sus"]
