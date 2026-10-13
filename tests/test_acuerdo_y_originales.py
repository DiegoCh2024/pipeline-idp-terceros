# -*- coding: utf-8 -*-
"""Acuerdo entre anotadores (kappa de Cohen) e higiene de la carpeta de originales. Todo es sintético."""
import importlib.util
import os
import subprocess

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, *ruta):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, "scripts", *ruta))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


ac = _cargar("acuerdo_anotadores_t", "evaluacion", "acuerdo_anotadores.py")
rev = _cargar("revisar_carpeta_t", "privacidad", "revisar_carpeta_de_originales.py")


# ---------------------------------------------------------------------------------------------
# Kappa
# ---------------------------------------------------------------------------------------------

def test_kappa_valores_conocidos():
    # Ejemplo clásico: 20 sí/sí, 5 sí/no, 10 no/sí, 15 no/no → po = 0,7, pe = 0,5, kappa = 0,4
    a = ["s"] * 25 + ["n"] * 25
    b = ["s"] * 20 + ["n"] * 5 + ["s"] * 10 + ["n"] * 15
    r = ac.kappa_de_cohen(a, b)
    assert r["acuerdo"] == pytest.approx(0.7) and r["esperado"] == pytest.approx(0.5) and r["kappa"] == pytest.approx(0.4)


def test_kappa_acuerdo_perfecto_y_en_contra():
    assert ac.kappa_de_cohen(["a", "b", "a", "b"], ["a", "b", "a", "b"])["kappa"] == pytest.approx(1.0)
    assert ac.kappa_de_cohen(["a", "b", "a", "b"], ["b", "a", "b", "a"])["kappa"] == pytest.approx(-1.0)


def test_kappa_no_definido_si_todo_es_una_sola_categoria():
    r = ac.kappa_de_cohen(["coincide"] * 10, ["coincide"] * 10)
    assert r["kappa"] is None and r["acuerdo"] == 1.0 and "no está definido" in r["nota"]
    assert ac.kappa_de_cohen([], [])["kappa"] is None


def test_kappa_exige_los_mismos_elementos():
    with pytest.raises(ValueError):
        ac.kappa_de_cohen(["a"], ["a", "b"])


# ---------------------------------------------------------------------------------------------
# Comprobación
# ---------------------------------------------------------------------------------------------

def _filas(juicios):
    return [{"doc_id": f"D{i:03d}", "campo": "nit", "persona_a": a, "persona_b": b} for i, (a, b) in enumerate(juicios, 1)]


def test_comprobacion_calcula_el_kappa_y_lista_los_desacuerdos_sin_valores():
    juicios = [("coincide", "coincide")] * 12 + [("no coincide", "no coincide")] * 3 + [("coincide", "no coincide")]
    r = ac.comprobacion(_filas(juicios))
    assert r["n"] == 16 and r["desacuerdos"] == [("D016", "nit")] and r["no_coincide_para_alguna"] == 4
    assert 0.7 < r["kappa"] < 0.9
    texto = ac.informe_comprobacion(r)
    assert "D016 · nit" in texto and "Kappa de Cohen" in texto


@pytest.mark.parametrize("kappa,esperado", [(0.85, "cumple"), (0.79, "NO cumple"), (None, "no definido")])
def test_veredicto_con_el_criterio_de_0_80(kappa, esperado):
    assert esperado in ac.veredicto(kappa)


def test_acepta_si_y_no_como_juicios_y_rechaza_otros():
    assert ac._juicio("Sí") == "coincide" and ac._juicio("NO") == "no coincide"
    with pytest.raises(ValueError):
        ac._juicio("tal vez")


def test_la_linea_de_comandos_de_comprobacion(tmp_path, capsys):
    csv_ruta = tmp_path / "j.csv"
    csv_ruta.write_text("doc_id,campo,persona_a,persona_b\nD001,nit,coincide,coincide\nD002,dv,no coincide,coincide\n"
                        "D003,nit,coincide,coincide\nD004,nit,no coincide,no coincide\n", encoding="utf-8")
    assert ac.main(["comprobacion", str(csv_ruta)]) == 0
    assert "D002 · dv" in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------
# Transcripciones independientes
# ---------------------------------------------------------------------------------------------

def _datos(valores, estados=None):
    estados = estados or {}
    return {"Campos_verificados": [
        {"doc_id": d, "campo": c, "valor_verificado": v, "estado": estados.get((d, c), "verificado" if v is not None else "ausente")}
        for (d, c), v in valores.items()]}


def test_transcripciones_compara_con_la_misma_normalizacion_que_la_evaluacion():
    a = _datos({("D1", "nit"): "900.123.456", ("D1", "razon_social"): "Empresa Ñandú S.A.S.", ("D1", "ciudad"): "Bogotá"})
    b = _datos({("D1", "nit"): "900123456", ("D1", "razon_social"): "EMPRESA NANDU SAS", ("D1", "ciudad"): "Medellín"})
    r = ac.transcripciones(a, b)
    assert r["comparados"] == 3 and r["iguales"] == 2 and r["desacuerdos"] == [("D1", "ciudad")]
    assert r["acuerdo_ic"][0] < r["acuerdo"] < r["acuerdo_ic"][1]


def test_transcripciones_ignora_pendientes_y_cuenta_lo_que_esta_en_una_sola_plantilla():
    a = _datos({("D1", "nit"): "900123456", ("D1", "ciudad"): None, ("D1", "dv"): "1"}, {("D1", "ciudad"): "pendiente"})
    b = _datos({("D1", "nit"): "900123456", ("D1", "ciudad"): "Bogotá", ("D2", "nit"): "900123457"})
    r = ac.transcripciones(a, b)
    assert r["comparados"] == 1 and r["pendientes"] == 1 and r["solo_en_uno"] == 2


def test_transcripciones_kappa_de_presencia_detecta_quien_ve_ausente_un_campo():
    a = _datos({("D1", "nit"): "900123456", ("D1", "correo_electronico"): None, ("D2", "nit"): "900123457", ("D2", "ciudad"): None})
    b = _datos({("D1", "nit"): "900123456", ("D1", "correo_electronico"): "a@ejemplo.test", ("D2", "nit"): "900123457", ("D2", "ciudad"): None})
    r = ac.transcripciones(a, b)
    assert ("D1", "correo_electronico") in r["desacuerdos"] and r["kappa_presencia"]["kappa"] < 1.0


def test_el_informe_de_transcripciones_no_muestra_valores():
    a = _datos({("D1", "razon_social"): "EMPRESA CONFIDENCIAL ALFA"})
    b = _datos({("D1", "razon_social"): "EMPRESA CONFIDENCIAL BETA"})
    assert "CONFIDENCIAL" not in ac.informe_transcripciones(ac.transcripciones(a, b))


# ---------------------------------------------------------------------------------------------
# Carpeta de originales
# ---------------------------------------------------------------------------------------------

def test_una_carpeta_limpia_no_tiene_problemas(tmp_path):
    carpeta = tmp_path / "privado" / "originales"
    carpeta.mkdir(parents=True)
    (carpeta / "D001_RUT.pdf").write_bytes(b"%PDF")
    (carpeta / "lista.txt").write_text("x", encoding="utf-8")
    assert rev.revisar(str(carpeta)) == []


@pytest.mark.parametrize("nombre", ["RUT_" + "900" + "123" + "456" + ".pdf", "cedula_" + "52" + ".123" + ".456" + ".pdf",
                                    "juan" + "@" + "ejemplo.test.pdf"])
def test_un_nombre_con_datos_personales_se_marca_sin_mostrarlo(tmp_path, nombre):
    carpeta = tmp_path / "privado"
    carpeta.mkdir()
    (carpeta / nombre).write_bytes(b"%PDF")
    problemas = rev.revisar(str(carpeta))
    assert problemas and all(nombre not in motivo for _, motivo in problemas)
    assert problemas[0][0] == "#1"


def test_una_carpeta_sincronizada_con_la_nube_se_marca(tmp_path):
    carpeta = tmp_path / "OneDrive - Empresa" / "originales"
    carpeta.mkdir(parents=True)
    assert any("nube" in m for _, m in rev.revisar(str(carpeta)))
    otra = tmp_path / "Dropbox" / "x"
    otra.mkdir(parents=True)
    assert any("nube" in m for _, m in rev.revisar(str(otra)))


def test_una_carpeta_dentro_de_un_repositorio_se_marca(tmp_path):
    repo = tmp_path / "repo"
    (repo / "originales").mkdir(parents=True)
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, capture_output=True)
    assert any("repositorio de git" in m for _, m in rev.revisar(str(repo / "originales")))


def test_un_tipo_de_archivo_inesperado_y_una_carpeta_inexistente(tmp_path):
    carpeta = tmp_path / "privado"
    carpeta.mkdir()
    (carpeta / "programa.exe").write_bytes(b"x")
    assert any("tipo de archivo inesperado" in m for _, m in rev.revisar(str(carpeta)))
    assert rev.revisar(str(tmp_path / "no_existe")) == [("-", "la carpeta no existe")]


def test_la_linea_de_comandos_termina_con_uno_si_hay_problemas(tmp_path, capsys):
    carpeta = tmp_path / "Dropbox"
    carpeta.mkdir()
    assert rev.main([str(carpeta)]) == 1
    assert "cifrar" in capsys.readouterr().out
