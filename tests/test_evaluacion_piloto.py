# -*- coding: utf-8 -*-
"""D14 y M4-a (punto 3): resumen agregado del piloto de la medición de tiempos y exclusión de pares anotados como «excluido».

Los datos son inventados. El resumen nunca lista pares, puestos ni códigos: solo agregados."""
import importlib.util
import json
import os
import re
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, "scripts", "evaluacion", archivo))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


at = _cargar("analizar_tiempos_piloto_t", "analizar_tiempos.py")


def _resumir():
    return _cargar("resumir_piloto_t", "resumir_piloto.py")


# ---------------------------------------------------------------------------------------------
# Exclusión de pares en analizar_tiempos.py
# ---------------------------------------------------------------------------------------------

def _filas(manual, asistida, observaciones=None):
    filas = []
    for i, (m, a) in enumerate(zip(manual, asistida)):
        obs = (observaciones or {}).get(i, (None, None))
        filas.append({"tramite_id": f"T{i}", "via": "manual", "minutos": m, "orden": 1, "observaciones": obs[0]})
        filas.append({"tramite_id": f"T{i}", "via": "asistida", "minutos": a, "orden": 2, "observaciones": obs[1]})
    return filas


def test_un_par_anotado_como_excluido_sale_del_analisis_y_se_cuenta():
    filas = _filas([10, 12, 14, 99], [6, 7, 9, 1], {3: ("piloto; Excluido: el gestor ya había visto el gemelo", None)})
    r = at.analizar_tiempos(filas, remuestreos=100)
    assert r["n"] == 3 and r["pares_excluidos"] == 1 and r["trámites_con_una_sola_via"] == 0
    assert r["mediana_manual"] == 12 and r["mediana_asistida"] == 7


def test_basta_con_que_una_de_las_dos_filas_del_par_diga_excluido():
    filas = _filas([10, 12, 14, 99], [6, 7, 9, 1], {3: (None, "EXCLUIDO por desviación de la asignación")})
    assert at.analizar_tiempos(filas, remuestreos=100)["n"] == 3
    assert set(at.parear(filas)) == {"T0", "T1", "T2"}


def test_sin_la_palabra_excluido_no_se_excluye_nada():
    filas = _filas([10, 12, 14], [6, 7, 9], {0: ("incluye corrección por devolución", "se excluyó una pausa del tiempo activo")})
    r = at.analizar_tiempos(filas, remuestreos=100)
    assert r["n"] == 3 and r["pares_excluidos"] == 0


def test_el_informe_dice_cuantos_pares_se_excluyeron():
    filas = _filas([10, 12, 14, 99], [6, 7, 9, 1], {3: ("excluido", None)})
    texto = at.informe_md(at.analizar_tiempos(filas, remuestreos=100), {"n": 0})
    assert re.search(r"Pares excluidos[^\n]*: 1\.", texto)


# ---------------------------------------------------------------------------------------------
# Resumen del piloto
# ---------------------------------------------------------------------------------------------

MANUAL = [2.5, 2.8, 4.4, 4.2, 3.6, 4.1, 4.0, 4.4, 4.8, 5.1]
ASISTIDA = [1.2, 1.4, 1.6, 1.5, 1.5, 1.7, 1.8, 2.0, 1.6, 1.8]
PERSONA = ["natural"] * 5 + ["juridica"] * 5
PUESTO = ["A", "C", "B", "D", "E", "A", "C", "B", "D", "E"]


def _libro(tmp_path, excluido=0, reprocesos=(2, 7)):
    """Libro con la forma del piloto: Tiempos (una fila por trámite) y Secciones_manual (segundos por sección, con el puesto)."""
    from openpyxl import Workbook
    wb = Workbook()
    t = wb.active
    t.title = "Tiempos"
    t.append(["tramite_id", "via", "minutos", "flujo", "tipo_persona", "observaciones", "orden"])
    s = wb.create_sheet("Secciones_manual")
    s.append(["par", "puesto", "estrato", "gemelo", "via", "orden_registro", "seccion", "segundos", "minutos", "con_soporte_documental"])
    for i, (m, a) in enumerate(zip(MANUAL, ASISTIDA)):
        par = f"PAR-{i + 1:02d}"
        nota = "piloto; excluido: gemelo ya visto" if i == excluido else "piloto"
        t.append([par, "manual", m, "gestion_interna", PERSONA[i], nota, 1])
        t.append([par, "asistida", a, "gestion_interna", PERSONA[i], nota, 2])
        con_soporte = m * 60
        if i in reprocesos:
            s.append([par, PUESTO[i], "E2", "a", "manual", 9, "Corrección por devolución: sección bancaria", 30, 0.5, "si"])
            con_soporte -= 30
        s.append([par, PUESTO[i], "E2", "a", "manual", 1, "Información básica", con_soporte, con_soporte / 60, "si"])
        s.append([par, PUESTO[i], "E2", "a", "manual", 2, "PEP", 30, 0.5, "no"])
        s.append([par, PUESTO[i], "E2", "a", "manual", 3, "Carga de documentos", 30, 0.5, "aparte"])
    ruta = str(tmp_path / "piloto.xlsx")
    wb.save(ruta)
    return ruta


def test_el_resumen_cuenta_pares_excluidos_reprocesos_y_puestos(tmp_path):
    rp = _resumir()
    r = rp.resumir(rp.leer(_libro(tmp_path)), delta=2.0, remuestreos=200)
    assert r["pares_medidos"] == 10 and r["pares_excluidos"] == 1 and r["pares_validos"] == 9
    assert r["puestos"] == 5 and r["tramites_manuales_con_reproceso"] == 2
    assert r["orden"]["manual_primero"] == 9 and r["orden"]["asistida_primero"] == 0 and r["orden"]["balanceado"] is False
    assert r["tiempos"]["wilcoxon"]["n"] == 9 and r["tiempos"]["proporcion_que_ahorra"] == 1.0
    assert r["pares_con_diferencia_mayor_o_igual_que_delta"] == sum(1 for m, a in list(zip(MANUAL, ASISTIDA))[1:] if m - a >= 2.0)
    assert r["desviacion_de_las_diferencias_con_los_excluidos"] != r["tiempos"]["desviacion_diferencias"]


def test_el_resumen_compone_el_tiempo_manual_por_tipo_de_seccion(tmp_path):
    rp = _resumir()
    r = rp.resumir(rp.leer(_libro(tmp_path)), delta=2.0, remuestreos=200)
    c = r["composicion_manual"]
    assert c["tramites"] == 10 and c["mediana_sin_soporte_min"] == 0.5 and c["mediana_carga_min"] == 0.5
    assert c["mediana_con_soporte_min"] == pytest.approx(4.15)
    assert 0.5 < c["mediana_de_la_proporcion_con_soporte"] < 1.0


def test_el_informe_es_exploratorio_y_no_lista_pares_ni_puestos(tmp_path):
    rp = _resumir()
    salida = str(tmp_path / "resumen_piloto.md")
    assert rp.main([_libro(tmp_path), "--salida", salida, "--remuestreos", "200"]) == 0
    texto = open(salida, encoding="utf-8").read()
    minusculas = texto.lower()
    assert "no es la medición" in minusculas and "exploratori" in minusculas and "no balanceado" in minusculas
    assert not re.search(r"PAR-\d", texto) and not re.search(r"[Pp]uesto [A-E]\b", texto)
    datos = json.load(open(os.path.splitext(salida)[0] + ".json", encoding="utf-8"))
    assert datos["pares_validos"] == 9 and len(datos["sha256_del_libro"]) == 64
    assert "pares" not in datos["tiempos"], "el JSON no guarda los tiempos de cada par"
    assert not re.search(r"PAR-\d", json.dumps(datos))


def test_delta_sale_del_inventario():
    rp = _resumir()
    assert rp.delta_del_inventario() == 2


def test_el_resumen_trae_el_tiempo_manual_por_grupo_de_secciones_sin_celdas_de_un_solo_tramite(tmp_path):
    rp = _resumir()
    r = rp.resumir(rp.leer(_libro(tmp_path)), delta=2.0, remuestreos=100)
    grupos = {g["grupo"]: g for g in r["secciones_manual"]}
    assert grupos["Información básica"]["tramites"] == 10
    assert grupos["Secciones sin soporte documental"]["mediana_min"] == 0.5 and grupos["Carga de documentos"]["tramites"] == 10
    assert grupos["Correcciones por devolución"]["tramites"] == 2 and grupos["Correcciones por devolución"]["mediana_min"] == 0.5
    assert grupos["Total del trámite"]["tramites"] == 10
    assert all(g["tramites"] >= 2 for g in r["secciones_manual"]), "un grupo con un solo trámite no se publica"
    texto = rp.informe_md(r)
    assert "Información básica" in texto and "Correcciones por devolución" in texto


def test_un_grupo_de_secciones_con_un_solo_tramite_se_omite(tmp_path):
    rp = _resumir()
    r = rp.resumir(rp.leer(_libro(tmp_path, reprocesos=(2,))), delta=2.0, remuestreos=100)
    assert "Correcciones por devolución" not in {g["grupo"] for g in r["secciones_manual"]}
    assert r["tramites_manuales_con_reproceso"] == 1


def test_la_seccion_de_forma_de_pago_y_banco_es_informacion_bancaria_y_un_cero_no_cuenta():
    rp = _resumir()
    secciones = []
    for i in range(1, 4):
        par = f"PAR-{i:02d}"
        secciones += [{"par": par, "seccion": "7. Forma de pago y banco", "segundos": 60, "con_soporte_documental": "si"},
                      {"par": par, "seccion": "2. Información básica", "segundos": 120, "con_soporte_documental": "si"},
                      {"par": par, "seccion": "3. Representantes legales", "segundos": 0 if i < 3 else 90,
                       "con_soporte_documental": "si"}]
    grupos = {g["grupo"]: g for g in rp._secciones_manual(secciones)}
    assert grupos["Información bancaria"]["tramites"] == 3 and grupos["Información bancaria"]["mediana_min"] == 1.0
    assert grupos["Información básica"]["mediana_min"] == 2.0
    assert "Representantes, junta directiva y socios" not in grupos, "con un solo trámite que la hizo, el grupo no se publica"
