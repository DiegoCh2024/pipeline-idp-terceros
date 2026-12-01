# -*- coding: utf-8 -*-
"""
Conciliación de los kits y carga de los gemelos de cada par (revisión de la asesora, R02; comentarios 81 y 82).

En la medición del 16 de noviembre se usaron los documentos del kit 3102 con la hoja de apuntes y el orden del kit 3104, y la vía
manual se hizo siempre sobre el gemelo «a» (LEEME de resultados/medicion_2026-11-16). Este script:
  1. Concilia, por el NIT, los 40 formularios manuales guardados en el ambiente de calidad con los documentos del kit 3102 (la hoja de
     apuntes no trae NIT: se une al kit por el par) y dice cuántos concilian, de qué gemelo son y si el estrato de cada par es el
     mismo en la hoja y en el kit.
  2. Compara la carga de los dos gemelos de cada par en los documentos procesados (kit 3102): documentos, campos con valor en la
     verdad, personas relacionadas y caracteres de texto de los PDF. Informa, por estrato, la mediana y el rango de la diferencia
     (gemelo manual menos gemelo asistido) y cuántos pares tienen la misma carga. Describe, sin prueba, si la diferencia de carga
     acompaña a la diferencia de tiempo (con la captura de la medición, si se da).
  3. Informa las personas relacionadas reales por estrato en el kit 3102.
Solo agregados por estrato: ningún NIT ni código de par.

Uso:
    python scripts/evaluacion/conciliacion_y_carga.py --apuntes HOJA_DE_APUNTES.xlsx [--captura CAPTURA.xlsx]
        [--salida resultados/medicion_2026-11-16/conciliacion_y_carga]   (escribe .md y .json)
"""
import argparse
import importlib.util
import io
import json
import os
import re
import sys
from collections import defaultdict
from statistics import median

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
KIT = os.path.join(RAIZ, "sinteticos_kit_medicion_2026-11-08")
FORMULARIOS = os.path.join(RAIZ, "sinteticos_formularios_calidad")
MEDIDAS = ("documentos", "campos", "personas", "caracteres")
NOMBRES = {"documentos": "Documentos", "campos": "Campos con valor", "personas": "Personas relacionadas",
           "caracteres": "Caracteres de texto"}
VIA_GEMELO_USADO = {"MANUAL": "a", "ASISTIDA": "b"}


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(AQUI, archivo))
    m = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = m
    spec.loader.exec_module(m)
    return m


def parsear_observacion(texto):
    m = re.search(r"(PAR-\d+)\s+(E\d)\s+gemelo\s+([ab])\b", str(texto or ""))
    return (m.group(1), m.group(2), m.group(3)) if m else None


def diferencias_por_estrato(pares):
    """pares: (estrato, carga del gemelo manual, carga del asistido). Mediana, rango y pares con la misma carga."""
    por = defaultdict(list)
    for estrato, manual, asistido in pares:
        por[estrato].append(manual - asistido)
    return {e: {"pares": len(d), "mediana": median(d), "minimo": min(d), "maximo": max(d), "iguales": sum(1 for x in d if x == 0)}
            for e, d in sorted(por.items())}


def _rangos(valores):
    orden = sorted(range(len(valores)), key=lambda i: valores[i])
    rangos = [0.0] * len(valores)
    i = 0
    while i < len(orden):
        j = i
        while j + 1 < len(orden) and valores[orden[j + 1]] == valores[orden[i]]:
            j += 1
        for k in range(i, j + 1):
            rangos[orden[k]] = (i + j) / 2 + 1
        i = j + 1
    return rangos


def spearman(x, y):
    """Correlación de Spearman, descriptiva (sin valor p). None si alguna variable no varía."""
    rx, ry = _rangos(x), _rangos(y)
    n = len(x)
    mx, my = sum(rx) / n, sum(ry) / n
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5
    sy = sum((b - my) ** 2 for b in ry) ** 0.5
    if sx == 0 or sy == 0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / (sx * sy)


def tiempo_por_signo_de_carga(dif_carga, dif_tiempo):
    grupos = {"manual_con_mas_carga": [], "igual_carga": [], "manual_con_menos_carga": []}
    for c, t in zip(dif_carga, dif_tiempo):
        grupos["manual_con_mas_carga" if c > 0 else "igual_carga" if c == 0 else "manual_con_menos_carga"].append(t)
    return {k: {"pares": len(v), "mediana_diferencia_de_tiempo": median(v) if v else None} for k, v in grupos.items()}


# ------------------------------------------------------------------------------------------------------------ datos
def _kit(kit):
    edm = _cargar("edm_r02", "evaluar_digitacion_medicion.py")
    datos = edm.oe4.cargar_verificacion(os.path.join(kit, "3_hoja_de_captura.xlsx"))
    terceros = {}
    for d in datos["Documentos"]:
        codigo = d["doc_id"].split("_")[0]
        par = parsear_observacion(d.get("observaciones"))
        t = terceros.setdefault(codigo, {"par": None, "estrato": None, "gemelo": None, "tipo_persona": d.get("tipo_persona"),
                                         "docs": [], "campos": 0, "personas": set(), "caracteres": 0})
        if par:
            t["par"], t["estrato"], t["gemelo"] = par
        t["docs"].append(d["doc_id"])
    for f in datos["Campos_verificados"]:
        if f.get("campo") and edm.oe4.normalizar(f["campo"], f["valor_verificado"]) is not None:
            terceros[f["doc_id"].split("_")[0]]["campos"] += 1
    for p in datos["Personas_verificadas"]:
        if p.get("numero_identificacion") is not None:
            terceros[p["doc_id"].split("_")[0]]["personas"].add(edm.oe4.normalizar("nit", p["numero_identificacion"]))
    for codigo, t in terceros.items():
        for doc in t["docs"]:
            texto = edm._leer_pdf(os.path.join(kit, "6_pdfs_por_doc_id", doc + ".pdf"))
            t["caracteres"] += len(re.sub(r"\s+", "", texto))
        t["documentos"] = len(t["docs"])
        t["personas"] = len(t["personas"])
    return edm, datos, terceros


def _hoja(apuntes):
    from openpyxl import load_workbook
    wb = load_workbook(apuntes, read_only=True, data_only=True)
    filas = []
    for s in [n for n in wb.sheetnames if re.fullmatch(r"S\d{2}", n)]:
        for f in list(wb[s].iter_rows(values_only=True))[4:]:
            if f and f[0] and f[1]:
                filas.append({"sesion": s, "par": str(f[1]), "estrato": str(f[2]), "via": str(f[3]).upper(), "gemelo": str(f[4])})
    return filas


def _diferencias_de_tiempo(captura):
    """{par: diferencia manual menos asistida} de los pares del análisis (sin los excluidos)."""
    st = _cargar("st_r02", "sensibilidad_tiempos.py")
    from openpyxl import load_workbook
    wb = load_workbook(captura, data_only=True)
    preparado = st.pt.preparar(st.pt.normalizar_filas(st.oe4.leer_hoja(wb, "Tiempos_detalle")))
    return {t.rsplit("-", 1)[0]: m - a for t, (m, a, _, _) in st.at.parear(preparado["tiempos"]).items()}


def calcular(apuntes, captura=None, kit=KIT, formularios=FORMULARIOS):
    import glob
    edm, datos, terceros = _kit(kit)
    hoja = _hoja(apuntes)
    textos = [(r, edm._leer_pdf(r)) for r in sorted(glob.glob(os.path.join(formularios, "*.pdf")))]
    codigos = edm.emparejar(textos, datos)
    emparejados = [terceros[c] for c in codigos.values()]
    estrato_kit = {t["par"]: t["estrato"] for t in terceros.values()}
    pares_hoja = {f["par"]: f["estrato"] for f in hoja}
    manual_hoja = {f["par"] for f in hoja if f["via"] == "MANUAL"}
    conciliacion = {
        "formularios": len(textos), "formularios_emparejados_por_nit": len(codigos),
        "formularios_de_gemelo_a": sum(1 for t in emparejados if t["gemelo"] == "a"),
        "pares_de_los_formularios_en_la_hoja": len({t["par"] for t in emparejados} & manual_hoja),
        "filas_de_la_hoja": len(hoja), "pares_en_la_hoja": len(pares_hoja),
        "pares_con_el_mismo_estrato_en_la_hoja_y_el_kit": sum(1 for p, e in pares_hoja.items() if estrato_kit.get(p) == e),
        "filas_con_el_gemelo_asignado_igual_al_usado": sum(1 for f in hoja if VIA_GEMELO_USADO.get(f["via"]) == f["gemelo"]),
    }
    por_par = defaultdict(dict)
    for t in terceros.values():
        if t["par"]:
            por_par[t["par"]][t["gemelo"]] = t
    carga = {}
    for medida in MEDIDAS:
        carga[medida] = diferencias_por_estrato(
            [(p["a"]["estrato"], p["a"][medida], p["b"][medida]) for p in por_par.values() if "a" in p and "b" in p])
    misma_carga = sum(1 for p in por_par.values() if "a" in p and "b" in p
                      and all(p["a"][m] == p["b"][m] for m in ("documentos", "campos", "personas")))
    asociacion = None
    if captura:
        dt = _diferencias_de_tiempo(captura)
        comunes = [par for par in sorted(dt) if par in por_par]
        asociacion = {"pares": len(comunes)}
        for medida in ("campos", "personas", "caracteres"):
            dc = [por_par[p]["a"][medida] - por_par[p]["b"][medida] for p in comunes]
            tt = [dt[p] for p in comunes]
            asociacion[medida] = {"spearman": spearman(dc, tt), "por_signo": tiempo_por_signo_de_carga(dc, tt)}
    for medida in MEDIDAS:
        for e, v in carga[medida].items():
            v["mediana_del_asistido"] = median(p["b"][medida] for p in por_par.values() if "b" in p and p["b"]["estrato"] == e)
    personas = defaultdict(list)
    for t in terceros.values():
        personas[t["estrato"]].append(t["personas"])
    return {"conciliacion": conciliacion, "carga": carga, "pares_con_la_misma_carga_sin_caracteres": misma_carga,
            "pares": len(por_par), "asociacion_con_el_tiempo": asociacion,
            "personas_por_estrato": {e: {"terceros": len(v), "minimo": min(v), "mediana": median(v), "maximo": max(v)}
                                     for e, v in sorted(personas.items())}}


# ------------------------------------------------------------------------------------------------------------ informe
def _n(x):
    if x is None:
        return "—"
    return (f"{x:.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)).replace(".", ",")


def informe_md(r):
    c = r["conciliacion"]
    t = ["# Conciliación de los kits y carga de los gemelos (R02)", "",
         "Documentos del kit 3102 (datos sintéticos), hoja de apuntes de la sesión y formularios manuales guardados en el ambiente de "
         "calidad. Solo agregados por estrato.", "",
         "## 1. Conciliación", "",
         f"- Formularios de la vía manual: {c['formularios']}; emparejados por el NIT con documentos del kit 3102: "
         f"{c['formularios_emparejados_por_nit']}; de ellos, del gemelo «a»: {c['formularios_de_gemelo_a']}.",
         f"- Pares de esos formularios que la hoja de apuntes tiene en la vía manual: {c['pares_de_los_formularios_en_la_hoja']}. La "
         "hoja no trae NIT: se une al kit por el par.",
         f"- Pares en la hoja: {c['pares_en_la_hoja']} ({c['filas_de_la_hoja']} filas); con el mismo estrato en la hoja y en el kit "
         f"3102: {c['pares_con_el_mismo_estrato_en_la_hoja_y_el_kit']}.",
         f"- Filas de la hoja cuyo gemelo asignado es el que se usó (manual en el «a», asistida en el «b»): "
         f"{c['filas_con_el_gemelo_asignado_igual_al_usado']} de {c['filas_de_la_hoja']}.", "",
         "## 2. Carga de los gemelos (gemelo manual menos gemelo asistido)", "",
         f"Pares: {r['pares']}. Pares con la misma carga en documentos, campos y personas: "
         f"{r['pares_con_la_misma_carga_sin_caracteres']}.", "",
         "| Medida | Estrato | Pares | Mediana de la carga del asistido | Mediana de la diferencia | Mínimo | Máximo | "
         "Pares con la misma carga |", "|---|---|---|---|---|---|---|---|"]
    for medida in MEDIDAS:
        for e, v in r["carga"][medida].items():
            t.append(f"| {NOMBRES[medida]} | {e} | {v['pares']} | {_n(v['mediana_del_asistido'])} | {_n(v['mediana'])} | "
                     f"{_n(v['minimo'])} | {_n(v['maximo'])} | {v['iguales']} |")
    a = r["asociacion_con_el_tiempo"]
    if a:
        t += ["", f"Diferencia de carga y diferencia de tiempo (descriptivo, sin prueba; {a['pares']} pares del análisis de tiempos):",
              "", "| Medida | Spearman | Manual con más carga: pares (mediana del ahorro) | Igual carga | Manual con menos carga |",
              "|---|---|---|---|---|"]
        for medida in ("campos", "personas", "caracteres"):
            s = a[medida]["por_signo"]
            celdas = [f"{s[k]['pares']} ({_n(s[k]['mediana_diferencia_de_tiempo'])} min)" if s[k]["pares"] else "0"
                      for k in ("manual_con_mas_carga", "igual_carga", "manual_con_menos_carga")]
            t.append(f"| {NOMBRES[medida]} | {_n(a[medida]['spearman'])} | " + " | ".join(celdas) + " |")
        t.append("")
        t.append("El ahorro es la diferencia de tiempo del par, manual menos asistida.")
    t += ["", "## 3. Personas relacionadas reales por estrato (kit 3102)", "",
          "| Estrato | Terceros | Mínimo | Mediana | Máximo |", "|---|---|---|---|---|"]
    for e, v in r["personas_por_estrato"].items():
        t.append(f"| {e} | {v['terceros']} | {v['minimo']} | {_n(v['mediana'])} | {v['maximo']} |")
    t += ["", "Personas: números de identificación distintos en el RUT y en el certificado de cámara de cada tercero.", ""]
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apuntes", required=True)
    ap.add_argument("--captura", default=None)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "medicion_2026-11-16", "conciliacion_y_carga"))
    args = ap.parse_args(argv)
    r = calcular(args.apuntes, args.captura)
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    print(informe_md(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
