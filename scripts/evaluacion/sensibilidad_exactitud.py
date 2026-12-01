# -*- coding: utf-8 -*-
"""
Sensibilidades y denominadores de la exactitud de la vía manual (revisión de la asesora, R08; comentarios 68, 80, 95 y 97).

La comparación registrada (docs/medicion-2026-11-16-exactitud.md; evaluar_digitacion_medicion.py, salida exactitud_digitacion.md)
no cambia: este informe la repite y agrega, con el mismo código,
  (a) la regla original de la ciudad, sin el ajuste de Bogotá que se hizo después de ver los resultados;
  (b) la comparación con el par excluido del análisis de tiempos (40 trámites en lugar de 39);
  (c) la concordancia por sesión, S01 a S04, descriptiva;
  (d) los denominadores del kit y de la comparación, por tipo de documento: documentos, campos que aplican, ausentes por
      construcción (la verdad del documento no trae el campo), excluidos por regla (fecha del RUT que la plataforma no admitía)
      y comparados.
Solo agregados.

Uso:
    python scripts/evaluacion/sensibilidad_exactitud.py [--apuntes HOJA_DE_APUNTES.xlsx]
        [--salida resultados/medicion_2026-11-16/sensibilidad_exactitud]   (escribe .md y .json)
"""
import argparse
import importlib.util
import io
import json
import os
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
KIT = os.path.join(RAIZ, "sinteticos_kit_medicion_2026-11-08")
JSON_PROTOTIPO = os.path.join(KIT, "8_json_prototipo_v1")
FORMULARIOS = os.path.join(RAIZ, "sinteticos_formularios_calidad")
APUNTES = os.path.join(RAIZ, "sinteticos_kit_medicion_2026-11-15_4gestores", "7_hoja_de_apuntes.xlsx")
AJUSTES = os.path.join(RAIZ, "docs", "medicion-2026-11-16-ajustes.yaml")
FECHA_SESION = "2026-11-16"
ESTADOS = ("ausente_por_construccion", "excluido_por_regla", "comparado")
NOMBRE_DOC = {"RUT": "RUT", "CAMARA": "Certificado de cámara", "BANCO": "Certificación bancaria"}
TIPO_KIT = {"rut": "RUT", "camara_comercio": "CAMARA", "certificacion_bancaria": "BANCO"}


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(AQUI, archivo))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def estado_del_campo(verdad_normalizada, es_fecha_del_rut, fecha_admitida):
    """Estado de un campo que aplica a un documento, con las reglas de la comparación registrada."""
    if verdad_normalizada is None:
        return "ausente_por_construccion"
    if es_fecha_del_rut and not fecha_admitida:
        return "excluido_por_regla"
    return "comparado"


def contar_denominadores(registros, grupos):
    """registros: (grupo, documento, doc_id, estado). {documento: {documentos, campos_que_aplican, <estado>: n}}."""
    t = {}
    for grupo, documento, doc_id, estado in registros:
        if grupo not in grupos:
            continue
        x = t.setdefault(documento, dict({"documentos": set(), "campos_que_aplican": 0}, **{e: 0 for e in ESTADOS}))
        x["documentos"].add(doc_id)
        x["campos_que_aplican"] += 1
        x[estado] += 1
    return {d: dict(v, documentos=len(v["documentos"])) for d, v in t.items()}


def _comparar(apuntes, regla_original_de_la_ciudad=False):
    edm = _cargar("edm_r08" + ("_original" if regla_original_de_la_ciudad else ""), "evaluar_digitacion_medicion.py")
    if regla_original_de_la_ciudad:
        edm.ciudad_por_componente = lambda etiqueta, ciudades: etiqueta     # sin el ajuste de Bogotá
    return edm, edm.comparar(FORMULARIOS, KIT, apuntes, JSON_PROTOTIPO, FECHA_SESION, AJUSTES)


def _registros(edm):
    ov = _cargar("ov_r08", "origen_vacios.py")
    ctx = ov.Contexto(kit=KIT, formularios=FORMULARIOS)
    oe4 = edm.oe4
    for x in ctx.formularios:
        for tipo, campos in edm.CAMPOS.items():
            documento = edm.SUFIJO_DOC[tipo]
            doc_id = f"{x['codigo']}_{documento}"
            if doc_id not in ctx.documentos:
                continue
            for campo in campos:
                verdad = ctx.gold.get((doc_id, campo))
                es_fecha_rut = campo == "fecha_generacion_documento"
                admitida = edm.rut_admitido(verdad, FECHA_SESION) if es_fecha_rut and verdad else True
                yield x["grupo"], documento, doc_id, estado_del_campo(oe4.normalizar(campo, verdad), es_fecha_rut, admitida)


def _kit(edm):
    datos = edm.oe4.cargar_verificacion(os.path.join(KIT, "3_hoja_de_captura.xlsx"))
    docs = Counter(TIPO_KIT[d["tipo_documento"]] for d in datos["Documentos"])
    campos = Counter(f["doc_id"].split("_")[1] for f in datos["Campos_verificados"]
                     if f.get("campo") and edm.oe4.normalizar(f["campo"], f["valor_verificado"]) is not None)
    return {d: {"documentos": docs[d], "campos_con_valor": campos[d]} for d in ("RUT", "CAMARA", "BANCO")}


def calcular(apuntes=APUNTES):
    edm, r = _comparar(apuntes)
    _, r_original = _comparar(apuntes, regla_original_de_la_ciudad=True)
    principal = [x for x in r["filas"] if x["grupo"] == "principal"]
    registros = list(_registros(edm))
    return {
        "registrada": edm._resumen(principal),
        "regla_original_de_la_ciudad": edm._resumen([x for x in r_original["filas"] if x["grupo"] == "principal"]),
        "con_el_par_excluido": edm._resumen(r["filas"]),
        "excluido_solo": edm._resumen([x for x in r["filas"] if x["grupo"] == "excluido"]),
        "por_sesion": {s: edm._resumen([x for x in principal if x["sesion"] == s]) for s in sorted({x["sesion"] for x in principal})},
        "tramites": {"principal": r["lectura"].get("principal", 0), "excluido": r["lectura"].get("excluido", 0)},
        "denominadores_kit": _kit(edm),
        "denominadores_comparacion": contar_denominadores(registros, ("principal",)),
        "denominadores_con_el_excluido": contar_denominadores(registros, ("principal", "excluido")),
    }


def _p(x):
    return "—" if x is None else f"{x:.3f}".replace(".", ",")


def _fila_resumen(nombre, s):
    lo, hi = s["exactitud_ic"]
    return (f"| {nombre} | {s['campos']} | {s['correctos']} | {s['omisiones']} | {s['distintos']} | {_p(s['exactitud'])} "
            f"({_p(lo)} a {_p(hi)}) | {s['prototipo_correctos']} |")


def informe_md(r):
    enc = ["| Comparación | Campos | Correctos | Vacíos | Distintos | Concordancia (IC 95 % de Wilson) | Prototipo correcto |",
           "|---|---|---|---|---|---|---|"]
    t = ["# Sensibilidades y denominadores de la exactitud de la vía manual (R08)", "",
         "Misma comparación registrada (docs/medicion-2026-11-16-exactitud.md), con el mismo código; las variantes no la reemplazan. "
         "Concordancia de lo guardado en el ambiente de calidad con la verdad del kit 3102 (datos sintéticos). Solo agregados.", "",
         "## Sensibilidades", ""] + enc + [
         _fila_resumen(f"Registrada ({r['tramites']['principal']} trámites)", r["registrada"]),
         _fila_resumen("(a) Regla original de la ciudad, sin el ajuste de Bogotá", r["regla_original_de_la_ciudad"]),
         _fila_resumen(f"(b) Con el par excluido ({r['tramites']['principal'] + r['tramites']['excluido']} trámites)",
                       r["con_el_par_excluido"]),
         _fila_resumen("Solo el trámite del par excluido", r["excluido_solo"]),
         "", "El par excluido salió del análisis de tiempos por secciones de la vía manual sin anotar, no por la digitación.", "",
         "## (c) Por sesión (descriptivo; cuatro gestores, sin inferencia entre ellos)", ""] + enc
    for s, v in r["por_sesion"].items():
        t.append(_fila_resumen(s, v))
    t += ["", "## (d) Denominadores", "", "Kit de la medición (lo que evalúa la extracción del prototipo):", "",
          "| Documento | Documentos | Campos con valor en la verdad |", "|---|---|---|"]
    k = r["denominadores_kit"]
    for d in ("RUT", "CAMARA", "BANCO"):
        t.append(f"| {NOMBRE_DOC[d]} | {k[d]['documentos']} | {k[d]['campos_con_valor']} |")
    t.append(f"| **Total** | {sum(v['documentos'] for v in k.values())} | {sum(v['campos_con_valor'] for v in k.values())} |")
    for titulo, clave in (("Comparación con la vía manual (trámites del análisis)", "denominadores_comparacion"),
                          ("Comparación con el par excluido", "denominadores_con_el_excluido")):
        c = r[clave]
        t += ["", f"{titulo}:", "",
              "| Documento | Documentos | Campos que aplican | Ausentes por construcción | Excluidos por regla | Comparados |",
              "|---|---|---|---|---|---|"]
        for d in ("RUT", "CAMARA", "BANCO"):
            if d in c:
                v = c[d]
                t.append(f"| {NOMBRE_DOC[d]} | {v['documentos']} | {v['campos_que_aplican']} | {v['ausente_por_construccion']} | "
                         f"{v['excluido_por_regla']} | {v['comparado']} |")
        tot = {key: sum(v[key] for v in c.values()) for key in ("documentos", "campos_que_aplican") + ESTADOS}
        t.append(f"| **Total** | {tot['documentos']} | {tot['campos_que_aplican']} | {tot['ausente_por_construccion']} | "
                 f"{tot['excluido_por_regla']} | {tot['comparado']} |")
    t += ["", "Campos que aplican: los de la regla para cada tipo de documento. Ausente por construcción: la verdad del documento no "
          "trae el campo. Excluido por regla: la fecha del RUT que la plataforma no admitía (más de 30 días) el día de la sesión.", ""]
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apuntes", default=APUNTES)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "medicion_2026-11-16", "sensibilidad_exactitud"))
    args = ap.parse_args(argv)
    r = calcular(args.apuntes)
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(
        json.dumps(r, ensure_ascii=False, indent=2, default=list))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    print(informe_md(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
