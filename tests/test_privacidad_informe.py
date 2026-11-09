# -*- coding: utf-8 -*-
"""El informe (la tesis en Word) se versiona en `informe/`. El escáner no lo rechaza como binario: extrae su texto (cuerpo,
encabezados, pies, notas y metadatos) y lo revisa con las mismas reglas que el resto del repositorio."""
import importlib.util
import io
import os
import subprocess

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "escanear_historial_informe", os.path.join(RAIZ, "scripts", "privacidad", "escanear_historial.py"))
esc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(esc)

# Inventados y fuera de la lista blanca; se arman por partes para que este archivo no los contenga de corrido.
NIT_INVENTADO = "777" + "888" + "999"
CORREO_INVENTADO = "persona.real@" + "empresa-inventada.com.co"
LISTA_BLANCA = esc.cargar_lista_blanca()


def _git(carpeta, *args):
    subprocess.run(["git", "-C", str(carpeta), *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    carpeta = tmp_path / "repo"
    (carpeta / "informe").mkdir(parents=True)
    _git(carpeta, "init", "-q")
    _git(carpeta, "config", "user.email", "autor@ejemplo.test")
    _git(carpeta, "config", "user.name", "Autor de prueba")
    _git(carpeta, "config", "commit.gpgsign", "false")
    return carpeta


def _word(texto="Texto sin datos personales.", encabezado=None, autor=None):
    import docx
    d = docx.Document()
    d.add_paragraph(texto)
    if encabezado:
        d.sections[0].header.paragraphs[0].text = encabezado
    if autor:
        d.core_properties.author = autor
    salida = io.BytesIO()
    d.save(salida)
    return salida.getvalue()


def _commit(carpeta, nombre, contenido, mensaje="cambio"):
    ruta = carpeta / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(contenido)
    _git(carpeta, "add", nombre)
    _git(carpeta, "commit", "-q", "-m", mensaje)


def test_un_word_del_informe_no_es_binario_y_su_texto_se_revisa(repo):
    _commit(repo, "informe/tesis.docx", _word(f"El NIT del tercero es {NIT_INVENTADO}."))
    hallazgos = esc.escanear_arbol(str(repo), LISTA_BLANCA)
    assert ("ARBOL", "informe/tesis.docx", "nit") in hallazgos
    assert ("ARBOL", "informe/tesis.docx", "binario") not in hallazgos


def test_un_word_limpio_del_informe_no_tiene_hallazgos(repo):
    _commit(repo, "informe/tesis.docx", _word())
    assert not esc.escanear_arbol(str(repo), LISTA_BLANCA)


def test_un_word_fuera_de_informe_sigue_siendo_un_binario_sensible(repo):
    _commit(repo, "docs/otro.docx", _word())
    assert ("ARBOL", "docs/otro.docx", "binario") in esc.escanear_arbol(str(repo), LISTA_BLANCA)


def test_tambien_se_revisan_el_encabezado_y_los_metadatos(repo):
    _commit(repo, "informe/tesis.docx", _word(encabezado=f"Contacto {CORREO_INVENTADO}", autor=CORREO_INVENTADO))
    hallazgos = esc.escanear_arbol(str(repo), LISTA_BLANCA)
    assert hallazgos[("ARBOL", "informe/tesis.docx", "correo")] == 2


def test_el_historial_lee_el_texto_de_cada_version_del_word(repo):
    _commit(repo, "informe/tesis.docx", _word(f"Dato que no debía estar: {NIT_INVENTADO}."), "primera versión")
    _commit(repo, "informe/tesis.docx", _word(), "se corrige")
    hallazgos = esc.escanear_historial(str(repo), LISTA_BLANCA)
    assert [clave for clave in hallazgos if clave[1] == "informe/tesis.docx" and clave[2] == "nit"], "la versión vieja sigue en el historial"
    assert not [clave for clave in hallazgos if clave[2] == "binario"]


def test_el_informe_del_historial_no_imprime_ningun_valor(repo):
    _commit(repo, "informe/tesis.docx", _word(f"NIT {NIT_INVENTADO}"))
    salida = io.StringIO()
    esc.informar(esc.escanear_historial(str(repo), LISTA_BLANCA), salida)
    assert NIT_INVENTADO not in salida.getvalue() and "informe/tesis.docx" in salida.getvalue()


def test_un_word_del_informe_ilegible_se_informa_en_lugar_de_ignorarse(repo):
    _commit(repo, "informe/roto.docx", b"esto no es un archivo de Word")
    assert ("ARBOL", "informe/roto.docx", "ilegible") in esc.escanear_arbol(str(repo), LISTA_BLANCA)


@pytest.mark.parametrize("plantilla, tipo", [
    ("El NIT del tercero es {nit}.", "nit"),
    ("La cuenta es {cuenta}.", "cuenta"),
    ("Datos: {nit}, y nada más", "nit"),
])
def test_un_numero_al_final_de_una_oracion_tambien_se_detecta(plantilla, tipo):
    linea = plantilla.format(nit=NIT_INVENTADO, cuenta="12345" + "09876" + "1234")
    assert tipo in esc.tipos_en_linea(linea, LISTA_BLANCA)


def test_un_numero_con_decimales_no_se_confunde_con_un_nit():
    assert esc.tipos_en_linea("el índice fue 123.456.789.012 en total", LISTA_BLANCA) != ["nit"]


# ---------------------------------------------------------------------------------------------
# Lo que un Word trae y no es dato personal: códigos de campo, DOI y estadísticas del archivo
# ---------------------------------------------------------------------------------------------

def _word_con_campo_y_doi():
    import docx
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    d = docx.Document()
    p = d.add_paragraph("Ver la tabla")
    instr = OxmlElement("w:instrText")
    instr.text = " PAGEREF _Toc" + "242" + "739" + "129 \\h "
    r = OxmlElement("w:r")
    r.append(instr)
    p._p.append(r)
    d.add_paragraph("Cohen, J. (1960). Educational and Psychological Measurement. https://doi.org/10.1177/"
                    + "0013164" + "46002000104")
    salida = io.BytesIO()
    d.save(salida)
    return salida.getvalue()


def test_los_codigos_de_campo_y_los_doi_no_son_datos_personales():
    lineas = esc.lineas_de_word(_word_con_campo_y_doi())
    assert not any(esc.tipos_en_linea(l, LISTA_BLANCA) for l in lineas)


def test_las_estadisticas_del_archivo_no_se_juntan_en_un_numero_largo():
    import zipfile
    original = io.BytesIO(_word())
    salida = io.BytesIO()
    with zipfile.ZipFile(original) as z, zipfile.ZipFile(salida, "w") as w:
        for item in z.infolist():
            datos = z.read(item.filename)
            if item.filename == "docProps/app.xml":
                datos = (b'<?xml version="1.0"?><Properties><TotalTime>1234</TotalTime><Pages>111</Pages>'
                         b"<Words>34567</Words><Characters>890123</Characters></Properties>")
            w.writestr(item, datos)
    lineas = esc.lineas_de_word(salida.getvalue())
    assert not any(esc.tipos_en_linea(l, LISTA_BLANCA) for l in lineas)


def test_el_historial_no_usa_la_conversion_a_texto_de_git_para_los_word(repo):
    """Git para Windows trae un atributo que convierte los .docx a texto en `git log -p` (astextplain). Ese texto trae los
    códigos de campo sin filtrar; el Word se debe leer solo con `lineas_de_word`, no además como líneas del diff."""
    (repo / ".gitattributes").write_text("*.docx diff=comotexto\n", encoding="utf-8")
    _git(repo, "config", "diff.comotexto.textconv", "printf 'PAGEREF _Toc" + "242" + "739" + "129 \\n'; true")
    _commit(repo, "informe/tesis.docx", _word())
    assert not esc.escanear_historial(str(repo), LISTA_BLANCA)


def test_las_figuras_del_informe_se_permiten_y_otras_imagenes_no(repo):
    png = bytes.fromhex("89504e470d0a1a0a") + b"\x00" * 16
    _commit(repo, "informe/figuras/figura1.png", png)
    _commit(repo, "documentos/foto.png", png)
    hallazgos = esc.escanear_arbol(str(repo), LISTA_BLANCA)
    assert ("ARBOL", "informe/figuras/figura1.png", "binario") not in hallazgos
    assert ("ARBOL", "documentos/foto.png", "binario") in hallazgos
