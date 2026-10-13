# -*- coding: utf-8 -*-
"""Pruebas de scripts/muestreo_formato.py con PDF e imágenes sintéticos creados en memoria."""
import csv
import importlib.util
import os

import pytest
from PIL import Image

RUTA = os.path.join(os.path.dirname(__file__), "..", "scripts", "muestreo_formato.py")
spec = importlib.util.spec_from_file_location("muestreo_formato", RUTA)
mf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mf)


def _pdf_con_texto(ruta, texto="EMPRESA SINTETICA ALFA S.A.S. NIT 900150015-8 documento de prueba"):
    """PDF mínimo válido con una capa de texto (Helvetica)."""
    contenido = f"BT /F1 12 Tf 50 700 Td ({texto}) Tj ET".encode("latin-1")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(contenido)).encode() + b" >>\nstream\n" + contenido + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    salida, posiciones = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objetos, 1):
        posiciones.append(len(salida))
        salida += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    inicio = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for p in posiciones:
        salida += f"{p:010d} 00000 n \n".encode()
    salida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio}\n%%EOF\n".encode()
    with open(ruta, "wb") as f:
        f.write(salida)


def _pdf_escaneado(ruta):
    Image.new("RGB", (200, 200), "white").save(ruta, "PDF")


def test_clasifica_pdf_con_texto(tmp_path):
    ruta = tmp_path / "a.pdf"
    _pdf_con_texto(str(ruta))
    assert mf.clasificar(str(ruta)) == "pdf_texto"


def test_clasifica_pdf_escaneado(tmp_path):
    ruta = tmp_path / "b.pdf"
    _pdf_escaneado(str(ruta))
    assert mf.clasificar(str(ruta)) == "pdf_escaneado"


def test_clasifica_imagen_y_otro_y_pdf_ilegible(tmp_path):
    img = tmp_path / "c.jpg"
    Image.new("RGB", (10, 10)).save(img)
    otro = tmp_path / "d.docx"
    otro.write_bytes(b"x")
    roto = tmp_path / "e.pdf"
    roto.write_bytes(b"esto no es un pdf")
    assert mf.clasificar(str(img)) == "imagen"
    assert mf.clasificar(str(otro)) == "otro"
    assert mf.clasificar(str(roto)) == "ilegible"


def test_intervalo_wilson_es_coherente():
    bajo, alto = mf.intervalo_wilson(45, 50)
    assert 0.0 <= bajo < 0.9 < alto <= 1.0
    assert mf.intervalo_wilson(0, 0) == (0.0, 0.0)
    bajo_todo, alto_todo = mf.intervalo_wilson(50, 50)
    assert alto_todo == pytest.approx(1.0) and bajo_todo > 0.9


def test_resumen_y_salida_no_imprime_nombres(tmp_path, capsys):
    for i in range(3):
        _pdf_con_texto(str(tmp_path / f"NOMBRE_SECRETO_{i}.pdf"))
    _pdf_escaneado(str(tmp_path / "NOMBRE_SECRETO_scan.pdf"))
    salida_csv = tmp_path / "resumen.csv"
    codigo = mf.main([str(tmp_path), "--csv", str(salida_csv)])
    texto = capsys.readouterr().out
    assert codigo == 0
    assert "NOMBRE_SECRETO" not in texto and str(tmp_path) not in texto
    assert "Archivos analizados: 4" in texto and "pdf_texto" in texto and "pdf_escaneado" in texto
    with open(salida_csv, encoding="utf-8") as f:
        filas = list(csv.reader(f))
    assert filas[0] == ["numero", "formato"] and len(filas) == 5
    assert all("NOMBRE" not in c for fila in filas for c in fila)


def test_muestra_es_reproducible(tmp_path, capsys):
    for i in range(6):
        _pdf_con_texto(str(tmp_path / f"{i}.pdf"))
    for i in range(6):
        _pdf_escaneado(str(tmp_path / f"s{i}.pdf"))
    mf.main([str(tmp_path), "--n", "5", "--semilla", "7"])
    primera = capsys.readouterr().out
    mf.main([str(tmp_path), "--n", "5", "--semilla", "7"])
    assert capsys.readouterr().out == primera
    assert "Archivos analizados: 5" in primera


def test_carpeta_inexistente(tmp_path, capsys):
    assert mf.main([str(tmp_path / "no_existe")]) == 2
