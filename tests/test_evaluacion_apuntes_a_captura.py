# -*- coding: utf-8 -*-
"""M4: de la hoja de apuntes de la sesión a la hoja de captura del kit (Tiempos_detalle, Secciones_manual y SUS), lista para
preparar_tiempos.py y analizar_tiempos.py. Datos inventados."""
import importlib.util
import os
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


kit_m = _cargar("armar_kit_aac_t", "armar_kit_medicion.py")
ha = _cargar("hoja_de_apuntes_aac_t", "hoja_de_apuntes.py")
pt = _cargar("preparar_tiempos_aac_t", "preparar_tiempos.py")


def _aac():
    return _cargar("apuntes_a_captura_t", "apuntes_a_captura.py")


@pytest.fixture(scope="module")
def kit_y_apuntes(tmp_path_factory):
    """Kit de 4 gestores y su hoja de apuntes llena con tiempos inventados: manual, secciones de 0:30 (total = suma);
    asistida, 1:30 con la extracción al minuto. Una interrupción en S01 y un trámite incompleto en S02."""
    from openpyxl import load_workbook
    base = tmp_path_factory.mktemp("aac")
    kit = str(base / "kit")
    kit_m.armar(kit, 3101, datetime(2026, 10, 18), excluidos_nit=frozenset(), gestores=4)
    apuntes = str(base / "apuntes.xlsx")
    ha.generar(kit, apuntes)
    wb = load_workbook(apuntes)
    for codigo in ("S01", "S02", "S03", "S04"):
        ws = wb[codigo]
        for fila in ws.iter_rows(min_row=ha.PRIMERA_FILA):
            if not isinstance(fila[0].value, int):
                if fila[0].value and "PAUSA" in str(fila[0].value):
                    fila[ha.COL_TOTAL - 1].value = "15:00"
                continue
            if fila[3].value == "MANUAL":
                for col in ha.SOLO_MANUAL:
                    fila[col - 1].value = "0:30"
                fila[ha.COL_TOTAL - 1].value = "4:00"
            else:
                fila[ha.SOLO_ASISTIDA[0] - 1].value = "1:00"
                fila[ha.SOLO_ASISTIDA[1] - 1].value = 2
                fila[ha.SOLO_ASISTIDA[2] - 1].value = 1
                fila[ha.COL_TOTAL - 1].value = "1:30"
            fila[ha.COL_INCOMPLETO - 1].value = "no"
        if codigo == "S01":
            primera = next(f for f in ws.iter_rows(min_row=ha.PRIMERA_FILA)
                           if isinstance(f[0].value, int) and f[3].value == "ASISTIDA")
            primera[ha.COL_INTERRUPCION - 1].value = "0:20"
            primera[ha.COL_INTERRUPCION].value = "llamada"
        if codigo == "S02":
            tercera = next(f for f in ws.iter_rows(min_row=ha.PRIMERA_FILA) if f[0].value == 3)
            tercera[ha.COL_INCOMPLETO - 1].value = "sí"
    wb["SUS_respuestas"].append([5, "gestor", 5, 1, 5, 1, 5, 1, 5, 1, 5, 1, "Sí"])
    wb.save(apuntes)
    salida = str(base / "captura.xlsx")
    resumen = _aac().convertir(kit, apuntes, salida, ensayo=True)
    return kit, salida, resumen


def _detalle(salida):
    from openpyxl import load_workbook
    ws = load_workbook(salida)["Tiempos_detalle"]
    filas = list(ws.iter_rows(values_only=True))
    enc = [str(c) for c in filas[0]]
    return [dict(zip(enc, f)) for f in filas[1:] if f[0]]


def test_cada_tramite_tiene_su_tiempo_activo_segun_la_via(kit_y_apuntes):
    _, salida, resumen = kit_y_apuntes
    detalle = _detalle(salida)
    assert len(detalle) == 80 and resumen["tramites"] == 80
    manual = [d for d in detalle if d["via"] == "manual"]
    asistida = [d for d in detalle if d["via"] == "asistida"]
    # manual: suma de las secciones con soporte documental (información básica, representantes, fiscal, pago y banco)
    assert {d["tiempo_activo_min"] for d in manual} == {2.0}
    assert {d["tiempo_total_min"] for d in manual} == {4.0}
    # asistida: el total menos las interrupciones
    activos = sorted({d["tiempo_activo_min"] for d in asistida})
    assert activos == [pytest.approx(1.5 - 20 / 60), 1.5]
    assert all(d["vuelta_1_min"] == 1.0 for d in asistida)


def test_interrupciones_incompletos_y_alertas_quedan_registrados(kit_y_apuntes):
    _, salida, _ = kit_y_apuntes
    detalle = _detalle(salida)
    con_interrupcion = [d for d in detalle if d["interrupciones_min"]]
    assert len(con_interrupcion) == 1 and con_interrupcion[0]["causa_interrupcion"] == "llamada"
    assert sum(1 for d in detalle if d["incompleto_si_no"] == "sí") == 1
    assert all("alertas: 2; campos corregidos: 1" in str(d["observaciones"]) for d in detalle if d["via"] == "asistida")


def test_las_secciones_de_la_via_manual_pasan_a_su_hoja_con_el_soporte(kit_y_apuntes):
    from openpyxl import load_workbook
    _, salida, _ = kit_y_apuntes
    ws = load_workbook(salida)["Secciones_manual"]
    filas = [f for f in ws.iter_rows(min_row=2, values_only=True) if f[0]]
    assert len(filas) == 40 * 8
    soporte = {f[6]: f[9] for f in filas}
    assert soporte["2. Información básica"] == "si" and soporte["4. PEP y activos virtuales"] == "no"
    assert soporte["9. Documentos adjuntos"] == "aparte"


def test_el_sus_pasa_y_un_ensayo_queda_marcado(kit_y_apuntes):
    from openpyxl import load_workbook
    _, salida, resumen = kit_y_apuntes
    wb = load_workbook(salida)
    sus = [f for f in wb["SUS"].iter_rows(min_row=2, values_only=True) if f[0] is not None]
    assert len(sus) == 1 and sus[0][2] == 5
    assert resumen["ensayo"] is True
    assert any("ENSAYO" in str(c.value) for c in wb["Leeme"]["A"] if c.value)


def test_la_salida_la_acepta_preparar_tiempos(kit_y_apuntes):
    from openpyxl import load_workbook
    _, salida, _ = kit_y_apuntes
    filas = pt.normalizar_filas([dict(zip([c.value for c in load_workbook(salida)["Tiempos_detalle"][1]], f))
                                 for f in load_workbook(salida)["Tiempos_detalle"].iter_rows(min_row=2, values_only=True) if f[0]])
    r = pt.preparar(filas)
    assert r["errores"] == []
    assert len(r["tiempos"]) == 78 and r["resumen"]["pares_incompletos"] == 1 and r["resumen"]["pares_completos"] == 39


def test_un_tiempo_mal_escrito_detiene_la_conversion_y_dice_donde(kit_y_apuntes, tmp_path):
    from openpyxl import load_workbook
    kit, _, _ = kit_y_apuntes
    apuntes = str(tmp_path / "apuntes.xlsx")
    ha.generar(kit, apuntes)
    wb = load_workbook(apuntes)
    fila = next(f for f in wb["S03"].iter_rows(min_row=ha.PRIMERA_FILA) if f[0].value == 4)
    fila[ha.COL_TOTAL - 1].value = "dos minutos"
    wb.save(apuntes)
    with pytest.raises(ValueError, match="S03.*4"):
        _aac().convertir(kit, apuntes, str(tmp_path / "captura.xlsx"))


# ---------------------------------------------------------------------------------------------
# Ajustes documentados (medición del 16 de noviembre de 2026): cómo se anotó, sin cambiar ningún tiempo medido
# ---------------------------------------------------------------------------------------------

def _apuntes_como_la_sesion(kit, ruta):
    """Hoja llena como en la sesión real: el total asistido en «Fin de la extracción», sin total manual, la sección 3 vacía en
    personas naturales, interrupciones escritas 0:0 y 0:8."""
    from openpyxl import load_workbook
    ha.generar(kit, ruta)
    wb = load_workbook(ruta)
    for codigo in ("S01", "S02", "S03", "S04"):
        for fila in wb[codigo].iter_rows(min_row=ha.PRIMERA_FILA):
            if not isinstance(fila[0].value, int):
                continue
            if fila[3].value == "MANUAL":
                natural = fila[2].value in ("E1", "E2")
                for k, col in enumerate(ha.SOLO_MANUAL):
                    fila[col - 1].value = None if (natural and k == 1) else "0:30"
            else:
                fila[ha.SOLO_ASISTIDA[0] - 1].value = "1:30"
            fila[ha.COL_INCOMPLETO - 1].value = "no"
            fila[ha.COL_INTERRUPCION - 1].value = "0:0"
    wb.save(ruta)
    return wb


def test_los_ajustes_de_la_sesion_se_aplican_y_quedan_registrados(kit_y_apuntes, tmp_path):
    from openpyxl import load_workbook
    kit, _, _ = kit_y_apuntes
    apuntes = str(tmp_path / "apuntes.xlsx")
    wb = _apuntes_como_la_sesion(kit, apuntes)
    asistidas = [f for f in wb["S01"].iter_rows(min_row=ha.PRIMERA_FILA) if isinstance(f[0].value, int) and f[3].value == "ASISTIDA"]
    manuales = [f for f in wb["S02"].iter_rows(min_row=ha.PRIMERA_FILA) if isinstance(f[0].value, int) and f[3].value == "MANUAL"]
    asistidas[0][ha.COL_INTERRUPCION - 1].value = "0:20"           # pregunta después de terminar: no se resta
    manuales[0][ha.COL_INTERRUPCION - 1].value = "0:8"
    wb.save(apuntes)
    ajustes = {"total_asistida_desde_extraccion": True, "total_manual_suma_de_secciones": True, "cero_como_vacio": True,
               "segundos_de_un_digito": True,
               "interrupcion_despues_del_fin": [{"sesion": "S01", "tramite": asistidas[0][0].value}],
               "excluidos": [{"sesion": "S03", "tramite": 1, "motivo": "secciones sin anotar"}]}
    salida = str(tmp_path / "captura.xlsx")
    r = _aac().convertir(kit, apuntes, salida, ajustes=ajustes)
    detalle = _detalle(salida)
    asi = [d for d in detalle if d["via"] == "asistida"]
    man = [d for d in detalle if d["via"] == "manual"]
    assert {d["tiempo_activo_min"] for d in asi} == {1.5} and all(d["vuelta_1_min"] is None for d in asi)
    assert {d["tiempo_total_min"] for d in man} == {3.5, 4.0}              # 7 u 8 secciones de 0:30
    assert {d["tiempo_activo_min"] for d in man} == {1.5, 2.0}             # con soporte: 3 en natural, 4 en jurídica
    assert sum(1 for d in detalle if d["interrupciones_min"]) == 1         # solo el 0:8 (8 s), en un trámite manual
    assert any("después del fin" in str(d["observaciones"]) for d in asi)
    assert sum(1 for d in detalle if "excluido" in str(d["observaciones"]).lower()) == 2, "los dos trámites del par"
    for clave in ("total_asistida_desde_extraccion", "total_manual_suma_de_secciones", "cero_como_vacio",
                  "segundos_de_un_digito", "interrupcion_despues_del_fin", "excluidos"):
        assert r["ajustes_aplicados"][clave] >= 1, clave
    leeme = " ".join(str(c.value) for c in load_workbook(salida)["Leeme"]["A"] if c.value)
    assert "Ajustes de anotación" in leeme


def test_sin_ajustes_un_tiempo_de_un_solo_digito_en_los_segundos_es_un_error(kit_y_apuntes, tmp_path):
    from openpyxl import load_workbook
    kit, _, _ = kit_y_apuntes
    apuntes = str(tmp_path / "apuntes.xlsx")
    wb = _apuntes_como_la_sesion(kit, apuntes)
    fila = next(f for f in wb["S02"].iter_rows(min_row=ha.PRIMERA_FILA) if isinstance(f[0].value, int))
    fila[ha.COL_INTERRUPCION - 1].value = "0:8"
    wb.save(apuntes)
    with pytest.raises(ValueError, match="minutos:segundos"):
        _aac().convertir(kit, apuntes, str(tmp_path / "captura.xlsx"))
    # con solo el cero aceptado, el 0:8 de S02 sigue siendo un error y se informa con su sesión
    with pytest.raises(ValueError, match="S02"):
        _aac().convertir(kit, apuntes, str(tmp_path / "captura2.xlsx"), ajustes={"cero_como_vacio": True})
