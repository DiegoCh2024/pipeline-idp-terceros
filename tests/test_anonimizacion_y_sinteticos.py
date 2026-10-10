# -*- coding: utf-8 -*-
"""
Generador de documentos sintéticos y verificador de anonimización. Todo es sintético.

- El generador debe producir PDF que los extractores del proyecto lean sin errores (ida y vuelta con la verdad conocida).
- El verificador debe encontrar los identificadores «originales» en un documento que los conserva, en cualquier forma
  de escritura, y no debe imprimirlos nunca.
"""
import os
import random
import sys
import tempfile
from datetime import datetime

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "scripts"))
import generar_documentos_sinteticos as gen  # noqa: E402
import verificar_anonimizacion as ver  # noqa: E402

HOY = datetime(2026, 10, 9)


# ---------------------------------------------------------------------
# Generador
# ---------------------------------------------------------------------
def test_la_ida_y_vuelta_con_los_extractores_no_falla(tmp_path):
    gen.generar(semilla=3, cantidad=12, carpeta=str(tmp_path))
    r = gen.verificar(str(tmp_path))
    assert r["terceros"] == 12 and r["fallos"] == [], r["fallos"][:3]


def test_las_personas_naturales_tambien_se_leen(tmp_path):
    gen.generar(semilla=4, cantidad=6, carpeta=str(tmp_path), tipo="natural")
    assert gen.verificar(str(tmp_path))["fallos"] == []
    assert not [n for n in os.listdir(tmp_path) if "CAMARA" in n]  # una persona natural no trae cámara de comercio


def test_la_misma_semilla_da_los_mismos_documentos(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    va = gen.generar(9, 3, str(a), hoy=HOY)
    vb = gen.generar(9, 3, str(b), hoy=HOY)
    assert va == vb
    assert (a / "SYN-0001_RUT.pdf").read_bytes() == (b / "SYN-0001_RUT.pdf").read_bytes()


def test_los_documentos_traen_la_leyenda_de_sinteticos(tmp_path):
    import pdfplumber
    gen.generar(5, 1, str(tmp_path))
    for nombre in os.listdir(tmp_path):
        if nombre.endswith(".pdf"):
            with pdfplumber.open(tmp_path / nombre) as pdf:
                assert all("sintético de prueba" in (p.extract_text() or "") for p in pdf.pages), nombre


def test_el_nit_generado_tiene_digito_de_verificacion_valido(tmp_path):
    from idp_terceros.rut import calcular_dv_nit
    for v in gen.generar(6, 20, str(tmp_path)):
        assert str(calcular_dv_nit(v["nit"])) == v["dv"]


def test_las_versiones_degradadas_no_tienen_capa_de_texto(tmp_path):
    import pdfplumber
    gen.generar(8, 1, str(tmp_path), degradar="escaneo")
    nombres = [n for n in os.listdir(tmp_path) if n.endswith("_escaneo.pdf")]
    assert nombres
    for n in nombres:
        with pdfplumber.open(tmp_path / n) as pdf:
            assert not any((p.extract_text() or "").strip() for p in pdf.pages)


# ---------------------------------------------------------------------
# Verificador
# ---------------------------------------------------------------------
def _escribir_lista(ruta, lineas):
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    return str(ruta)


def _con_puntos(n):
    return gen._numero_con_puntos(n, True)


@pytest.fixture()
def terceros(tmp_path):
    original, otro = tmp_path / "original", tmp_path / "otro_anonimizado"
    v_orig = gen.generar(11, 3, str(original), hoy=HOY)
    v_otro = gen.generar(99, 3, str(otro), hoy=HOY)
    return original, otro, v_orig, v_otro


def _juridica(v_orig):
    return next(x for x in v_orig if x["tipo_persona"] == "juridica")


def _identificadores_de(v):
    r = v["representantes"][0]
    return [f"nit: {_con_puntos(v['nit'])}-{v['dv']}", v["nombre"], v["correo"], v["telefono"], v["numero_cuenta"],
            _con_puntos(r["numero"]), r["nombre_rut"]]


def test_un_documento_con_los_datos_originales_se_marca_en_todos_los_tipos(tmp_path, terceros):
    original, _, v_orig, _ = terceros
    v = _juridica(v_orig)
    ids = ver.cargar_identificadores(_escribir_lista(tmp_path / "ids.txt", _identificadores_de(v)))
    r = ver.revisar_archivo(str(original / v["archivos"]["rut"]), ids)
    assert {"numero", "correo", "texto"} <= {h["tipo"] for h in r["hallazgos"]}
    # NIT, razón social, correo, teléfono, cédula y nombre del representante figuran en el RUT
    assert len({h["indice"] for h in r["hallazgos"]}) >= 6


def test_un_documento_con_otros_datos_sale_limpio(tmp_path, terceros):
    _, otro, v_orig, _ = terceros
    v = _juridica(v_orig)
    ids = ver.cargar_identificadores(_escribir_lista(tmp_path / "ids.txt", _identificadores_de(v)))
    codigo, _ = ver.revisar([str(otro)], ids, imprimir=lambda *_: None)
    assert codigo == 0


def test_el_numero_se_encuentra_con_cualquier_separador_y_el_nit_sin_digito(tmp_path, terceros):
    original, _, v_orig, _ = terceros
    v = _juridica(v_orig)
    for escritura in (v["nit"], _con_puntos(v["nit"]), f"{_con_puntos(v['nit'])}-{v['dv']}", v["nit"] + v["dv"]):
        ids = ver.cargar_identificadores(_escribir_lista(tmp_path / "i.txt", [escritura]))
        r = ver.revisar_archivo(str(original / v["archivos"]["camara"]), ids)
        assert r["hallazgos"], escritura


def test_el_nombre_en_otro_orden_se_encuentra(tmp_path, terceros):
    original, _, v_orig, _ = terceros
    v = _juridica(v_orig)
    rep = v["representantes"][0]
    # el RUT lo escribe «apellidos nombres» y aquí se busca «nombres apellidos»
    ids = ver.cargar_identificadores(_escribir_lista(tmp_path / "i.txt", [rep["nombre_camara"]]))
    r = ver.revisar_archivo(str(original / v["archivos"]["rut"]), ids)
    assert any(h["detalle"] == "palabras del nombre en otro orden" for h in r["hallazgos"])


def test_nunca_imprime_los_identificadores(tmp_path, terceros, capsys):
    original, _, v_orig, _ = terceros
    v = _juridica(v_orig)
    ids = ver.cargar_identificadores(_escribir_lista(tmp_path / "ids.txt", _identificadores_de(v)))
    ver.revisar([str(original)], ids)
    salida = capsys.readouterr().out
    assert "RESULTADO" in salida and "HALLAZGOS" in salida
    for valor in (v["nit"], _con_puntos(v["nit"]), v["nombre"], v["correo"], v["numero_cuenta"], v["telefono"],
                  v["representantes"][0]["nombre_rut"], v["representantes"][0]["numero"]):
        assert valor not in salida


def test_el_nombre_del_archivo_con_un_dato_real_se_marca_y_no_se_imprime(tmp_path, capsys):
    carpeta = tmp_path / "docs"
    carpeta.mkdir()
    gen.escribir_pdf([["Documento limpio sin datos"]], str(carpeta / "RUT_000000000.pdf"))
    ids = ver.cargar_identificadores(_escribir_lista(tmp_path / "i.txt", ["000.000.000-8"]))
    codigo, _ = ver.revisar([str(carpeta)], ids)
    salida = capsys.readouterr().out
    assert codigo == 1 and "nombre del archivo" in salida
    assert "000000000" not in salida and "RUT_000000000" not in salida


def test_los_metadatos_con_un_dato_real_se_marcan(tmp_path):
    ruta = tmp_path / "doc.pdf"
    gen.escribir_pdf([["Documento limpio"]], str(ruta), titulo="RUT de EMPRESA REAL DE PRUEBA SAS")
    ids = ver.cargar_identificadores(_escribir_lista(tmp_path / "i.txt", ["EMPRESA REAL DE PRUEBA SAS"]))
    r = ver.revisar_archivo(str(ruta), ids)
    assert any("metadato" in h["donde"] for h in r["hallazgos"])


def test_un_pdf_de_imagen_no_se_da_por_limpio_sin_ocr(tmp_path, terceros):
    original, _, v_orig, _ = terceros
    v = v_orig[0]
    escaneo = str(tmp_path / "escaneo.pdf")
    gen.degradar_pdf(str(original / v["archivos"]["rut"]), escaneo, "escaneo", random.Random(1))
    ids = ver.cargar_identificadores(_escribir_lista(tmp_path / "i.txt", [v["nit"]]))
    codigo, _ = ver.revisar([escaneo], ids, imprimir=lambda *_: None)
    assert codigo == 2  # sin hallazgos porque no hay texto, pero NO verificable


def test_los_numeros_cortos_se_ignoran(tmp_path):
    ids = ver.cargar_identificadores(_escribir_lista(tmp_path / "i.txt", ["1234", "contacto@empresa.test"]))
    assert [e["tipo"] for e in ids] == ["numero_corto", "correo"]
    assert ver.buscar_en_texto("el numero 1234 aparece", ids) == []


def test_una_sola_palabra_del_nombre_no_basta():
    with tempfile.TemporaryDirectory() as d:
        ruta = os.path.join(d, "i.txt")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("ALBERTO CARLOS ACOSTA BERMUDEZ")
        ids = ver.cargar_identificadores(ruta)
    assert ver.buscar_en_texto("Señor ACOSTA firma", ids) == []
    assert ver.buscar_en_texto("BERMUDEZ ACOSTA CARLOS ALBERTO", ids)


def test_la_lista_dentro_del_repositorio_sin_ignorar_se_rechaza():
    ruta = os.path.join(os.path.dirname(AQUI), "lista_temporal_de_prueba.txt")
    try:
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("000000000")
        assert ver._dentro_del_repositorio_sin_ignorar(ruta) is True
        assert ver.main(["--identificadores", ruta, ruta]) == 3
    finally:
        os.remove(ruta)


def test_la_lista_fuera_del_repositorio_se_acepta(tmp_path):
    ruta = tmp_path / "ids.txt"
    ruta.write_text("000000000", encoding="utf-8")
    assert ver._dentro_del_repositorio_sin_ignorar(str(ruta)) is False


def test_el_prototipo_envia_los_documentos_degradados_a_la_ruta_de_ocr(tmp_path):
    from unittest import mock
    from idp_terceros import rut
    gen.generar(8, 1, str(tmp_path), degradar="foto")
    with mock.patch.object(rut, "extraer_rut_ocr", return_value={"estado": "OCR_SIMULADO"}) as ocr:
        r = rut.extraer_rut(str(tmp_path / "SYN-0001_RUT_foto.pdf"))
    assert ocr.called and r["estado"] == "OCR_SIMULADO"
