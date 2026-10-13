# -*- coding: utf-8 -*-
"""T9 del plan de cierre de brechas: umbrales, pesos y vigencias viven en config/parametros.yaml, con valores por defecto
dentro del cuaderno. Esta tarea NO cambia ningún valor: una de las pruebas lo fija."""
import copy
import json
import os

import pytest
import yaml

from idp_terceros import camara_comercio, certificacion_bancaria, modulo1, modulo3, modulo4, paquetes, parametros, rut

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_YAML = os.path.join(RAIZ, "config", "parametros.yaml")


def _escribir(tmp_path, contenido, nombre="p.yaml"):
    ruta = tmp_path / nombre
    ruta.write_text(contenido if isinstance(contenido, str) else yaml.safe_dump(contenido), encoding="utf-8")
    return str(ruta)


# ---------------------------------------------------------------------------------------------
# Ningún valor cambió
# ---------------------------------------------------------------------------------------------

def test_los_valores_que_usa_el_codigo_son_los_de_antes_de_mover_los_parametros():
    assert rut.VIGENCIA_MAXIMA_DIAS == {"RUT": 90}
    assert camara_comercio.VIGENCIA_MAXIMA_DIAS_CC == 30
    assert certificacion_bancaria.VIGENCIA_MAXIMA_DIAS_CB == 30
    assert modulo1.VIGENCIA_ENLACE_DIAS == 15
    assert rut.OCR_CONFIANZA_MINIMA_DOCUMENTO == 60
    assert certificacion_bancaria.OCR_CONFIANZA_MINIMA_DOCUMENTO_CB == 60
    assert modulo3.UMBRAL_COINCIDENCIA_ALTA == 90 and modulo3.UMBRAL_COINCIDENCIA_MEDIA == 70
    assert modulo4.PESO_CATEGORIA == {"A": 2, "B": 1}
    assert (modulo4.PESO_CONFIANZA_OCR, modulo4.PESO_COMPLETITUD, modulo4.PESO_CRUCE_MODULO_3) == (0.5, 0.3, 0.2)
    assert modulo4.PENALIZACION_POR_CAMPO_AJUSTADO == 5
    assert modulo4.UMBRAL_APROBACION_AUTOMATICA == 92
    assert modulo4.ESTADOS_PAQUETE_QUE_PERMITEN_APROBACION_AUTOMATICA == ("LISTO",)
    assert paquetes.UMBRAL_CONFIANZA_PERSONA == 0.8


def test_el_yaml_del_repositorio_coincide_con_los_valores_por_defecto_del_cuaderno():
    with open(RUTA_YAML, encoding="utf-8") as f:
        assert yaml.safe_load(f) == parametros.PARAMETROS_POR_DEFECTO


def test_el_yaml_del_repositorio_se_carga_sin_cambiar_nada():
    efectivos, origen = parametros.cargar_parametros(RUTA_YAML)
    assert efectivos == parametros.PARAMETROS_POR_DEFECTO
    assert origen["archivo"] == RUTA_YAML
    assert origen["hash"] == parametros._hash_de(parametros.PARAMETROS_POR_DEFECTO)


# ---------------------------------------------------------------------------------------------
# Carga
# ---------------------------------------------------------------------------------------------

def test_sin_archivo_se_usan_los_valores_por_defecto(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("IDP_PARAMETROS", raising=False)
    monkeypatch.setattr(parametros, "_ruta_de_parametros", lambda ruta=None: None)
    efectivos, origen = parametros.cargar_parametros()
    assert efectivos == parametros.PARAMETROS_POR_DEFECTO and origen["archivo"] is None


def test_un_archivo_parcial_reemplaza_solo_lo_que_trae(tmp_path):
    ruta = _escribir(tmp_path, {"aprobacion_automatica": {"umbral": 95}})
    efectivos, origen = parametros.cargar_parametros(ruta)
    assert efectivos["aprobacion_automatica"]["umbral"] == 95
    assert efectivos["aprobacion_automatica"]["estados_paquete_permitidos"] == ["LISTO"]
    assert efectivos["vigencias_dias"] == parametros.PARAMETROS_POR_DEFECTO["vigencias_dias"]


def test_el_hash_cambia_con_los_valores_y_no_con_el_formato_del_archivo(tmp_path):
    base = copy.deepcopy(parametros.PARAMETROS_POR_DEFECTO)
    h_defecto = parametros.cargar_parametros(_escribir(tmp_path, base, "a.yaml"))[1]["hash"]
    # mismo contenido escrito de otra manera
    h_mismo = parametros.cargar_parametros(_escribir(tmp_path, "aprobacion_automatica:\n    umbral:   92\n", "b.yaml"))[1]["hash"]
    h_otro = parametros.cargar_parametros(_escribir(tmp_path, {"aprobacion_automatica": {"umbral": 93}}, "c.yaml"))[1]["hash"]
    assert h_defecto == h_mismo and h_otro != h_defecto


def test_la_variable_de_entorno_indica_el_archivo(tmp_path, monkeypatch):
    ruta = _escribir(tmp_path, {"paquetes": {"umbral_confianza_persona": 0.9}})
    monkeypatch.setenv("IDP_PARAMETROS", ruta)
    efectivos, origen = parametros.cargar_parametros()
    assert efectivos["paquetes"]["umbral_confianza_persona"] == 0.9 and origen["archivo"] == ruta


# ---------------------------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cambios,fragmento", [
    ({"aprobacion_automatica": {"umbrall": 90}}, "desconocido"),
    ({"umbral_inventado": 1}, "desconocido"),
    ({"aprobacion_automatica": {"umbral": "alto"}}, "debe ser un número"),
    ({"aprobacion_automatica": {"umbral": True}}, "debe ser un número"),
    ({"aprobacion_automatica": 90}, "grupo de valores"),
    ({"aprobacion_automatica": {"estados_paquete_permitidos": "LISTO"}}, "lista"),
    ({"aprobacion_automatica": {"umbral": 120}}, "entre 0 y 100"),
    ({"aprobacion_automatica": {"estados_paquete_permitidos": ["NO_LISTO"]}}, "NO_LISTO"),
    ({"aprobacion_automatica": {"estados_paquete_permitidos": ["LISTO", "QUIZAS"]}}, "desconocidos"),
    ({"score_modulo4": {"peso_completitud": 0.4}}, "sumar 1"),
    ({"cruce_modulo3": {"umbral_coincidencia_media": 95}}, "menor que"),
    ({"paquetes": {"umbral_confianza_persona": 80}}, "entre 0 y 1"),
])
def test_rechaza_nombres_tipos_y_combinaciones_incoherentes(tmp_path, cambios, fragmento):
    with pytest.raises(ValueError) as e:
        parametros.cargar_parametros(_escribir(tmp_path, cambios))
    assert fragmento in str(e.value)


def test_los_pesos_se_pueden_redistribuir_si_siguen_sumando_uno(tmp_path):
    ruta = _escribir(tmp_path, {"score_modulo4": {"peso_confianza_ocr": 0.6, "peso_completitud": 0.2, "peso_cruce_modulo3": 0.2}})
    assert parametros.cargar_parametros(ruta)[0]["score_modulo4"]["peso_confianza_ocr"] == 0.6


# ---------------------------------------------------------------------------------------------
# Trazabilidad y cuaderno autónomo
# ---------------------------------------------------------------------------------------------

def test_cada_resultado_del_modulo_4_registra_con_que_parametros_se_obtuvo():
    r = modulo4.evaluar_modulo4({"campos": {}}, None, None, None)
    assert r["parametros"] == parametros.PARAMETROS_ORIGEN
    assert len(r["parametros"]["hash"]) == 16


def test_la_celda_de_parametros_corre_sola_en_un_cuaderno_sin_repositorio(tmp_path, monkeypatch):
    with open(os.path.join(RAIZ, "Modulo2_Extraccion_RUT.ipynb"), encoding="utf-8") as f:
        celda = next("".join(c["source"]) for c in json.load(f)["cells"]
                     if c["cell_type"] == "code" and "# PARÁMETROS DEL PROYECTO" in "".join(c["source"]))
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("IDP_PARAMETROS", raising=False)
    espacio = {}
    exec(celda, espacio)  # sin __file__, sin config/ en el directorio: debe caer a los valores por defecto
    assert espacio["PARAMETROS"] == espacio["PARAMETROS_POR_DEFECTO"] or espacio["PARAMETROS_ORIGEN"]["archivo"]
    assert espacio["PARAMETROS"]["aprobacion_automatica"]["umbral"] == 92
