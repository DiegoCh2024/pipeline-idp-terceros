# -*- coding: utf-8 -*-
"""El escáner de privacidad no confunde con datos personales una huella SHA-1 o SHA-256 (hexadecimal), y en el historial no lee
como texto el contenido de un archivo binario: lo informa como binario o lo deja pasar si su ruta está autorizada.

Los números y las huellas se arman al correr la prueba para que este archivo no tenga cifras largas."""
import importlib.util
import os
import subprocess

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("esc_huellas", os.path.join(RAIZ, "scripts", "privacidad", "escanear_historial.py"))
esc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(esc)

SHA256 = "7eb" + "1" * 13 + "ab" + "2" * 46           # 64 caracteres hexadecimales con tramos largos de dígitos
SHA1 = "c0" + "3" * 38                                   # 40 caracteres


def test_una_huella_hexadecimal_no_es_un_dato_personal():
    assert esc.tipos_en_linea(f'"verdad_kit.json": "{SHA256}",', set()) == []
    assert esc.tipos_en_linea(f"commit {SHA1}", set()) == []


def test_un_numero_de_cuenta_sigue_detectandose_junto_a_una_huella():
    assert esc.tipos_en_linea(f"cuenta {'4' * 12} y huella {SHA256}", set()) == ["cuenta"]


def _repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for clave, valor in (("user.email", "prueba@ejemplo.test"), ("user.name", "Prueba"), ("core.autocrlf", "false")):
        subprocess.run(["git", "-C", str(tmp_path), "config", clave, valor], check=True)
    (tmp_path / "docs").mkdir()
    # Un PDF con texto: su tabla xref trae desplazamientos de 10 dígitos que parecerían números de cuenta
    (tmp_path / "docs" / "ejemplo.pdf").write_text("%PDF-1.4\nxref\n" + "0" * 8 + "15 00000 n\n" + "9" * 12 + "\n",
                                                  encoding="latin-1")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-q", "-m", "pdf"], check=True)
    return str(tmp_path)


def test_en_el_historial_un_binario_no_se_lee_como_texto(tmp_path, monkeypatch):
    repo = _repo(tmp_path)
    hallazgos = esc.escanear_historial(repo, set())
    assert {tipo for (_, archivo, tipo) in hallazgos if archivo == "docs/ejemplo.pdf"} == {"binario"}
    monkeypatch.setattr(esc, "BINARIOS_PERMITIDOS", esc.BINARIOS_PERMITIDOS | {"docs/ejemplo.pdf"})
    assert not any(archivo == "docs/ejemplo.pdf" for (_, archivo, _) in esc.escanear_historial(repo, set()))
