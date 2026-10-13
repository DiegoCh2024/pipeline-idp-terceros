# -*- coding: utf-8 -*-
"""C5 del plan de cierre de brechas: escáner de datos personales en el historial de git y en el árbol.

Las pruebas arman repositorios temporales con valores inventados. Lo que se verifica es que el escáner encuentra el dato
donde esté (también en un commit viejo que ya se borró del árbol) y que nunca imprime el valor.
"""
import importlib.util
import io
import os
import subprocess

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "escanear_historial", os.path.join(RAIZ, "scripts", "privacidad", "escanear_historial.py"))
esc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(esc)

# Valores inventados que NO están en la lista blanca. Se arman por partes para que este mismo archivo no los contenga de
# corrido y el escáner no lo marque al revisar el árbol.
NIT_INVENTADO = "777" + "888" + "999"
NIT_CON_PUNTOS = ".".join(["777", "888", "999"])
CEDULA_INVENTADA = "5566" + "7788"
CEDULA_CON_PUNTOS = ".".join(["55", "667", "788"])
CUENTA_INVENTADA = "12345" + "09876" + "1234"
CORREO_INVENTADO = "persona.real@" + "empresa-inventada.com.co"
LISTA_BLANCA = esc.cargar_lista_blanca()


def _git(carpeta, *args):
    subprocess.run(["git", "-C", str(carpeta), *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    carpeta = tmp_path / "repo"
    carpeta.mkdir()
    _git(carpeta, "init", "-q")
    _git(carpeta, "config", "user.email", "autor@ejemplo.test")
    _git(carpeta, "config", "user.name", "Autor de prueba")
    _git(carpeta, "config", "commit.gpgsign", "false")
    return carpeta


def _commit(carpeta, nombre, contenido, mensaje="cambio"):
    ruta = carpeta / nombre
    if isinstance(contenido, bytes):
        ruta.write_bytes(contenido)
    else:
        ruta.write_text(contenido, encoding="utf-8")
    _git(carpeta, "add", nombre)
    _git(carpeta, "commit", "-q", "-m", mensaje)


def _salida(hallazgos):
    texto = io.StringIO()
    esc.informar(hallazgos, texto)
    return texto.getvalue()


# ---------------------------------------------------------------------------------------------
# Detección por línea
# ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("linea,tipo", [
    (f"NIT {NIT_INVENTADO}-4", "nit"),
    (f"NIT {NIT_CON_PUNTOS}-4", "nit"),
    (f"identificado con C.C. {CEDULA_INVENTADA}", "cedula"),
    (f"cédula de ciudadanía número {CEDULA_CON_PUNTOS}", "cedula"),
    (f"cuenta de ahorros {CUENTA_INVENTADA}", "cuenta"),
    (f"escribir a {CORREO_INVENTADO}", "correo"),
])
def test_detecta_cada_tipo_de_dato(linea, tipo):
    assert tipo in esc.tipos_en_linea(linea, LISTA_BLANCA)


@pytest.mark.parametrize("linea", [
    "contacto@proveedor.ejemplo.test",
    "juan@x.com",
    "xxxx.xxxxx@xxxxxx.xxx",
    "número de documento 12345678",       # 8 dígitos sueltos, sin «cédula» ni «C.C.» cerca
    "versión 2026-10-12 ronda 3",
])
def test_no_marca_lo_que_no_es_dato_personal(linea):
    assert esc.tipos_en_linea(linea, LISTA_BLANCA) == []


def test_la_lista_blanca_exime_a_los_valores_sinteticos_conocidos():
    sintetico = next(v for v in sorted(LISTA_BLANCA) if len(v) == 9 and v.startswith("9"))
    assert esc.tipos_en_linea(f"NIT {sintetico}", LISTA_BLANCA) == []
    assert esc.tipos_en_linea(f"NIT {sintetico}", set()) == ["nit"]


def test_un_nit_con_el_dv_pegado_se_exime_si_el_nit_esta_en_la_lista_blanca():
    sintetico = next(v for v in sorted(LISTA_BLANCA) if len(v) == 9 and v.startswith("9"))
    assert esc.tipos_en_linea(f"NIT {sintetico}8", LISTA_BLANCA) == []


# ---------------------------------------------------------------------------------------------
# Historial y árbol
# ---------------------------------------------------------------------------------------------

def test_el_historial_encuentra_el_dato_aunque_un_commit_posterior_lo_haya_borrado(repo):
    _commit(repo, "notas.txt", f"El NIT del cliente es {NIT_INVENTADO}-4\n", "agrega notas")
    primero = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=10", "HEAD"], capture_output=True,
                             text=True, check=True).stdout.strip()
    _commit(repo, "notas.txt", "Sin datos.\n", "borra el dato")
    historial = esc.escanear_historial(str(repo), LISTA_BLANCA)
    assert (primero, "notas.txt", "nit") in historial
    assert esc.escanear_arbol(str(repo), LISTA_BLANCA) == {}


def test_el_informe_no_imprime_ningun_valor(repo):
    _commit(repo, "datos.txt", f"NIT {NIT_INVENTADO}\ncuenta {CUENTA_INVENTADA}\n{CORREO_INVENTADO}\n")
    texto = _salida(esc.escanear_historial(str(repo), LISTA_BLANCA))
    for valor in (NIT_INVENTADO, CUENTA_INVENTADA, CORREO_INVENTADO, "empresa-inventada"):
        assert valor not in texto
    assert "datos.txt" in texto and "nit" in texto and "cuenta" in texto and "correo" in texto


def test_un_pdf_en_el_historial_se_informa_como_binario(repo):
    _commit(repo, "RUT_documento.pdf", b"%PDF-1.4\n\x00\x01\x02 contenido binario \xff\xfe\n")
    historial = esc.escanear_historial(str(repo), LISTA_BLANCA)
    assert any(tipo == "binario" and archivo == "RUT_documento.pdf" for (_, archivo, tipo) in historial)


def test_el_arbol_informa_un_binario_sensible(repo):
    _commit(repo, "certificacion.pdf", b"%PDF-1.4\n\x00\x01\x02\n")
    assert ("ARBOL", "certificacion.pdf", "binario") in esc.escanear_arbol(str(repo), LISTA_BLANCA)


def test_un_repositorio_limpio_no_tiene_hallazgos_y_termina_con_cero(repo, capsys):
    _commit(repo, "README.md", "Un texto sin datos personales.\n")
    assert esc.main(["--ruta", str(repo)]) == 0
    assert "Sin hallazgos" in capsys.readouterr().out


def test_con_hallazgos_termina_con_uno(repo, capsys):
    _commit(repo, "datos.txt", f"NIT {NIT_INVENTADO}\n")
    assert esc.main(["--ruta", str(repo)]) == 1
    assert NIT_INVENTADO not in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------
# Archivo de reemplazos para git filter-repo
# ---------------------------------------------------------------------------------------------

def test_exportar_reemplazos_cubre_las_formas_de_escritura_y_conserva_la_forma(repo, tmp_path):
    _commit(repo, "datos.txt", f"NIT {NIT_CON_PUNTOS}-4\ncuenta {CUENTA_INVENTADA}\n{CORREO_INVENTADO}\n")
    valores = set()
    esc.escanear_historial(str(repo), LISTA_BLANCA, valores)
    destino = tmp_path / "fuera" / "reemplazos.txt"
    destino.parent.mkdir()
    esc.exportar_reemplazos(valores, str(destino), str(repo))
    lineas = destino.read_text(encoding="utf-8").splitlines()
    assert f"{NIT_INVENTADO}==>000000000" in lineas
    assert f"{NIT_CON_PUNTOS}==>000.000.000" in lineas
    assert f"{CUENTA_INVENTADA}==>{'0' * len(CUENTA_INVENTADA)}" in lineas
    assert f"{CORREO_INVENTADO}==>correo@ejemplo.test" in lineas


def test_exportar_reemplazos_se_niega_a_escribir_dentro_del_repositorio(repo):
    with pytest.raises(ValueError):
        esc.exportar_reemplazos({("nit", NIT_INVENTADO)}, str(repo / "reemplazos.txt"), str(repo))


def test_exportar_reemplazos_no_aplica_al_arbol(repo, capsys):
    with pytest.raises(SystemExit):
        esc.main(["--ruta", str(repo), "--arbol", "--exportar-reemplazos", str(repo.parent / "x.txt")])


# ---------------------------------------------------------------------------------------------
# El árbol de este proyecto
# ---------------------------------------------------------------------------------------------

def test_el_arbol_del_proyecto_no_tiene_datos_personales_fuera_de_la_lista_blanca():
    """Si falla, hay un NIT, una cuenta, una cédula o un correo que no son de prueba (o que faltan en
    scripts/privacidad/valores_sinteticos.txt). Para ver dónde: python scripts/privacidad/escanear_historial.py --arbol"""
    hallazgos = esc.escanear_arbol(RAIZ, LISTA_BLANCA)
    assert hallazgos == {}, "el escáner encontró datos fuera de la lista blanca: " + _salida(hallazgos)
