# -*- coding: utf-8 -*-
"""M4-a: identificadores repetidos que fallan con claridad, y sensibilidad por gestor del análisis de tiempos."""
import importlib.util
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("analizar_tiempos_g", os.path.join(RAIZ, "scripts", "evaluacion", "analizar_tiempos.py"))
at = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(at)


def _par(tramite, gestor, manual, asistida):
    return [{"tramite_id": tramite, "via": "manual", "minutos": manual, "gestor": gestor},
            {"tramite_id": tramite, "via": "asistida", "minutos": asistida, "gestor": gestor}]


def _tres_gestores():
    filas = []
    for i, (m, a) in enumerate([(10, 7), (11, 7), (9, 7)]):
        filas += _par(f"P{i}-G01", "G01", m, a)           # diferencias 3, 4, 2
    for i, (m, a) in enumerate([(8, 7), (9, 7)]):
        filas += _par(f"P{i + 3}-G02", "G02", m, a)       # 1, 2
    for i, (m, a) in enumerate([(6, 7), (6.5, 7), (7, 7)]):
        filas += _par(f"P{i + 5}-G03", "G03", m, a)       # -1, -0.5, 0
    return filas


# ---------------------------------------------------------------------------------------------
# Identificadores repetidos
# ---------------------------------------------------------------------------------------------

def test_un_identificador_repetido_en_la_misma_via_falla_con_su_nombre():
    filas = _par("PAR-01", "G01", 10, 6) + [{"tramite_id": "PAR-01", "via": "manual", "minutos": 12, "gestor": "G02"}]
    with pytest.raises(ValueError) as e:
        at.parear(filas)
    assert "PAR-01" in str(e.value) and "manual" in str(e.value)
    assert "12" not in str(e.value)


def test_las_dos_vias_del_mismo_identificador_no_son_un_repetido():
    assert set(at.parear(_par("PAR-01", "G01", 10, 6))) == {"PAR-01"}


def test_el_programa_termina_con_2_si_hay_repetidos(tmp_path, capsys):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Tiempos"
    ws.append(["tramite_id", "via", "minutos", "flujo", "tipo_persona", "observaciones", "orden"])
    ws.append(["PAR-01", "manual", 10, "gestion_interna", None, None, 1])
    ws.append(["PAR-01", "manual", 11, "gestion_interna", None, None, 1])
    ws.append(["PAR-01", "asistida", 6, "gestion_interna", None, None, 2])
    ruta = tmp_path / "v.xlsx"
    wb.save(ruta)
    assert at.main([str(ruta), "--salida", str(tmp_path / "informe.md")]) == 2
    assert "PAR-01" in capsys.readouterr().err
    assert not (tmp_path / "informe.md").exists()


# ---------------------------------------------------------------------------------------------
# Sensibilidad por gestor
# ---------------------------------------------------------------------------------------------

def test_cuenta_cuantos_gestores_ganan_y_el_rango_de_sus_medianas():
    r = at.analizar_por_gestor(_tres_gestores(), remuestreos=300)
    assert r["suficiente"] and r["n_gestores"] == 3
    assert r["con_mediana_positiva"] == 2
    assert (r["mediana_minima"], r["mediana_maxima"]) == (-0.5, 3)
    assert r["pares_por_gestor"] == (2, 3)


def test_el_intervalo_que_remuestrea_gestores_contiene_la_mediana_agrupada():
    r = at.analizar_por_gestor(_tres_gestores(), remuestreos=500)
    bajo, alto = r["ic_por_gestor"]
    assert bajo <= r["mediana_agrupada"] <= alto


def test_sin_columna_gestor_o_con_un_solo_gestor_se_dice_y_no_se_inventa():
    sin = [{k: v for k, v in f.items() if k != "gestor"} for f in _tres_gestores()]
    assert at.analizar_por_gestor(sin)["suficiente"] is False
    uno = _par("P0-G01", "G01", 10, 6) + _par("P1-G01", "G01", 9, 6)
    assert at.analizar_por_gestor(uno)["suficiente"] is False


def test_el_informe_resume_por_gestor_y_nunca_lista_codigos():
    t = at.analizar_tiempos(_tres_gestores(), remuestreos=100)
    g = at.analizar_por_gestor(_tres_gestores(), remuestreos=100)
    assert "detalle" not in g, "el resultado no guarda nada por gestor: solo agregados"
    md = at.informe_md(t, {"n": 0}, por_gestor=g)
    assert "Sensibilidad por gestor" in md and "2 de 3" in md and "no se generaliza" in md
    assert not any(c in md for c in ("G01", "G02", "G03")), "una fila por gestor permitiría adivinar quién es quién"


def test_ya_no_existe_la_opcion_de_imprimir_una_tabla_por_gestor(tmp_path):
    with pytest.raises(SystemExit) as e:
        at.main([str(tmp_path / "x.xlsx"), "--detalle-gestores"])
    assert e.value.code == 2


def test_las_notas_del_informe_describen_pares_gemelos_y_no_hablan_de_precarga():
    md = at.informe_md(at.analizar_tiempos(_tres_gestores(), remuestreos=50), {"n": 0})
    assert "precargad" not in md, "el prototipo no precarga nada en la plataforma"
    assert "gemelos" in md and "mismo gestor" in md
    assert "no incluye la carga en el ERP" in md
    assert "protocolo" in md, "hasta dónde llega el tiempo asistido lo define el protocolo y debe declararse"
