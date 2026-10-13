# -*- coding: utf-8 -*-
"""T8 del plan de cierre de brechas: el entorno de cada evaluación queda registrado."""
import importlib.util
import json
import os
import subprocess

import pytest

from idp_terceros import entorno

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_registrar_entorno_guarda_python_paquetes_tesseract_y_poppler(tmp_path):
    ruta = tmp_path / "salida" / "entorno.json"
    datos = entorno.registrar_entorno(str(ruta))
    guardado = json.loads(ruta.read_text(encoding="utf-8"))
    assert guardado == datos
    assert guardado["python"].count(".") == 2
    assert set(guardado["paquetes"]) == set(entorno.PAQUETES_DEL_PROYECTO)
    assert guardado["paquetes"]["pytest"] is not None          # lo estamos usando
    assert {"version", "idiomas"} <= set(guardado["tesseract"]) and "poppler" in guardado
    assert guardado["fecha_registro"]


def test_si_tesseract_o_poppler_no_estan_instalados_se_registra_none_en_vez_de_fallar(tmp_path, monkeypatch):
    def no_hay(*a, **k):
        raise FileNotFoundError("no está instalado")

    monkeypatch.setattr(entorno.subprocess, "run", no_hay)
    datos = entorno.registrar_entorno(str(tmp_path / "e.json"))
    assert datos["tesseract"] == {"version": None, "idiomas": None} and datos["poppler"] is None


def test_un_paquete_ausente_se_registra_como_none(monkeypatch, tmp_path):
    monkeypatch.setattr(entorno, "PAQUETES_DEL_PROYECTO", ["pytest", "paquete-que-no-existe-xyz"])
    datos = entorno.registrar_entorno(str(tmp_path / "e.json"))
    assert datos["paquetes"]["paquete-que-no-existe-xyz"] is None and datos["paquetes"]["pytest"]


def test_importar_el_modulo_no_escribe_nada(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    spec = importlib.util.spec_from_file_location("entorno_copia", entorno.__file__)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    assert not (tmp_path / "resultados").exists()


def test_el_script_de_linea_de_comandos_escribe_el_archivo(tmp_path):
    destino = tmp_path / "e.json"
    r = subprocess.run(["python", os.path.join(RAIZ, "scripts", "registrar_entorno.py"), str(destino)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and destino.exists()


def test_la_primera_celda_de_codigo_despues_de_la_instalacion_registra_el_entorno():
    with open(os.path.join(RAIZ, "Modulo2_Extraccion_RUT.ipynb"), encoding="utf-8") as f:
        celdas = json.load(f)["cells"]
    codigo = [c for c in celdas if c["cell_type"] == "code"]
    assert "!pip install" in "".join(codigo[0]["source"])
    segunda = "".join(codigo[1]["source"])
    assert "def registrar_entorno" in segunda and 'if __name__ == "__main__":\n    registrar_entorno()' in segunda


def test_cada_corrida_de_extraccion_deja_el_entorno_junto_a_los_resultados(tmp_path):
    from openpyxl import load_workbook
    spec = importlib.util.spec_from_file_location("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
    oe4 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(oe4)
    libro = str(tmp_path / "verificacion.xlsx")
    oe4.crear_plantilla(libro)
    wb = load_workbook(libro)
    for fila in wb["Parametros"].iter_rows(min_row=2):
        if fila[0].value == "fecha_referencia":
            fila[1].value = "2026-10-01"
    wb.save(libro)
    salida = tmp_path / "json"
    assert oe4.main(["evaluar_oe4.py", "extraer", libro, str(tmp_path), str(salida)]) == 0
    assert json.loads((salida / "entorno.json").read_text(encoding="utf-8"))["python"]
