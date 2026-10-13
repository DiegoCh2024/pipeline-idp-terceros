# -*- coding: utf-8 -*-
"""
Sustitución en origen SIN pasar los originales por el prototipo (documentos del conjunto reservado): se sustituye solo lo que
trae la lista escrita por la persona. Todo es sintético.
"""
import io
import os
import sys
from contextlib import redirect_stdout

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "scripts"))
import generar_documentos_sinteticos as gen  # noqa: E402
import sustituir_en_origen as sus  # noqa: E402
import verificar_anonimizacion as ver  # noqa: E402

from idp_terceros.camara_comercio import extraer_camara_comercio  # noqa: E402
from idp_terceros.rut import calcular_dv_nit, extraer_rut  # noqa: E402


def _lista_de_la_persona(v):
    """Lo que escribiría quien conoce el documento: NIT con DV, nombres, correo, teléfono, cuenta e identificaciones."""
    valores = [v["nit"] + v["dv"], v["nombre"], v["correo"], v["telefono"], v["numero_cuenta"], v["direccion"]]
    for r in v["representantes"]:
        valores += [r["numero"], r["nombre_rut"]]
    for s in v["socios"]:
        valores += [s["numero"], s["nombre"]]
    return valores


@pytest.fixture(scope="module")
def caso(tmp_path_factory):
    base = tmp_path_factory.mktemp("sin_extractores")
    originales = base / "originales"
    v = next(x for x in gen.generar(61, 12, str(originales), tipo="juridica") if len(x["representantes"]) >= 2 and x["socios"])
    lista = base / "valores.txt"
    lista.write_text("\n".join(_lista_de_la_persona(v)), encoding="utf-8")
    archivos = [str(originales / v["archivos"][k]) for k in ("rut", "camara", "certificacion_bancaria")]
    return {"v": v, "base": base, "lista": str(lista), "archivos": archivos}


def _correr(caso, salida, monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("el prototipo no debía leer los originales")

    monkeypatch.setattr(sus, "extraer", prohibido)
    texto = io.StringIO()
    with redirect_stdout(texto):
        estado = sus.sustituir("R01", caso["archivos"], str(salida), extra=caso["lista"], usar_extractores=False)
    return estado, texto.getvalue()


def test_no_se_llama_a_los_extractores_y_termina_bien(caso, tmp_path, monkeypatch):
    estado, _ = _correr(caso, tmp_path / "salida", monkeypatch)
    assert estado == 0
    assert sorted(os.listdir(tmp_path / "salida")) == ["R01_BANCO.pdf", "R01_CAMARA.pdf", "R01_RUT.pdf"]


def test_ningun_valor_de_la_lista_queda_en_las_salidas_ni_se_imprime(caso, tmp_path, monkeypatch):
    estado, salida_texto = _correr(caso, tmp_path / "salida", monkeypatch)
    ids = ver.cargar_identificadores(caso["lista"])
    assert ver.revisar([str(tmp_path / "salida")], ids, imprimir=lambda *_: None)[0] == 0
    for valor in _lista_de_la_persona(caso["v"]):
        assert str(valor) not in salida_texto


def test_el_nit_nuevo_conserva_un_digito_de_verificacion_valido_en_todos_los_documentos(caso, tmp_path, monkeypatch):
    _correr(caso, tmp_path / "salida", monkeypatch)
    monkeypatch.undo()
    rut = extraer_rut(str(tmp_path / "salida" / "R01_RUT.pdf"))["campos"]
    cam = extraer_camara_comercio(str(tmp_path / "salida" / "R01_CAMARA.pdf"))["campos"]
    assert rut["nit"]["valor"] != caso["v"]["nit"]
    assert str(calcular_dv_nit(rut["nit"]["valor"])) == rut["dv"]["valor"]
    assert cam["nit"]["valor"] == rut["nit"]["valor"]


def test_exige_la_lista_y_no_permite_comprobar_la_lectura(caso, tmp_path):
    with pytest.raises(ValueError):
        sus.sustituir("R01", caso["archivos"], str(tmp_path / "a"), usar_extractores=False)
    with pytest.raises(ValueError):
        sus.sustituir("R01", caso["archivos"], str(tmp_path / "b"), extra=caso["lista"], comprobar=True, usar_extractores=False)


def test_la_linea_de_comandos_acepta_sin_extractores(caso, tmp_path, monkeypatch):
    monkeypatch.setattr(sus, "extraer", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no debía leer")))
    codigo = sus.main(["R01", *caso["archivos"], "--salida", str(tmp_path / "s"), "--extra", caso["lista"], "--sin-extractores"])
    assert codigo == 0
