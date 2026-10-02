# -*- coding: utf-8 -*-
"""
Pruebas del Módulo 6 (repositorio documental). Usa un directorio temporal de
pytest (`tmp_path`) como raíz del repositorio en cada test — nunca la carpeta
real del proyecto -- y archivos PDF sintéticos (contenido arbitrario, solo
importa la extensión para estas funciones).
"""
import os

from idp_terceros import modulo6


def _crear_pdf_sintetico(tmp_path, nombre="original.pdf"):
    ruta = tmp_path / nombre
    ruta.write_bytes(b"%PDF-1.4 contenido de prueba")
    return str(ruta)


# ---------------------------------------------------------------------
# validar_formato_documento
# ---------------------------------------------------------------------

def test_formato_pdf_valido():
    resultado = modulo6.validar_formato_documento("archivo.pdf")
    assert resultado["valido"] is True


def test_formato_no_pdf_rechazado():
    resultado = modulo6.validar_formato_documento("foto.jpg")
    assert resultado["valido"] is False
    assert "PDF" in resultado["mensaje_usuario"]


def test_formato_mayusculas_tambien_valido():
    assert modulo6.validar_formato_documento("archivo.PDF")["valido"] is True


# ---------------------------------------------------------------------
# guardar_documento / siguiente_version_documento
# ---------------------------------------------------------------------

def test_guardar_primer_documento_es_version_1(tmp_path):
    origen = _crear_pdf_sintetico(tmp_path)
    resultado = modulo6.guardar_documento(str(tmp_path / "repo"), "000000000", "TRM-001", "rut", origen)
    assert resultado["valido"] is True
    assert resultado["version"] == 1
    assert os.path.basename(resultado["ruta"]) == "000000000_rut_v1.pdf"
    assert os.path.exists(resultado["ruta"])


def test_guardar_segunda_version_no_sobrescribe_la_primera(tmp_path):
    origen = _crear_pdf_sintetico(tmp_path)
    repo = str(tmp_path / "repo")
    r1 = modulo6.guardar_documento(repo, "000000000", "TRM-001", "rut", origen)
    r2 = modulo6.guardar_documento(repo, "000000000", "TRM-001", "rut", origen)
    assert r2["version"] == 2
    assert os.path.exists(r1["ruta"])
    assert os.path.exists(r2["ruta"])
    assert r1["ruta"] != r2["ruta"]


def test_guardar_formato_invalido_no_toca_el_sistema_de_archivos(tmp_path):
    repo = str(tmp_path / "repo")
    resultado = modulo6.guardar_documento(repo, "000000000", "TRM-001", "rut", "foto.jpg")
    assert resultado["valido"] is False
    assert not os.path.isdir(repo)


def test_guardar_tipo_documento_desconocido_lanza_error(tmp_path):
    origen = _crear_pdf_sintetico(tmp_path)
    try:
        modulo6.guardar_documento(str(tmp_path / "repo"), "000000000", "TRM-001", "otro", origen)
        assert False, "debía lanzar ValueError"
    except ValueError:
        pass


def test_tipos_de_documento_independientes_versionan_por_separado(tmp_path):
    origen = _crear_pdf_sintetico(tmp_path)
    repo = str(tmp_path / "repo")
    r_rut = modulo6.guardar_documento(repo, "000000000", "TRM-001", "rut", origen)
    r_cc = modulo6.guardar_documento(repo, "000000000", "TRM-001", "camara_comercio", origen)
    assert r_rut["version"] == 1
    assert r_cc["version"] == 1
    assert os.path.basename(r_cc["ruta"]) == "000000000_cc_v1.pdf"


# ---------------------------------------------------------------------
# listar_documentos_tramite
# ---------------------------------------------------------------------

def test_listar_documentos_vacio_si_no_existe_la_carpeta(tmp_path):
    assert modulo6.listar_documentos_tramite(str(tmp_path / "repo"), "000000000", "TRM-001") == {}


def test_listar_documentos_ordena_mas_reciente_primero(tmp_path):
    origen = _crear_pdf_sintetico(tmp_path)
    repo = str(tmp_path / "repo")
    modulo6.guardar_documento(repo, "000000000", "TRM-001", "rut", origen)
    modulo6.guardar_documento(repo, "000000000", "TRM-001", "rut", origen)
    documentos = modulo6.listar_documentos_tramite(repo, "000000000", "TRM-001")
    assert [d["version"] for d in documentos["RUT"]] == [2, 1]


def test_listar_documentos_separa_tramites_distintos(tmp_path):
    origen = _crear_pdf_sintetico(tmp_path)
    repo = str(tmp_path / "repo")
    modulo6.guardar_documento(repo, "000000000", "TRM-001", "rut", origen)
    modulo6.guardar_documento(repo, "000000000", "TRM-002", "rut", origen)
    doc_tramite_1 = modulo6.listar_documentos_tramite(repo, "000000000", "TRM-001")
    assert doc_tramite_1["RUT"][0]["version"] == 1
