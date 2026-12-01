# -*- coding: utf-8 -*-
"""
Clasificación del tipo de documento sobre el conjunto de prueba (Tabla G2 de la tesis).

El prototipo no tiene un clasificador aparte: en la operación el tipo lo da la casilla en que se carga el documento, y cada
extractor valida que el documento sea del tipo que espera. La clasificación se evalúa como una cascada de esas validaciones, en
un orden fijado antes de ver los documentos: primero la del RUT, luego la de la cámara de comercio y al final la de la
certificación bancaria; la primera que acepta el documento le da la clase, y si ninguna lo acepta, la clase es «otro».

Un extractor acepta el documento si su estado es OK, OK_OCR, OCR_BAJA_CONFIANZA (reconoció el tipo pero leyó con poca confianza)
o RECHAZADO (reconoció el tipo y lo rechazó por vigencia). No lo acepta con DOCUMENTO_NO_VALIDO, PAIS_NO_SOPORTADO, ERROR,
BLOQUEADO (protegido con clave) ni PENDIENTE_OCR (no pudo leerlo).

Informa la matriz de confusión, Precision, Recall y F1 por clase y el F1 macro con su intervalo bootstrap sobre los documentos,
en el total y por fuente (PDF con texto o escaneado). El criterio fijado de antemano es un F1 macro de 0,90 o más en PDF con
texto. El informe no trae ningún valor ni código de documento.

Entrada: la plantilla de verificación (hoja Documentos: doc_id, tipo_documento y fuente; hoja Parametros: fecha_referencia), la
carpeta con los PDF como <doc_id>.pdf y, opcional, una carpeta con documentos que no son de ninguno de los tres tipos.

Uso:
    python scripts/evaluacion/evaluar_clasificacion.py verificacion.xlsx carpeta_pdfs [--otros CARPETA]
        [--salida resultados/oe4_clasificacion.md] [--sin-congelamiento]
"""
import argparse
import importlib.util
import io
import json
import os
import sys
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


oe4 = _cargar("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
est = _cargar("estadistica", os.path.join(AQUI, "estadistica.py"))
verificar_congelamiento = _cargar("verificar_congelamiento", os.path.join(AQUI, "verificar_congelamiento.py"))

CLASES = ("rut", "camara_comercio", "certificacion_bancaria", "otro")
NOMBRES = {"rut": "RUT", "camara_comercio": "Certificado de cámara", "certificacion_bancaria": "Certificación bancaria",
           "otro": "Otro"}
ACEPTA = {"OK", "OK_OCR", "OCR_BAJA_CONFIANZA", "RECHAZADO"}
UMBRAL_F1 = oe4.UMBRAL_F1_PROPUESTA
REMUESTREOS = 2000
SEMILLA = 2026


def _extractores():
    from idp_terceros.camara_comercio import extraer_camara_comercio
    from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria
    from idp_terceros.rut import extraer_rut
    return (("rut", extraer_rut), ("camara_comercio", extraer_camara_comercio),
            ("certificacion_bancaria", extraer_certificacion_bancaria))


def clasificar(ruta_pdf, fecha_referencia):
    """Clase que la cascada de validaciones le da al documento."""
    for clase, extraer in _extractores():
        try:
            estado = extraer(ruta_pdf, fecha_referencia=fecha_referencia).get("estado")
        except Exception:                      # un extractor que falla no acepta el documento
            estado = "ERROR"
        if estado in ACEPTA:
            return clase
    return "otro"


def _metricas(pares):
    """pares: [(real, predicha)]. Por clase y F1 macro (sobre las clases que tienen documentos reales)."""
    por_clase = {}
    for c in CLASES:
        tp = sum(1 for r, p in pares if r == c and p == c)
        fp = sum(1 for r, p in pares if r != c and p == c)
        fn = sum(1 for r, p in pares if r == c and p != c)
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        f1 = (2 * precision * recall / (precision + recall)) if precision and recall else (0.0 if (tp + fn) else None)
        por_clase[c] = {"documentos": tp + fn, "precision": precision, "recall": recall, "f1": f1}
    presentes = [v["f1"] for v in por_clase.values() if v["documentos"]]
    return por_clase, (sum(presentes) / len(presentes) if presentes else None)


def evaluar(verificacion, carpeta_pdfs, carpeta_otros=None, remuestreos=REMUESTREOS, semilla=SEMILLA):
    datos = oe4.cargar_verificacion(verificacion)
    fecha = oe4.fecha_referencia_de(datos)
    documentos = []
    for d in datos["Documentos"]:
        ruta = os.path.join(carpeta_pdfs, f"{d['doc_id']}.pdf")
        if os.path.exists(ruta):
            documentos.append((d["tipo_documento"], d.get("fuente") or "nativo", ruta))
    if carpeta_otros:
        for nombre in sorted(os.listdir(carpeta_otros)):
            if nombre.lower().endswith(".pdf"):
                documentos.append(("otro", "nativo", os.path.join(carpeta_otros, nombre)))
    pares = [(real, clasificar(ruta, fecha), fuente) for real, fuente, ruta in documentos]
    matriz = {r: {p: 0 for p in CLASES} for r in CLASES}
    for real, pred, _ in pares:
        matriz[real][pred] += 1
    por_clase, macro = _metricas([(r, p) for r, p, _ in pares])
    ic = est.bootstrap([(r, p) for r, p, _ in pares], lambda m: _metricas(m)[1], remuestreos, semilla)
    por_fuente = {}
    for fuente in sorted({f for _, _, f in pares}):
        sub = [(r, p) for r, p, f in pares if f == fuente]
        _, m = _metricas(sub)
        por_fuente[fuente] = {"documentos": len(sub), "f1_macro": m,
                              "f1_macro_ic": est.bootstrap(sub, lambda x: _metricas(x)[1], remuestreos, semilla)}
    principal = por_fuente.get("nativo", {}).get("f1_macro")
    return {"documentos": len(pares), "matriz": matriz, "por_clase": por_clase, "f1_macro": macro, "f1_macro_ic": ic,
            "por_fuente": por_fuente, "umbral_f1": UMBRAL_F1,
            "cumple_en_pdf_con_texto": (principal >= UMBRAL_F1) if principal is not None else None,
            "fecha_referencia": fecha.isoformat() if fecha else None}


def _p(x, dec=3):
    return "—" if x is None else f"{x:.{dec}f}".replace(".", ",")


def informe_md(r, valido=True):
    s = ["# Clasificación del tipo de documento (Tabla G2)", ""]
    if not valido:
        s += ["**Ensayo: no es una evaluación válida.** Se corrió sin exigir el código congelado.", ""]
    s += ["Cascada de las validaciones de tipo de los extractores del prototipo congelado (RUT, luego cámara de comercio, luego "
          "certificación bancaria; si ninguna acepta, «otro»), fijada antes de ver los documentos.", "",
          f"- Documentos: {r['documentos']}.",
          f"- F1 macro: {_p(r['f1_macro'])}, intervalo bootstrap del 95 % de {_p(r['f1_macro_ic'][0])} a {_p(r['f1_macro_ic'][1])}.",
          f"- Criterio fijado de antemano: F1 macro de {_p(r['umbral_f1'], 2)} o más en PDF con texto: "
          + {True: "cumple.", False: "no cumple.", None: "sin documentos en PDF con texto."}[r["cumple_en_pdf_con_texto"]], ""]
    s += ["## Por clase", "", "| Clase | Documentos | Precision | Recall | F1 |", "|---|---|---|---|---|"]
    for c in CLASES:
        v = r["por_clase"][c]
        s.append(f"| {NOMBRES[c]} | {v['documentos']} | {_p(v['precision'])} | {_p(v['recall'])} | {_p(v['f1'])} |")
    s += ["", "## Matriz de confusión", "", "| Real \\ Predicha | " + " | ".join(NOMBRES[c] for c in CLASES) + " |",
          "|---|" + "---|" * len(CLASES)]
    for real in CLASES:
        s.append(f"| {NOMBRES[real]} | " + " | ".join(str(r["matriz"][real][p]) for p in CLASES) + " |")
    s += ["", "## Por fuente", "", "| Fuente | Documentos | F1 macro (IC del 95 %) |", "|---|---|---|"]
    for fuente, v in r["por_fuente"].items():
        nombre = {"nativo": "PDF con texto", "escaneado": "PDF escaneado"}.get(fuente, fuente)
        s.append(f"| {nombre} | {v['documentos']} | {_p(v['f1_macro'])} ({_p(v['f1_macro_ic'][0])} a {_p(v['f1_macro_ic'][1])}) |")
    s += ["", "El F1 macro promedia las clases que tienen documentos reales. Este informe no trae valores ni códigos de documento."]
    return "\n".join(s) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verificacion")
    ap.add_argument("carpeta_pdfs")
    ap.add_argument("--otros", default=None)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "oe4_clasificacion.md"))
    ap.add_argument("--sin-congelamiento", action="store_true")
    ap.add_argument("--remuestreos", type=int, default=REMUESTREOS)
    args = ap.parse_args(argv)
    valido = not args.sin_congelamiento
    if valido:
        verificar_congelamiento.exigir()
    r = evaluar(args.verificacion, args.carpeta_pdfs, args.otros, args.remuestreos)
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(informe_md(r, valido))
    with io.open(os.path.splitext(args.salida)[0] + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(r, valido=valido), f, ensure_ascii=False, indent=1)
    print(f"Informe escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
