# -*- coding: utf-8 -*-
"""Verificación externa del borrador 130, punto 3: la reproducción en otro sistema operativo.

Las huellas de referencia del kit se registraron en Windows. verdad_kit.json, registro_del_kit.json y las 180 salidas de la versión 1
se escriben con el fin de línea del sistema, y las salidas y los ejemplos de docs/ejemplos llevan la ruta del archivo de parámetros
con el separador del sistema («config\\parametros.yaml»). En Linux esos bytes cambian sin que cambie el contenido, y
reproducir_todo.py terminaba con código 1. Ahora compara también una huella normalizada y separa una diferencia de formato de un
cambio de contenido. La guía pide Tesseract con el idioma español: la certificación bancaria lee con OCR el membrete cuando no
encuentra el banco en el texto.
"""
import importlib.util
import io
import json
import os
import subprocess

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WINDOWS = b'{\r\n "parametros": {\r\n  "archivo": "config\\\\parametros.yaml"\r\n }\r\n}'
LINUX = b'{\n "parametros": {\n  "archivo": "config/parametros.yaml"\n }\n}'


def _rt():
    spec = importlib.util.spec_from_file_location("rt_formato", os.path.join(RAIZ, "scripts", "evaluacion", "reproducir_todo.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_normalizar_quita_el_fin_de_linea_y_el_separador_de_una_ruta():
    rt = _rt()
    assert rt.normalizar(WINDOWS) == rt.normalizar(LINUX) == LINUX


def test_normalizar_no_esconde_un_cambio_de_contenido():
    rt = _rt()
    assert rt.normalizar(b'"archivo": "config\\\\otro.yaml"') != rt.normalizar(b'"archivo": "config/parametros.yaml"')
    # una barra invertida que no separa una ruta con nombre de archivo se conserva
    assert rt.normalizar(b'"texto": "linea\\\\n"') == b'"texto": "linea\\\\n"'


def test_la_huella_normalizada_de_carpeta_iguala_los_dos_sistemas(tmp_path):
    rt = _rt()
    win, lin = tmp_path / "win", tmp_path / "lin"
    for carpeta, contenido in ((win, WINDOWS), (lin, LINUX)):
        carpeta.mkdir()
        (carpeta / "MED-001_RUT.json").write_bytes(contenido)
    assert rt.huella_de_carpeta(str(win), "MED-*.json") != rt.huella_de_carpeta(str(lin), "MED-*.json")
    assert rt.huella_de_carpeta(str(win), "MED-*.json", normalizada=True) == \
        rt.huella_de_carpeta(str(lin), "MED-*.json", normalizada=True)
    assert rt.huella_de_archivo(str(win / "MED-001_RUT.json"), normalizada=True) == \
        rt.huella_de_archivo(str(lin / "MED-001_RUT.json"), normalizada=True)


def test_se_reproduce_si_las_diferencias_son_solo_de_formato():
    rt = _rt()
    r = {"kit": {"verdad_kit.json": False, "pdfs_por_doc_id": True},
         "kit_formato": {"verdad_kit.json": True, "pdfs_por_doc_id": False},
         "distintos": [], "distintos_formato": ["docs/ejemplos/ejemplo_rut.json"]}
    assert rt.se_reproduce(r)
    assert not rt.se_reproduce(dict(r, kit_formato={"verdad_kit.json": False, "pdfs_por_doc_id": False}))
    assert not rt.se_reproduce(dict(r, distintos=["resultados/a.md"]))
    # un registro anterior, sin las claves nuevas, se lee como antes
    assert rt.se_reproduce({"kit": {"a": True}, "distintos": []})
    assert not rt.se_reproduce({"kit": {"a": False}, "distintos": []})


def test_el_informe_separa_las_diferencias_de_formato():
    rt = _rt()
    r = {"commit": "0123456789abcdef", "etiqueta": "evaluacion-congelada", "commit_del_generador": "d1ba2e0", "pasos": [],
         "kit": {"verdad_kit.json": False, "pdfs_por_doc_id": True},
         "kit_formato": {"verdad_kit.json": True, "pdfs_por_doc_id": False},
         "distintos": [], "distintos_formato": ["docs/ejemplos/ejemplo_rut.json"], "nuevos": [], "externos": []}
    md = rt.informe_md(r)
    assert "verdad_kit.json: igual salvo el formato del sistema" in md and "pdfs_por_doc_id: igual" in md
    assert "docs/ejemplos/ejemplo_rut.json" in md and "(todos los resultados se reproducen igual)" in md


def _git(carpeta, *args):
    subprocess.run(["git", "-C", str(carpeta)] + list(args), check=True, capture_output=True)


def test_un_archivo_versionado_que_solo_cambia_de_formato_se_reconoce(tmp_path):
    rt = _rt()
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "core.autocrlf", "false")
    (tmp_path / "a.json").write_bytes(WINDOWS)
    _git(tmp_path, "add", "a.json")
    _git(tmp_path, "-c", "user.name=prueba", "-c", "user.email=prueba@example.invalid", "commit", "-q", "-m", "a")
    (tmp_path / "a.json").write_bytes(LINUX)
    assert rt.difiere_solo_en_formato(str(tmp_path), "a.json")
    (tmp_path / "a.json").write_bytes(LINUX.replace(b"parametros.yaml", b"otro.yaml"))
    assert not rt.difiere_solo_en_formato(str(tmp_path), "a.json")


def test_las_huellas_normalizadas_solo_se_agregan_si_el_kit_es_el_de_la_referencia(tmp_path, monkeypatch):
    rt = _rt()
    ref = {"kit": {"huellas": {"verdad_kit.json": "x"}}, "externos": {"hoja_de_apuntes": {"huella": "h"}}}
    monkeypatch.setattr(rt, "_huellas_del_kit", lambda kit: {"verdad_kit.json": "y"})
    with pytest.raises(RuntimeError, match="verdad_kit.json"):
        rt.con_huellas_normalizadas(ref, str(tmp_path))
    monkeypatch.setattr(rt, "_huellas_del_kit", lambda kit: {"verdad_kit.json": "x"})
    monkeypatch.setattr(rt, "huellas_normalizadas_del_kit", lambda kit: {"verdad_kit.json": "n"})
    nueva = rt.con_huellas_normalizadas(ref, str(tmp_path))
    assert nueva["kit"]["huellas_normalizadas"] == {"verdad_kit.json": "n"}
    assert nueva["externos"] == ref["externos"] and nueva["kit"]["huellas"] == ref["kit"]["huellas"]


def test_la_referencia_registrada_trae_las_huellas_normalizadas_del_kit():
    rt = _rt()
    ref = json.load(io.open(rt.REFERENCIA, encoding="utf-8"))
    assert set(ref["kit"]["huellas_normalizadas"]) == set(rt.NORMALIZABLES)
    kit = os.path.join(RAIZ, rt.KIT["carpeta"])
    if os.path.isdir(kit):
        assert rt.huellas_normalizadas_del_kit(kit) == ref["kit"]["huellas_normalizadas"]


def test_la_guia_pide_tesseract_con_el_idioma_espanol():
    guia = io.open(os.path.join(RAIZ, "docs", "reproducir-la-evaluacion.md"), encoding="utf-8").read()
    assert "tesseract-ocr-spa" in guia and "poppler-utils" in guia
    assert "solo hacen falta para documentos escaneados" not in guia
