# -*- coding: utf-8 -*-
"""
Pasa la verdad de referencia del kit de la medición de tiempos a su hoja de captura (D-7 del protocolo de medición, M4-a).

Llena, en 3_hoja_de_captura.xlsx del kit:
  Documentos             una fila por PDF del kit; doc_id = nombre del archivo sin extensión (MED-017_RUT)
  Campos_verificados     cada campo crítico de evaluar_oe4.py con su valor «verificado», o «ausente» si el documento no lo trae
  Personas_verificadas   las identificaciones de representantes y socios que trae cada documento
  Digitacion_manual      el esqueleto de los documentos que van por la vía manual según la Asignacion: doc_id y campo, con
                         valor_digitado vacío para transcribir lo que el gestor guardó. Solo los campos que el gestor digita en
                         el formulario (CAMPOS_DEL_FORMULARIO); el NIT y la razón social los deja el observador al crear el trámite.
  Parametros             fecha_referencia = la fecha de generación del kit, si está vacía (todos los documentos están vigentes)

y, con --pdfs, copia los PDF a una sola carpeta como <doc_id>.pdf, que es como los busca `evaluar_oe4.py extraer`.

La verdad sale del generador (verdad_kit.json y registro_del_kit.json), nunca de lo que extrae el prototipo. No sobrescribe una
hoja que ya tiene datos.

Uso:
    python scripts/evaluacion/verdad_desde_kit.py KIT [--libro KIT/3_hoja_de_captura.xlsx] [--pdfs CARPETA]
"""
import argparse
import csv
import importlib.util
import json
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar_oe4():
    spec = importlib.util.spec_from_file_location("evaluar_oe4_verdad_kit", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


oe4 = _cargar_oe4()

TIPO_DEL_ARCHIVO = {"RUT": "rut", "CAMARA": "camara_comercio", "BANCO": "certificacion_bancaria"}
HOJAS_QUE_SE_LLENAN = ("Documentos", "Campos_verificados", "Personas_verificadas", "Digitacion_manual")
# Campos críticos que el gestor digita en el formulario de la plataforma (Tabla F2 de la tesis): ubicación y contacto, actividad
# económica y datos bancarios. Las fechas de los documentos, la matrícula y el año renovado no se digitan.
CAMPOS_DEL_FORMULARIO = {
    "rut": ["direccion_principal", "ciudad", "correo_electronico", "telefono_1", "actividad_principal_codigo"],
    "camara_comercio": [],
    "certificacion_bancaria": ["banco", "nombre_titular", "numero_identificacion_titular", "tipo_cuenta", "numero_cuenta"],
}


def valores_verdaderos(tipo, v, anio_renovado):
    """{campo crítico: valor o None (el documento no lo trae)} para un documento del tipo dado."""
    juridica = v["tipo_persona"] == "juridica"
    if tipo == "rut":
        return {"nit": v["nit"], "dv": v["dv"],
                "razon_social": v["nombre"] if juridica else None,
                "nombre_completo": None if juridica else v["nombre"],
                "direccion_principal": v["direccion"], "ciudad": v["ciudad"], "correo_electronico": v["correo"],
                "telefono_1": v["telefono"], "actividad_principal_codigo": v["ciiu"],
                "fecha_generacion_documento": v["fecha_rut"]}
    if tipo == "camara_comercio":
        return {"nit": v["nit"], "razon_social": v["nombre"], "camara_comercio_emisora": v["camara_emisora"],
                "matricula_no": v["matricula"], "fecha_expedicion": v["fecha_camara"],
                "ultimo_ano_renovado": anio_renovado, "ciiu_principal": v["ciiu"]}
    return {"banco": v["banco"], "nombre_titular": v["titular"], "numero_identificacion_titular": v["id_titular_en_certificacion"],
            "tipo_cuenta": v["tipo_cuenta"], "numero_cuenta": v["numero_cuenta"], "fecha_expedicion": v["fecha_certificacion"]}


def personas_verdaderas(tipo, v):
    """[(número de identificación, rol)] de las personas que trae el documento."""
    if tipo == "rut":
        return [(r["numero"], "representante") for r in v["representantes"]] + [(s["numero"], "socio") for s in v["socios"]]
    if tipo == "camara_comercio":
        return [(r["numero"], "representante") for r in v["representantes"]]
    return []


def _manifiesto(kit):
    with open(os.path.join(kit, "4_verdad_y_manifiesto", "manifiesto_sha256.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _gemelos_manuales(wb):
    """{(par, gemelo)} que van por la vía manual, según la hoja Asignacion."""
    manuales = set()
    for fila in oe4.leer_hoja(wb, "Asignacion"):
        for via, gemelo in (("primera_via", "gemelo_primera_via"), ("segunda_via", "gemelo_segunda_via")):
            if fila.get(via) == "manual":
                manuales.add((fila["par"], fila[gemelo]))
    return manuales


def llenar(kit, libro=None, carpeta_pdfs=None):
    """Llena las hojas del libro (por omisión, la hoja de captura del kit) y devuelve un resumen con conteos."""
    from openpyxl import load_workbook

    libro = libro or os.path.join(kit, "3_hoja_de_captura.xlsx")
    with open(os.path.join(kit, "4_verdad_y_manifiesto", "verdad_kit.json"), encoding="utf-8") as f:
        verdad = json.load(f)
    with open(os.path.join(kit, "registro_del_kit.json"), encoding="utf-8") as f:
        registro = json.load(f)
    anio_renovado = registro["fecha_generacion"][:4]   # el generador escribe el año de generación como último año renovado

    wb = load_workbook(libro)
    for hoja in HOJAS_QUE_SE_LLENAN:
        if oe4.leer_hoja(wb, hoja):
            raise ValueError(f"La hoja {hoja} ya tiene datos: no se sobrescribe.")
    manuales = _gemelos_manuales(wb)
    if not manuales:
        raise ValueError("La hoja Asignacion no dice qué gemelo va por la vía manual.")

    resumen = {"documentos": 0, "campos_verificados": 0, "campos_ausentes": 0, "personas": 0, "filas_digitacion": 0}
    for fila in sorted(_manifiesto(kit), key=lambda f: f["archivo"]):
        doc_id = os.path.splitext(os.path.basename(fila["archivo"]))[0]
        tipo = TIPO_DEL_ARCHIVO[doc_id.rsplit("_", 1)[1]]
        v = verdad[fila["codigo"]]
        wb["Documentos"].append([doc_id, tipo, v["tipo_persona"], "nativo",
                                 f"{fila['par']} {fila['estrato']} gemelo {fila['gemelo']}"])
        resumen["documentos"] += 1
        valores = valores_verdaderos(tipo, v, anio_renovado)
        for campo in oe4.CAMPOS_CRITICOS[tipo]:
            valor = valores[campo]
            estado = "ausente" if valor in (None, "") else "verificado"
            wb["Campos_verificados"].append([doc_id, campo, None if estado == "ausente" else str(valor), estado])
            resumen["campos_verificados" if estado == "verificado" else "campos_ausentes"] += 1
        for numero, rol in personas_verdaderas(tipo, v):
            wb["Personas_verificadas"].append([doc_id, str(numero), rol])
            resumen["personas"] += 1
        if (fila["par"], fila["gemelo"]) in manuales:
            for campo in CAMPOS_DEL_FORMULARIO[tipo]:
                if valores[campo] not in (None, ""):
                    wb["Digitacion_manual"].append([doc_id, campo, None])
                    resumen["filas_digitacion"] += 1
        if carpeta_pdfs:
            os.makedirs(carpeta_pdfs, exist_ok=True)
            destino = os.path.join(carpeta_pdfs, f"{doc_id}.pdf")
            if os.path.exists(destino):
                raise FileExistsError(f"{destino} ya existe: no se sobrescribe.")
            shutil.copy2(os.path.join(kit, fila["archivo"]), destino)

    for celda_parametro, celda_valor in wb["Parametros"].iter_rows(min_row=2, max_col=2):
        if celda_parametro.value == "fecha_referencia" and celda_valor.value in (None, ""):
            celda_valor.value = registro["fecha_generacion"]
    wb.save(libro)
    return resumen


HOJA_CASILLA_53 = "Responsabilidades_verificadas"


def llenar_casilla_53(kit, libro=None):
    """Agrega la hoja Responsabilidades_verificadas: los códigos de la casilla 53 de cada RUT del kit, desde la verdad del
    generador, en una celda («05, 07, 14»), con estado verificado, o ausente si el RUT no trae la casilla. No sobrescribe una
    hoja con datos. Devuelve cuántos RUT se escribieron."""
    from openpyxl import load_workbook

    libro = libro or os.path.join(kit, "3_hoja_de_captura.xlsx")
    with open(os.path.join(kit, "4_verdad_y_manifiesto", "verdad_kit.json"), encoding="utf-8") as f:
        verdad = json.load(f)
    wb = load_workbook(libro)
    if HOJA_CASILLA_53 in wb.sheetnames:
        if oe4.leer_hoja(wb, HOJA_CASILLA_53):
            raise ValueError(f"La hoja {HOJA_CASILLA_53} ya tiene datos: no se sobrescribe.")
        hoja = wb[HOJA_CASILLA_53]
    else:
        hoja = wb.create_sheet(HOJA_CASILLA_53)
        hoja.append(["doc_id", "codigos", "estado"])
    n = 0
    for fila in sorted(_manifiesto(kit), key=lambda f: f["archivo"]):
        doc_id = os.path.splitext(os.path.basename(fila["archivo"]))[0]
        if TIPO_DEL_ARCHIVO[doc_id.rsplit("_", 1)[1]] != "rut":
            continue
        codigos = sorted({str(c).zfill(2) for c in verdad[fila["codigo"]].get("responsabilidades") or []})
        hoja.append([doc_id, ", ".join(codigos) or None, "verificado" if codigos else "ausente"])
        n += 1
    wb.save(libro)
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kit", help="carpeta del kit (la que armó armar_kit_medicion.py)")
    ap.add_argument("--libro", help="libro a llenar (por omisión, KIT/3_hoja_de_captura.xlsx)")
    ap.add_argument("--pdfs", help="carpeta donde copiar los PDF como <doc_id>.pdf, para evaluar_oe4.py extraer")
    ap.add_argument("--casilla-53", action="store_true",
                    help="solo agrega la hoja Responsabilidades_verificadas a un libro ya lleno")
    args = ap.parse_args(argv)
    if args.casilla_53:
        print(f"RUT con la casilla 53 escrita: {llenar_casilla_53(args.kit, args.libro)}")
        return 0
    r = llenar(args.kit, args.libro, args.pdfs)
    print(f"Documentos: {r['documentos']} | campos verificados: {r['campos_verificados']} | ausentes: {r['campos_ausentes']} | "
          f"personas: {r['personas']} | filas de digitación manual por transcribir: {r['filas_digitacion']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
