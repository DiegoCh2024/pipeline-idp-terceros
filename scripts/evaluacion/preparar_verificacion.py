# -*- coding: utf-8 -*-
"""
Prepara la plantilla de verificación (la verdad de referencia) a partir del inventario: una fila por documento y, por cada
documento, una fila por campo crítico de su tipo con estado «pendiente». Quien etiqueta solo transcribe el valor del documento
(o marca el campo como ausente) y no tiene que armar la estructura a mano, que es donde se cuelan los errores de forma.

Reglas del etiquetado (docs/protocolo-evaluacion.md):
  - el valor se lee del documento, nunca de lo que extrae el prototipo;
  - en los documentos sustituidos, la verdad de un campo que identifica es el valor sintético que quedó en el documento;
  - el archivo resultante contiene la verdad de referencia: se guarda fuera del repositorio y no se publica.

Uso:
    python scripts/evaluacion/preparar_verificacion.py verificacion.xlsx --conjunto reservado --fecha-referencia 2026-10-12
        [--inventario docs/inventario.yaml]
No sobrescribe un archivo que ya existe: el trabajo de etiquetado no se pierde por un comando repetido.
"""
import argparse
import importlib.util
import io
import os
import sys

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


oe4 = _cargar("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))

TIPO_DEL_INVENTARIO = {"rut": "rut", "cc": "camara_comercio", "cb": "certificacion_bancaria"}
ESTADOS = "pendiente,verificado,ausente"
HOJA_CASILLA_53 = "Responsabilidades_verificadas"


def documentos_del_inventario(inventario, conjunto):
    docs = [d for d in (inventario.get("documentos") or []) if d.get("conjunto") == conjunto]
    return sorted(docs, key=lambda d: str(d["id"]))


def preparar(inventario, ruta_salida, conjunto="reservado", fecha_referencia=None):
    """Crea el libro y devuelve (documentos, campos) preparados."""
    from openpyxl import load_workbook
    from openpyxl.worksheet.datavalidation import DataValidation

    if os.path.exists(ruta_salida):
        raise FileExistsError(f"{ruta_salida} ya existe: no se sobrescribe para no perder el etiquetado.")
    docs = documentos_del_inventario(inventario, conjunto)
    if not docs:
        raise ValueError(f"El inventario no tiene documentos del conjunto {conjunto!r}.")
    oe4.crear_plantilla(ruta_salida)
    wb = load_workbook(ruta_salida)
    campos = 0
    for d in docs:
        tipo = TIPO_DEL_INVENTARIO[d["tipo"]]
        wb["Documentos"].append([d["id"], tipo, d["tipo_persona"], d["formato"], ""])
        for campo in oe4.CAMPOS_CRITICOS[tipo]:
            wb["Campos_verificados"].append([d["id"], campo, None, "pendiente"])
            campos += 1
    validacion = DataValidation(type="list", formula1=f'"{ESTADOS}"', allow_blank=False)
    wb["Campos_verificados"].add_data_validation(validacion)
    validacion.add(f"D2:D{campos + 1}")
    # Casilla 53 del RUT: una fila por RUT con todos sus códigos en una celda (por ejemplo «05, 07, 14»); el orden no importa.
    # «ausente» cuando el documento no trae la casilla (vacía o en una hoja que no llegó).
    ws = wb.create_sheet(HOJA_CASILLA_53)
    ws.append(["doc_id", "codigos", "estado"])
    ruts = [d for d in docs if TIPO_DEL_INVENTARIO[d["tipo"]] == "rut"]
    for d in ruts:
        ws.append([d["id"], None, "pendiente"])
    if ruts:
        v53 = DataValidation(type="list", formula1=f'"{ESTADOS}"', allow_blank=False)
        ws.add_data_validation(v53)
        v53.add(f"C2:C{len(ruts) + 1}")
    wb["Instrucciones"].append([f"10. {HOJA_CASILLA_53}: los códigos de la casilla 53 de cada RUT, en una celda y separados por "
                                "comas («05, 07, 14»), leídos del documento; estado verificado, o ausente si el RUT no trae la "
                                "casilla."])
    if fecha_referencia:
        for fila in wb["Parametros"].iter_rows(min_row=2):
            if fila[0].value == "fecha_referencia":
                fila[1].value = fecha_referencia
    wb.save(ruta_salida)
    return len(docs), campos


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("salida")
    parser.add_argument("--inventario", default=os.path.join(RAIZ, "docs", "inventario.yaml"))
    parser.add_argument("--conjunto", default="reservado", choices=("reservado", "desarrollo"))
    parser.add_argument("--fecha-referencia", default=None, help="AAAA-MM-DD, la fecha de carga de los documentos")
    args = parser.parse_args(argv)
    with io.open(args.inventario, encoding="utf-8") as f:
        inventario = yaml.safe_load(f)
    try:
        documentos, campos = preparar(inventario, args.salida, args.conjunto, args.fecha_referencia)
    except (FileExistsError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 1
    print(f"Plantilla creada en {args.salida}: {documentos} documentos y {campos} campos por transcribir. "
          "Guárdela fuera del repositorio: contiene la verdad de referencia.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
