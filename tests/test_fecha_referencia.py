# -*- coding: utf-8 -*-
"""T7 del plan de cierre de brechas: la vigencia se evalúa contra una fecha de referencia fija, no contra el reloj.

Defecto que corrige: las validaciones de vigencia usaban datetime.now() por defecto, así que el mismo documento daba
resultados distintos según el día de ejecución y una evaluación no se podía repetir. Todos los documentos son sintéticos.
"""
import os
import random
import sys
from datetime import date, datetime

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
import generar_documentos_sinteticos as gen  # noqa: E402

from idp_terceros import camara_comercio, certificacion_bancaria, modulo1, rut  # noqa: E402

HOY = date(2026, 10, 1)
REFERENCIA = datetime(2026, 10, 1)


@pytest.fixture(scope="module")
def pdfs(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("fecha_ref")
    t = gen.crear_tercero(random.Random(9), 0, HOY, tipo="juridica")
    rng = random.Random(9)
    rutas = {}
    for clave, paginas in (("rut", gen.paginas_rut(t, HOY)), ("cc", gen.paginas_camara(t, HOY, rng)),
                           ("cb", gen.paginas_certificacion(t, HOY))):
        rutas[clave] = str(carpeta / f"{clave}.pdf")
        gen.escribir_pdf(paginas, rutas[clave])
    return rutas


def _reloj_en(monkeypatch, modulos, anio):
    class RelojFalso(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(anio, 6, 15)

    for modulo in modulos:
        monkeypatch.setattr(modulo, "datetime", RelojFalso)


def _vigencia(resultado):
    v = resultado.get("vigencia") or {}
    return resultado["estado"], v.get("vigente")


@pytest.mark.parametrize("clave,extractor,modulo", [
    ("rut", rut.extraer_rut, rut),
    ("cc", camara_comercio.extraer_camara_comercio, camara_comercio),
    ("cb", certificacion_bancaria.extraer_certificacion_bancaria, certificacion_bancaria),
])
def test_con_fecha_de_referencia_el_resultado_no_depende_del_reloj(pdfs, monkeypatch, clave, extractor, modulo):
    esperado = _vigencia(extractor(pdfs[clave], fecha_referencia=REFERENCIA))
    _reloj_en(monkeypatch, [modulo], 2030)
    assert _vigencia(extractor(pdfs[clave], fecha_referencia=REFERENCIA)) == esperado
    _reloj_en(monkeypatch, [modulo], 2027)
    assert _vigencia(extractor(pdfs[clave], fecha_referencia=REFERENCIA)) == esperado


def test_la_referencia_fija_marca_vigentes_los_documentos_de_la_fecha_de_prueba(pdfs):
    assert rut.extraer_rut(pdfs["rut"], fecha_referencia=REFERENCIA)["vigencia"]["vigente"] is True
    assert camara_comercio.extraer_camara_comercio(pdfs["cc"], fecha_referencia=REFERENCIA)["vigencia"]["vigente"] is True
    assert certificacion_bancaria.extraer_certificacion_bancaria(
        pdfs["cb"], fecha_referencia=REFERENCIA)["vigencia"]["vigente"] is True


def test_una_fecha_sin_hora_se_acepta(pdfs):
    assert rut.extraer_rut(pdfs["rut"], fecha_referencia=HOY)["vigencia"]["vigente"] is True
    assert camara_comercio.extraer_camara_comercio(pdfs["cc"], fecha_referencia=HOY)["vigencia"]["vigente"] is True


def test_una_referencia_posterior_vence_los_documentos(pdfs):
    futura = datetime(2027, 6, 15)
    assert rut.extraer_rut(pdfs["rut"], fecha_referencia=futura)["vigencia"]["vigente"] is False


# ---------------------------------------------------------------------------------------------
# El portal usa la fecha de carga registrada en el trámite
# ---------------------------------------------------------------------------------------------

def test_el_portal_pasa_la_fecha_de_carga_del_tramite_a_los_extractores(monkeypatch, tmp_path):
    visto = {}

    def falso(ruta, fecha_referencia=None):
        visto["fecha_referencia"] = fecha_referencia
        return {"estado": "OK", "tipo_persona": "juridica", "campos": {"nit": {"valor": "900150015"}}}

    monkeypatch.setattr(modulo1, "extraer_rut", falso)
    monkeypatch.setattr(modulo1, "guardar_documento",
                        lambda *a, **k: {"ruta_archivo": str(tmp_path / "x.pdf"), "version": 1})
    carga = datetime(2026, 9, 30, 10, 0)
    modulo1.TRAMITES["TRM-FECHA"] = {"codigo": "TRM-FECHA", "tipo_persona_esperado": "juridica", "t_primer_documento": carga}
    modulo1.cargar_rut("TRM-FECHA", str(tmp_path / "rut.pdf"))
    assert visto.get("fecha_referencia") == carga


def test_un_extractor_que_no_acepta_la_fecha_se_llama_como_antes(monkeypatch, tmp_path):
    monkeypatch.setattr(modulo1, "extraer_rut",
                        lambda ruta: {"estado": "OK", "tipo_persona": "juridica", "campos": {"nit": {"valor": "900150015"}}})
    monkeypatch.setattr(modulo1, "guardar_documento",
                        lambda *a, **k: {"ruta_archivo": str(tmp_path / "x.pdf"), "version": 1})
    modulo1.TRAMITES["TRM-FECHA2"] = {"codigo": "TRM-FECHA2", "tipo_persona_esperado": "juridica"}
    modulo1.cargar_rut("TRM-FECHA2", str(tmp_path / "rut.pdf"))
    assert modulo1.TRAMITES["TRM-FECHA2"]["rut_resultado"]["estado"] == "OK"


# ---------------------------------------------------------------------------------------------
# La evaluación toma la fecha de referencia del archivo de verificación
# ---------------------------------------------------------------------------------------------
import importlib.util  # noqa: E402
import json  # noqa: E402

_spec = importlib.util.spec_from_file_location("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
oe4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(oe4)


def _libro(tmp_path, fecha):
    from openpyxl import load_workbook
    ruta = str(tmp_path / "verificacion.xlsx")
    oe4.crear_plantilla(ruta)
    wb = load_workbook(ruta)
    wb["Documentos"].append(["D001", "rut", "juridica", "nativo", ""])
    if fecha is not None:
        for fila in wb["Parametros"].iter_rows(min_row=2):
            if fila[0].value == "fecha_referencia":
                fila[1].value = fecha
    wb.save(ruta)
    return ruta


def test_la_plantilla_trae_el_parametro_de_la_fecha_de_referencia(tmp_path):
    datos = oe4.cargar_verificacion(_libro(tmp_path, None))
    assert any(f["parametro"] == "fecha_referencia" for f in datos["Parametros"])
    assert oe4.fecha_referencia_de(datos) is None


@pytest.mark.parametrize("valor,esperado", [("2026-10-01", datetime(2026, 10, 1)), ("01-10-2026", datetime(2026, 10, 1)),
                                            (datetime(2026, 10, 1, 8, 30), datetime(2026, 10, 1, 8, 30))])
def test_la_fecha_de_referencia_se_lee_en_los_formatos_habituales(tmp_path, valor, esperado):
    assert oe4.fecha_referencia_de(oe4.cargar_verificacion(_libro(tmp_path, valor))) == esperado


def test_una_fecha_de_referencia_ilegible_falla_con_claridad(tmp_path):
    with pytest.raises(ValueError):
        oe4.fecha_referencia_de(oe4.cargar_verificacion(_libro(tmp_path, "ayer")))


def test_extraer_pasa_la_fecha_a_los_extractores_y_la_deja_registrada(tmp_path, pdfs):
    libro = _libro(tmp_path, "2026-10-01")
    datos = oe4.cargar_verificacion(libro)
    carpeta_pdf = tmp_path / "pdf"
    carpeta_pdf.mkdir()
    (carpeta_pdf / "D001.pdf").write_bytes(open(pdfs["rut"], "rb").read())
    salida = tmp_path / "json"
    oe4.extraer_pdfs(datos["Documentos"], str(carpeta_pdf), str(salida), oe4.fecha_referencia_de(datos))
    resultado = json.load(open(salida / "D001.json", encoding="utf-8"))
    assert resultado["fecha_referencia"].startswith("2026-10-01")
    assert resultado["vigencia"]["vigente"] is True
    assert len(resultado["parametros"]["hash"]) == 16  # configuración con la que se obtuvo (T9)


def test_extraer_sin_fecha_de_referencia_aborta_en_vez_de_usar_el_reloj(tmp_path, capsys):
    libro = _libro(tmp_path, None)
    assert oe4.main(["evaluar_oe4.py", "extraer", libro, str(tmp_path), str(tmp_path / "salida")]) == 2
    assert "fecha_referencia" in capsys.readouterr().out
