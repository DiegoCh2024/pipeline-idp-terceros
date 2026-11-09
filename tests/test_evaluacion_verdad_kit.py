# -*- coding: utf-8 -*-
"""D-7 del protocolo de medición (M4-a): la verdad de referencia del kit pasa a la hoja de captura.

La prueba principal comprueba la correspondencia entre la verdad del generador y los campos críticos de evaluar_oe4.py: con
documentos sintéticos que el prototipo lee bien, la evaluación debe dar cero errores. Si un campo no coincide, el defecto está en la
correspondencia (o en el extractor), nunca se corrige ajustando la verdad a lo que extrae el prototipo."""
import importlib.util
import json
import os
import sys
from datetime import datetime

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, *ruta):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, *ruta))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


kit = _cargar("armar_kit_medicion_vk", "scripts", "evaluacion", "armar_kit_medicion.py")
oe4 = _cargar("evaluar_oe4_vk", "scripts", "evaluar_oe4.py")
validar = _cargar("validar_verificacion_vk", "scripts", "evaluacion", "validar_verificacion.py")
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
import generar_documentos_sinteticos as gen  # noqa: E402

HOY = datetime(2026, 10, 18)
SEMILLA = 3101


def _herramienta():
    return _cargar("verdad_desde_kit_vk", "scripts", "evaluacion", "verdad_desde_kit.py")


@pytest.fixture(scope="module")
def kit_lleno(tmp_path_factory):
    base = tmp_path_factory.mktemp("kit_verdad")
    salida = str(base / "kit")
    kit.armar(salida, SEMILLA, HOY, excluidos_nit=frozenset())
    pdfs = str(base / "pdfs")
    resumen = _herramienta().llenar(salida, carpeta_pdfs=pdfs)
    datos = oe4.cargar_verificacion(os.path.join(salida, "3_hoja_de_captura.xlsx"))
    return salida, pdfs, resumen, datos


def test_la_verdad_del_kit_trae_la_matricula_la_camara_emisora_y_el_titular_como_aparece():
    import random
    t = gen.crear_tercero(random.Random(1), 1, HOY, "juridica")
    v = kit.verdad_del_kit(gen, t)
    assert v["matricula"] == t["matricula"]
    # Regla de escritura (docs/protocolo-evaluacion.md): la cámara emisora es la ciudad que la identifica
    assert v["camara_emisora"] == t["ciudad"].split(",")[0]
    t["id_con_dv_en_banco"] = True
    assert kit.verdad_del_kit(gen, t)["id_titular_en_certificacion"] == t["nit"] + t["dv"]
    t["id_con_dv_en_banco"] = False
    assert kit.verdad_del_kit(gen, t)["id_titular_en_certificacion"] == t["nit"]


def test_cada_pdf_del_kit_tiene_su_fila_en_documentos_y_su_copia_plana(kit_lleno):
    salida, pdfs, resumen, datos = kit_lleno
    ids = [d["doc_id"] for d in datos["Documentos"]]
    assert len(ids) == len(set(ids)) == 180 == resumen["documentos"]
    assert sorted(os.path.splitext(n)[0] for n in os.listdir(pdfs)) == sorted(ids)
    assert {d["tipo_documento"] for d in datos["Documentos"]} == {"rut", "camara_comercio", "certificacion_bancaria"}
    assert {d["fuente"] for d in datos["Documentos"]} == {"nativo"}


def test_ningun_campo_queda_pendiente_y_la_verificacion_es_valida(kit_lleno):
    _, _, _, datos = kit_lleno
    assert {f["estado"] for f in datos["Campos_verificados"]} <= {"verificado", "ausente"}
    for f in datos["Campos_verificados"]:
        assert (f["estado"] == "ausente") == (f["valor_verificado"] in (None, ""))
    errores, _ = validar.validar(datos, conjunto=None)
    assert errores == []


def test_la_razon_social_y_el_nombre_quedan_ausentes_segun_el_tipo_de_persona(kit_lleno):
    _, _, _, datos = kit_lleno
    persona = {d["doc_id"]: d["tipo_persona"] for d in datos["Documentos"]}
    estado = {(f["doc_id"], f["campo"]): f["estado"] for f in datos["Campos_verificados"]}
    for doc, tipo in persona.items():
        if doc.endswith("_RUT"):
            ausente = "razon_social" if tipo == "natural" else "nombre_completo"
            presente = "nombre_completo" if tipo == "natural" else "razon_social"
            assert estado[(doc, ausente)] == "ausente" and estado[(doc, presente)] == "verificado"


def test_el_prototipo_lee_sin_errores_los_campos_y_las_personas_del_kit(kit_lleno, tmp_path):
    """Un par por estrato: la correspondencia entre la verdad y los campos críticos es exacta."""
    salida, pdfs, _, datos = kit_lleno
    asignacion = datos_asignacion(salida)
    elegidos = {}
    for fila in asignacion:
        elegidos.setdefault(fila["estrato"], fila["par"])
    codigos = codigos_de_pares(salida, set(elegidos.values()))
    documentos = [d for d in datos["Documentos"] if d["doc_id"].split("_")[0] in codigos]
    assert len(documentos) == 2 * (1 + 2 + 3 + 3)
    oe4.extraer_pdfs(documentos, pdfs, str(tmp_path / "json"), HOY)
    res = oe4.evaluar(dict(datos, Documentos=documentos), str(tmp_path / "json"))
    por_campo, global_, _, _ = res["campos"]["prototipo"]
    errores = {c: v for c, v in por_campo.items() if v["fp"] or v["fn"]}
    assert errores == {} and global_["tp"] > 0
    assert res["personas"]["prototipo"]["esperadas"] > 0
    assert res["personas"]["prototipo"]["recall"] == 1.0


def test_la_digitacion_manual_trae_solo_los_documentos_de_la_via_manual_y_los_valores_vacios(kit_lleno):
    salida, _, _, datos = kit_lleno
    manuales = set()
    for fila in datos_asignacion(salida):
        manual = fila["gemelo_primera_via"] if fila["primera_via"] == "manual" else fila["gemelo_segunda_via"]
        manuales |= codigos_de_pares(salida, {fila["par"]}, gemelo=manual)
    filas = datos["Digitacion_manual"]
    assert filas and {f["doc_id"].split("_")[0] for f in filas} == manuales
    assert all(f["valor_digitado"] in (None, "") for f in filas)
    verificados = {(f["doc_id"], f["campo"]) for f in datos["Campos_verificados"] if f["estado"] == "verificado"}
    assert {(f["doc_id"], f["campo"]) for f in filas} <= verificados


def test_no_se_sobrescribe_una_hoja_que_ya_tiene_datos(kit_lleno):
    salida, _, _, _ = kit_lleno
    with pytest.raises(ValueError):
        _herramienta().llenar(salida)


# ---------------------------------------------------------------------------------------------

def datos_asignacion(salida):
    from openpyxl import load_workbook
    wb = load_workbook(os.path.join(salida, "3_hoja_de_captura.xlsx"), read_only=True)
    return oe4.leer_hoja(wb, "Asignacion")


def codigos_de_pares(salida, pares, gemelo=None):
    import csv
    with open(os.path.join(salida, "4_verdad_y_manifiesto", "manifiesto_sha256.csv"), encoding="utf-8") as f:
        return {fila["codigo"] for fila in csv.DictReader(f)
                if fila["par"] in pares and (gemelo is None or fila["gemelo"] == gemelo)}
