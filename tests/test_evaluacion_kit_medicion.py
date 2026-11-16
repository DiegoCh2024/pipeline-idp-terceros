# -*- coding: utf-8 -*-
"""M4-c: armador del kit de la medición de tiempos (documentos sintéticos, asignación, hoja de captura, manifiesto)."""
import csv
import hashlib
import importlib.util
import json
import os
import re
from collections import Counter
from datetime import datetime

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("armar_kit_medicion_t", os.path.join(RAIZ, "scripts", "evaluacion", "armar_kit_medicion.py"))
kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kit)

HOY = datetime(2026, 10, 18)
SEMILLA = 3101


# ---------------------------------------------------------------------------------------------
# Asignación (sin documentos)
# ---------------------------------------------------------------------------------------------

def test_cada_sesion_tiene_un_par_por_estrato_y_dos_manual_primero_y_dos_asistida_primero():
    a = kit.asignar(SEMILLA)
    assert len(a["sesiones"]) == 10 and len(a["pares"]) == 40
    for s in a["sesiones"]:
        assert sorted(p["estrato"] for p in s["pares"]) == ["E1", "E2", "E3", "E4"]
        assert Counter(p["secuencia"] for p in s["pares"]) == {"MA": 2, "AM": 2}


def test_cada_estrato_queda_con_cinco_manual_primero_y_cinco_asistida_primero():
    a = kit.asignar(SEMILLA)
    por_estrato = {e: Counter() for e in ("E1", "E2", "E3", "E4")}
    for s in a["sesiones"]:
        for p in s["pares"]:
            por_estrato[p["estrato"]][p["secuencia"]] += 1
    assert all(c == {"MA": 5, "AM": 5} for c in por_estrato.values())


def test_el_gemelo_que_va_por_la_via_manual_se_reparte_por_igual_en_cada_estrato():
    a = kit.asignar(SEMILLA)
    for e in ("E1", "E2", "E3", "E4"):
        assert Counter(p["gemelo_manual"] for p in a["pares"] if p["estrato"] == e) == {"a": 5, "b": 5}


def test_la_primera_y_la_segunda_via_coinciden_con_la_secuencia_y_el_gemelo():
    a = kit.asignar(SEMILLA)
    gemelo_manual = {p["par"]: p["gemelo_manual"] for p in a["pares"]}
    for s in a["sesiones"]:
        for p in s["pares"]:
            primera, segunda = ("manual", "asistida") if p["secuencia"] == "MA" else ("asistida", "manual")
            assert (p["primera_via"], p["segunda_via"]) == (primera, segunda)
            otro = "b" if gemelo_manual[p["par"]] == "a" else "a"
            esperado = {"manual": gemelo_manual[p["par"]], "asistida": otro}
            assert p["gemelo_primera_via"] == esperado[primera] and p["gemelo_segunda_via"] == esperado[segunda]


def test_los_codigos_de_sesion_no_identifican_personas_y_las_posiciones_van_de_1_a_4():
    a = kit.asignar(SEMILLA)
    codigos = [s["codigo"] for s in a["sesiones"]]
    assert len(set(codigos)) == 10 and all(re.fullmatch(r"S\d\d", c) for c in codigos)
    for s in a["sesiones"]:
        assert sorted(p["posicion"] for p in s["pares"]) == [1, 2, 3, 4]


def test_la_asignacion_es_reproducible_y_cambia_con_la_semilla():
    assert kit.asignar(SEMILLA) == kit.asignar(SEMILLA)
    assert kit.asignar(SEMILLA) != kit.asignar(SEMILLA + 1)


def test_un_numero_impar_de_sesiones_no_se_puede_balancear():
    with pytest.raises(ValueError):
        kit.asignar(SEMILLA, n_sesiones=9)


# ---------------------------------------------------------------------------------------------
# Terceros
# ---------------------------------------------------------------------------------------------

def test_los_terceros_cumplen_el_estrato_y_los_gemelos_tienen_un_numero_de_personas_cercano():
    pares = kit.elegir_terceros(SEMILLA, HOY, 10, excluidos_nit=frozenset())
    assert {e: len(v) for e, v in pares.items()} == {"E1": 10, "E2": 10, "E3": 10, "E4": 10}
    personas = lambda t: len(t["representantes"]) + len(t["socios"])
    for e in ("E1", "E2"):
        assert all(a["tipo_persona"] == b["tipo_persona"] == "natural" for a, b in pares[e])
    for a, b in pares["E3"]:
        assert a["tipo_persona"] == b["tipo_persona"] == "juridica"
        assert personas(a) in (1, 2) and personas(b) in (1, 2) and abs(personas(a) - personas(b)) <= 1
    for a, b in pares["E4"]:
        assert personas(a) >= 4 and personas(b) >= 4 and abs(personas(a) - personas(b)) <= 1


def test_un_nit_excluido_no_se_usa():
    sin = kit.elegir_terceros(SEMILLA, HOY, 10, excluidos_nit=frozenset())
    primero = sin["E1"][0][0]["nit"]
    con = kit.elegir_terceros(SEMILLA, HOY, 10, excluidos_nit=frozenset({primero}))
    usados = {t["nit"] for lista in con.values() for par in lista for t in par}
    assert primero not in usados


def test_los_nit_del_piloto_y_de_la_familiarizacion_no_se_reutilizan():
    excluidos = kit.nit_del_piloto(HOY)
    assert len(excluidos) > 40
    pares = kit.elegir_terceros(SEMILLA, HOY, 10, excluidos_nit=excluidos)
    usados = {t["nit"] for lista in pares.values() for par in lista for t in par}
    assert not usados & excluidos


# ---------------------------------------------------------------------------------------------
# Kit completo
# ---------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def armado(tmp_path_factory):
    salida = tmp_path_factory.mktemp("kit")
    registro = kit.armar(str(salida), SEMILLA, HOY, excluidos_nit=frozenset())
    return str(salida), registro


def _manifiesto(salida):
    with open(os.path.join(salida, "4_verdad_y_manifiesto", "manifiesto_sha256.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_el_manifiesto_tiene_la_huella_correcta_de_cada_archivo(armado):
    salida, _ = armado
    filas = _manifiesto(salida)
    assert len(filas) == 10 * 2 * 1 + 10 * 2 * 2 + 10 * 2 * 3 + 10 * 2 * 3, "E1 solo RUT; E2 RUT y banco; E3 y E4 los tres"
    for f in filas:
        with open(os.path.join(salida, f["archivo"]), "rb") as p:
            assert hashlib.sha256(p.read()).hexdigest() == f["sha256"]


def test_los_documentos_de_cada_estrato_son_los_que_trae_ese_tramite(armado):
    salida, _ = armado
    por_carpeta = {}
    for f in _manifiesto(salida):
        por_carpeta.setdefault((f["par"], f["gemelo"]), set()).add(f["archivo"].rsplit("_", 1)[-1])
    esperado = {"E1": {"RUT.pdf"}, "E2": {"RUT.pdf", "BANCO.pdf"}, "E3": {"RUT.pdf", "CAMARA.pdf", "BANCO.pdf"},
                "E4": {"RUT.pdf", "CAMARA.pdf", "BANCO.pdf"}}
    estrato_de = {f["par"]: f["estrato"] for f in _manifiesto(salida)}
    assert len(por_carpeta) == 80
    for (par, _), docs in por_carpeta.items():
        assert docs == esperado[estrato_de[par]]


def test_los_codigos_de_tercero_son_unicos_en_todo_el_kit(armado):
    salida, _ = armado
    with open(os.path.join(salida, "4_verdad_y_manifiesto", "verdad_kit.json"), encoding="utf-8") as f:
        verdad = json.load(f)
    assert len(verdad) == 80 and len(set(verdad)) == 80
    assert all(re.fullmatch(r"MED-\d{3}", c) for c in verdad)
    codigos_en_archivos = {os.path.basename(f["archivo"]).split("_")[0] for f in _manifiesto(salida)}
    assert codigos_en_archivos == set(verdad)


def test_se_lista_cada_nit_una_vez_para_que_el_administrador_lo_busque_en_la_copia_de_calidad(armado):
    salida, _ = armado
    with open(os.path.join(salida, "4_verdad_y_manifiesto", "nits_a_verificar.csv"), encoding="utf-8") as f:
        nits = [fila["nit"] for fila in csv.DictReader(f)]
    assert len(nits) == 80 and len(set(nits)) == 80


def test_la_hoja_de_captura_trae_las_hojas_del_protocolo_y_las_filas_ya_asignadas(armado):
    from openpyxl import load_workbook
    salida, _ = armado
    wb = load_workbook(os.path.join(salida, "3_hoja_de_captura.xlsx"))
    assert {"Leeme", "Asignacion", "Tiempos_detalle", "Secciones_manual", "Ficha_proveedor_exento", "Tiempos", "SUS",
            "Parametros"} <= set(wb.sheetnames)
    ws = wb["Tiempos_detalle"]
    cabecera = [c.value for c in ws[1]]
    assert {"par", "codigo_sesion", "estrato", "gemelo", "via", "orden", "tiempo_activo_min", "incompleto_si_no"} <= set(cabecera)
    assert not any(any(m in str(c).lower() for m in ("nombre", "hora", "cargo")) for c in cabecera), "ni nombres ni horas del día"
    assert ws.max_row == 81, "una fila por trámite (80), ya con el par, el código de sesión, la vía, el gemelo y el orden"
    filas = [dict(zip(cabecera, [c.value for c in r])) for r in ws.iter_rows(min_row=2)]
    assert Counter(f["via"] for f in filas) == {"manual": 40, "asistida": 40}
    assert Counter(f["orden"] for f in filas) == {1: 40, 2: 40}
    assert all(f["tiempo_activo_min"] is None for f in filas), "los tiempos los pone el observador, desde el cronómetro"


def test_el_leeme_dice_la_fecha_la_vigencia_y_las_reglas_de_la_medicion(armado):
    from openpyxl import load_workbook
    salida, _ = armado
    texto = " ".join(str(c.value) for c in load_workbook(os.path.join(salida, "3_hoja_de_captura.xlsx"))["Leeme"]["A"])
    assert "2026-10-18" in texto and "2026-10-28" in texto
    assert "últimos siete días" in texto.lower() or "ultimos siete dias" in texto.lower()
    assert "cronómetro" in texto.lower() and "orden" in texto.lower()
    assert "sin valor legal" in texto.lower() or "sintétic" in texto.lower()


def test_hay_una_hoja_imprimible_por_sesion_sin_espacio_para_nombres(armado):
    salida, _ = armado
    html = open(os.path.join(salida, "5_hojas_de_asignacion", "hojas_de_asignacion.html"), encoding="utf-8").read()
    assert html.count('class="sesion"') == 10 and "page-break" in html
    assert "<input" not in html and "nombre" not in html.lower()


def test_el_registro_del_kit_deja_la_semilla_la_fecha_y_la_vigencia(armado):
    _, registro = armado
    assert registro["semilla"] == SEMILLA and registro["fecha_generacion"] == "2026-10-18"
    assert registro["valido_hasta"] == "2026-10-28" and registro["pares"] == 40 and registro["sesiones"] == 10


def test_el_mismo_kit_con_la_misma_semilla_y_fecha_da_las_mismas_huellas(armado, tmp_path):
    salida, _ = armado
    otra = tmp_path / "otro"
    kit.armar(str(otra), SEMILLA, HOY, excluidos_nit=frozenset())
    assert _manifiesto(str(otra)) == _manifiesto(salida)


def test_no_se_sobrescribe_un_kit_existente(armado):
    salida, _ = armado
    with pytest.raises(FileExistsError):
        kit.armar(salida, SEMILLA, HOY, excluidos_nit=frozenset())


# ---------------------------------------------------------------------------------------------
# Vigencia del RUT en la plataforma y NIT ya usados (carga técnica del 14 y 15 de noviembre de 2026)
# ---------------------------------------------------------------------------------------------

def test_ningun_rut_supera_los_29_dias_el_ultimo_dia_de_vigencia_del_kit(armado):
    """La plataforma rechazó la fecha de los RUT de 32 días o más y aceptó los de hasta 29. El kit vale VIGENCIA_DIAS."""
    salida, _ = armado
    with open(os.path.join(salida, "4_verdad_y_manifiesto", "verdad_kit.json"), encoding="utf-8") as f:
        verdad = json.load(f)
    edades = [(HOY - datetime.strptime(v["fecha_rut"], "%d-%m-%Y")).days for v in verdad.values()]
    assert min(edades) >= 0 and max(edades) + kit.VIGENCIA_DIAS <= 29
    assert len(set(edades)) > 5, "las fechas siguen variando entre terceros"


def test_los_nit_de_un_kit_anterior_se_pueden_excluir(armado, tmp_path):
    salida, _ = armado
    anteriores = kit.leer_nits([os.path.join(salida, "4_verdad_y_manifiesto", "nits_a_verificar.csv")])
    assert len(anteriores) == 80 and all(n.isdigit() for n in anteriores)
    otro = tmp_path / "otro_kit"
    kit.armar(str(otro), SEMILLA, HOY, excluidos_nit=frozenset(anteriores))
    nuevos = kit.leer_nits([str(otro / "4_verdad_y_manifiesto" / "nits_a_verificar.csv")])
    assert len(nuevos) == 80 and not (nuevos & anteriores)


# ---------------------------------------------------------------------------------------------
# Una sola sesión por gestor (4 gestores, 10 pares cada uno), 16 de noviembre de 2026
# ---------------------------------------------------------------------------------------------

def test_cuatro_gestores_tienen_una_sesion_de_10_pares_cada_uno():
    a = kit.asignar_por_gestor(SEMILLA, n_gestores=4)
    assert [s["codigo"] for s in a["sesiones"]] == ["S01", "S02", "S03", "S04"]
    assert all(len(s["pares"]) == 10 for s in a["sesiones"]) and len(a["pares"]) == 40
    assert all(sorted(p["posicion"] for p in s["pares"]) == list(range(1, 11)) for s in a["sesiones"])
    assert len({p["par"] for s in a["sesiones"] for p in s["pares"]}) == 40


def test_cada_sesion_tiene_cinco_y_cinco_y_dos_o_tres_pares_de_cada_estrato():
    a = kit.asignar_por_gestor(SEMILLA, n_gestores=4)
    for s in a["sesiones"]:
        assert Counter(p["secuencia"] for p in s["pares"]) == {"MA": 5, "AM": 5}
        por_estrato = Counter(p["estrato"] for p in s["pares"])
        assert set(por_estrato) == {"E1", "E2", "E3", "E4"} and set(por_estrato.values()) <= {2, 3}
        for e, n in por_estrato.items():
            ma = sum(1 for p in s["pares"] if p["estrato"] == e and p["secuencia"] == "MA")
            assert ma in ((1,) if n == 2 else (1, 2)), "dentro de un estrato y una sesión, el orden queda lo más parejo posible"


def test_cada_estrato_suma_10_pares_con_cinco_y_cinco_y_gemelos_repartidos():
    a = kit.asignar_por_gestor(SEMILLA, n_gestores=4)
    todos = [p for s in a["sesiones"] for p in s["pares"]]
    gemelo_manual = {p["par"]: p["gemelo_manual"] for p in a["pares"]}
    for e in ("E1", "E2", "E3", "E4"):
        del_estrato = [p for p in todos if p["estrato"] == e]
        assert len(del_estrato) == 10
        assert Counter(p["secuencia"] for p in del_estrato) == {"MA": 5, "AM": 5}
        assert Counter(gemelo_manual[p["par"]] for p in del_estrato) == {"a": 5, "b": 5}
    for p in todos:
        primera, segunda = ("manual", "asistida") if p["secuencia"] == "MA" else ("asistida", "manual")
        assert (p["primera_via"], p["segunda_via"]) == (primera, segunda)
        manual = gemelo_manual[p["par"]]
        esperado = {"manual": manual, "asistida": "b" if manual == "a" else "a"}
        assert p["gemelo_primera_via"] == esperado[primera] and p["gemelo_segunda_via"] == esperado[segunda]


def test_la_asignacion_por_gestor_es_reproducible_y_cambia_con_la_semilla():
    assert kit.asignar_por_gestor(SEMILLA) == kit.asignar_por_gestor(SEMILLA)
    assert kit.asignar_por_gestor(SEMILLA) != kit.asignar_por_gestor(SEMILLA + 1)


def test_el_kit_de_cuatro_gestores_tiene_80_tramites_y_la_hoja_marca_la_pausa(tmp_path):
    from openpyxl import load_workbook
    salida = str(tmp_path / "kit4")
    registro = kit.armar(salida, SEMILLA, HOY, excluidos_nit=frozenset(), gestores=4)
    assert registro["sesiones"] == 4 and registro["pares"] == 40 and registro["terceros"] == 80
    wb = load_workbook(os.path.join(salida, "3_hoja_de_captura.xlsx"))
    filas = [f for f in wb["Tiempos_detalle"].iter_rows(min_row=2, values_only=True) if f[0]]
    assert len(filas) == 80
    por_sesion = Counter(f[1] for f in filas)
    assert por_sesion == {"S01": 20, "S02": 20, "S03": 20, "S04": 20}
    html = open(os.path.join(salida, "5_hojas_de_asignacion", "hojas_de_asignacion.html"), encoding="utf-8").read()
    assert html.count("PAUSA") == 4
    leeme = " ".join(str(c.value) for c in wb["Leeme"]["A"] if c.value)
    assert "20 trámites" in leeme and "pausa" in leeme.lower()
