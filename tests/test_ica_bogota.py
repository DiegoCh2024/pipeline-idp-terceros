# -*- coding: utf-8 -*-
"""
ICA de Bogotá por llave CIIU, con la tabla oficial de la Secretaría Distrital de Hacienda. Los trámites de
estas pruebas son sintéticos; la tabla de tarifas es información pública y no contiene datos de terceros.
"""
import pytest

from idp_terceros import modulo1
from idp_terceros.modulo1 import consultar_ica_bogota, interpretar_ica_bogota


def _tabla():
    return modulo1._cargar_tarifas_ica_bogota()


def _tramite(ciudad="Bogotá, D.C.", ciiu="6411"):
    campos = {}
    if ciudad is not None:
        campos["ciudad"] = {"valor": ciudad}
    if ciiu is not None:
        campos["actividad_principal_codigo"] = {"valor": ciiu}
    return {"codigo": "TRM-000001", "flujo": modulo1.FLUJO_VINCULACION, "rut_resultado": {"campos": campos}}


# ---------------------------------------------------------------------
# La tabla
# ---------------------------------------------------------------------

def test_la_tabla_trae_las_actividades_y_los_anios_del_listado_oficial():
    t = _tabla()
    assert len(t["gravadas"]) == 486 and len(t["no_gravadas"]) == 65 and len(t["grupos"]) == 14
    assert t["fuente"]["anios_publicados"] == [2021, 2022, 2023, 2024]
    assert t["fuente"]["ultimo_anio_publicado"] == 2024
    assert "Acuerdo 65 de 2002" in " ".join(t["fuente"]["normas"])


def test_ninguna_actividad_es_a_la_vez_gravada_y_no_gravada():
    t = _tabla()
    assert not set(t["gravadas"]) & set(t["no_gravadas"])


def test_el_codigo_compuesto_del_listado_se_conserva():
    registro = _tabla()["gravadas"]["85232"]
    assert registro["compuesto_de"] == "85232/8551" and registro["agrupacion"] == "304"


# ---------------------------------------------------------------------
# Consulta por CIIU
# ---------------------------------------------------------------------

def test_actividad_gravada_con_codigo_unico_devuelve_su_tarifa():
    r = consultar_ica_bogota("6411")
    assert r["estado"] == "GRAVADA" and r["codigo_bogota"] == "6411"
    assert r["tarifa_por_mil"] == 14.0 and r["agrupacion"] == "401" and r["anio_tarifa"] == 2024


def test_la_llave_ignora_el_cero_a_la_izquierda():
    # El CIIU 0161 se llama "161" en el listado de Bogotá.
    assert consultar_ica_bogota("0161")["codigo_bogota"] == "161"
    assert consultar_ica_bogota("161")["tarifa_por_mil"] == consultar_ica_bogota("0161")["tarifa_por_mil"] == 9.66


def test_actividad_no_gravada():
    r = consultar_ica_bogota("0111")
    assert r["estado"] == "NO_GRAVADA" and r["tarifa_por_mil"] is None and r["codigo_bogota"] == "111"


def test_el_ciiu_que_bogota_desagrega_con_tarifas_distintas_es_ambiguo():
    r = consultar_ica_bogota("1020")
    assert r["estado"] == "AMBIGUA" and r["tarifa_por_mil"] is None and r["codigo_bogota"] is None
    assert {c["codigo_bogota"] for c in r["candidatos"]} == {"10201", "10202"}
    assert r["tarifas_posibles"] == [4.14, 11.04]
    assert any("no basta" in a for a in r["advertencias"])


def test_un_ciiu_muy_comun_como_el_4711_tambien_es_ambiguo():
    assert consultar_ica_bogota("4711")["estado"] == "AMBIGUA"


def test_un_ciiu_con_una_sola_variante_gravada_tambien_es_ambiguo():
    # 8621: el listado trae solo 86211; la otra variante puede ser una actividad no sujeta.
    r = consultar_ica_bogota("8621")
    assert r["estado"] == "AMBIGUA" and r["tarifa_por_mil"] is None
    assert [c["codigo_bogota"] for c in r["candidatos"]] == ["86211"]
    assert any("no sujeta" in a for a in r["advertencias"])


def test_si_los_codigos_desagregados_comparten_tarifa_se_resuelve_sin_elegir_codigo(monkeypatch):
    # El listado de hoy no trae este caso; se prueba la rama con una tabla sintética.
    sintetica = {
        "fuente": {"ultimo_anio_publicado": 2024, "anios_publicados": [2024]},
        "gravadas": {
            "99991": {"agrupacion": "301", "descripcion": "Actividad sintética A", "tarifas": {"2024": 4.14}},
            "99992": {"agrupacion": "301", "descripcion": "Actividad sintética B", "tarifas": {"2024": 4.14}},
        },
        "no_gravadas": {}, "grupos": {},
    }
    monkeypatch.setattr(modulo1, "_cargar_tarifas_ica_bogota", lambda: sintetica)
    r = consultar_ica_bogota("9999")
    assert r["estado"] == "GRAVADA" and r["codigo_bogota"] is None and r["tarifa_por_mil"] == 4.14
    assert len(r["candidatos"]) == 2


def test_un_codigo_exacto_con_hijos_avisa_de_la_desagregacion():
    r = consultar_ica_bogota("8559")
    assert r["estado"] == "GRAVADA" and r["codigo_bogota"] == "8559"
    assert any("desagregados" in a for a in r["advertencias"])


def test_codigo_inexistente_o_vacio():
    assert consultar_ica_bogota("9999")["estado"] == "NO_ENCONTRADA"
    for vacio in ("", None, "abc"):
        assert consultar_ica_bogota(vacio)["estado"] == "INVALIDO"


@pytest.mark.parametrize("anio,esperado", [(2021, 9.66), (2022, 9.98), (2023, 10.3), (2024, 10.62)])
def test_la_tarifa_cambia_por_anio_en_actividades_con_transicion(anio, esperado):
    # Telecomunicaciones alámbricas (6110): sube cada año entre 2021 y 2024.
    assert consultar_ica_bogota("6110", anio)["tarifa_por_mil"] == esperado


def test_la_ultima_columna_del_listado_rige_para_los_anios_siguientes():
    # El encabezado oficial dice "Año 2024 y siguientes": 2025, 2026... usan la tarifa de 2024 sin advertencia.
    assert _tabla()["fuente"]["ultimo_anio_rige_en_adelante"] is True
    for anio in (2025, 2026, 2030):
        r = consultar_ica_bogota("6110", anio)
        assert r["tarifa_por_mil"] == 10.62 and r["anio_tarifa"] == 2024
        assert r["tarifa_rige_en_adelante"] is True and "tarifa_de_otro_anio" not in r
        assert r["advertencias"] == []
    assert "tarifa_rige_en_adelante" not in consultar_ica_bogota("6110", 2024)


def test_si_el_listado_no_dice_y_siguientes_un_anio_sin_publicar_se_advierte(monkeypatch):
    tabla = dict(_tabla())
    tabla["fuente"] = dict(tabla["fuente"], ultimo_anio_rige_en_adelante=False)
    monkeypatch.setattr(modulo1, "_cargar_tarifas_ica_bogota", lambda: tabla)
    r = consultar_ica_bogota("6110", 2026)
    assert r["tarifa_por_mil"] == 10.62 and r["tarifa_de_otro_anio"] is True
    assert any("2026" in a for a in r["advertencias"]) and "tarifa_rige_en_adelante" not in r


def test_la_interpretacion_declara_su_escenario_y_que_esta_sujeta_a_cambios():
    r = interpretar_ica_bogota(_tramite("Bogotá, D.C.", "6411"))
    assert r["alcance"] == "Empresa ubicada en Bogotá"
    assert "2024 y siguientes" in r["aviso"] and "regulación tributaria" in r["aviso"]
    fuente = _tabla()["fuente"]
    assert "Empresa ubicada en Bogotá" in fuente["escenario"] and "regulación tributaria" in fuente["escenario"]
    assert fuente["pagina_oficial"].startswith("https://www.haciendabogota.gov.co/")


def test_una_tarifa_vacia_en_el_listado_toma_el_primer_anio_publicado():
    # El código 5330 no tiene tarifa de 2021 en el listado.
    r = consultar_ica_bogota("5330", 2021)
    assert r["anio_tarifa"] == 2022 and r["tarifa_por_mil"] == 10.14


# ---------------------------------------------------------------------
# Interpretación sobre el trámite
# ---------------------------------------------------------------------

def test_rut_de_bogota_con_actividad_resuelta_llena_los_campos_de_ica():
    r = interpretar_ica_bogota(_tramite("Bogotá, D.C.", "6411"))
    assert r["aplica"] is True and r["origen"] == "interpretado"
    assert r["campos_formulario"] == {"codigo_ica": "6411", "tarifa_ica_por_mil": 14.0, "ciudad_ica": "Bogotá D.C."}


@pytest.mark.parametrize("ciudad", ["BOGOTA D.C.", "Bogota", "bogotá, d.c.", "BOGOTÁ"])
def test_la_ciudad_de_bogota_se_reconoce_con_cualquier_escritura(ciudad):
    assert interpretar_ica_bogota(_tramite(ciudad, "6411"))["aplica"] is True


def test_rut_de_otra_ciudad_deja_el_ica_manual():
    r = interpretar_ica_bogota(_tramite("Medellín", "6411"))
    assert r["aplica"] is False and r["estado"] == "FUERA_DE_BOGOTA" and r["origen"] == "manual"
    assert r["ciudad_rut"] == "Medellín"


def test_sin_ciudad_o_sin_rut_no_se_interpreta():
    assert interpretar_ica_bogota(_tramite(ciudad=None))["estado"] == "SIN_CIUDAD"
    assert interpretar_ica_bogota({"codigo": "TRM-1"})["estado"] == "SIN_RUT"


def test_actividad_ambigua_se_deja_manual_con_sus_candidatos():
    r = interpretar_ica_bogota(_tramite("Bogotá, D.C.", "4711"))
    assert r["aplica"] is True and r["estado"] == "AMBIGUA" and r["origen"] == "manual"
    assert r["campos_formulario"] is None and len(r["candidatos"]) >= 2


def test_actividad_no_gravada_se_interpreta_sin_tarifa():
    r = interpretar_ica_bogota(_tramite("Bogotá, D.C.", "0111"))
    assert r["origen"] == "interpretado" and r["campos_formulario"]["tarifa_ica_por_mil"] is None


def test_el_anio_se_puede_fijar_al_interpretar():
    r = interpretar_ica_bogota(_tramite("Bogotá, D.C.", "6110"), anio=2022)
    assert r["campos_formulario"]["tarifa_ica_por_mil"] == 9.98


def test_el_payload_del_tercero_incluye_la_interpretacion_del_ica():
    tramite = _tramite("Bogotá, D.C.", "6411")
    tramite["rut_resultado"]["tipo_persona"] = "juridica"
    payload = modulo1.construir_payload_tercero(tramite)["erp"]
    assert payload["ica"]["origen"] == "interpretado" and payload["ica"]["campos_formulario"]["tarifa_ica_por_mil"] == 14.0
