# -*- coding: utf-8 -*-
"""
Rango intercuartil (RIC) de los tiempos de la medición del 16 de noviembre e intervalo de Wilson de la exactitud de lo guardado por
los gestores, para el resumen estructurado y las tablas del borrador 102 (comentarios 2 y 3 del asesor).

  - RIC: primer y tercer cuartil con interpolación lineal, el método por omisión de numpy.percentile, de cada mediana que informa
    la tesis: vía manual y asistida y su diferencia (todos los pares, por estrato y por tipo de persona) y el formulario completo
    de la vía manual.
  - Antes de escribir nada, comprueba que cada mediana reproduce la publicada en sensibilidad.json; si una no la reproduce, se
    detiene sin escribir.
  - Wilson del 95 % para la proporción de campos en que lo guardado por los gestores coincidió con la verdad (Tabla G5).

Solo agregados: ninguna fila por par, por sesión ni por gestor.

Uso:
    python scripts/evaluacion/ric_y_wilson.py CAPTURA.xlsx [--salida resultados/medicion_2026-11-16/ric_y_wilson]
"""
import argparse
import importlib.util
import json
import math
import os
import sys
from statistics import median

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
MEDICION = os.path.join(RAIZ, "resultados", "medicion_2026-11-16")
Z_975 = 1.959963984540054
TIPOS = {"natural": ("E1", "E2"), "juridica": ("E3", "E4")}


def cuartiles(valores):
    """(Q1, Q3) con interpolación lineal entre los valores ordenados (numpy.percentile, método 'linear')."""
    x = sorted(float(v) for v in valores)
    if not x:
        raise ValueError("sin valores")

    def p(q):
        h = (len(x) - 1) * q
        i = math.floor(h)
        return x[i] if i + 1 >= len(x) else x[i] + (h - i) * (x[i + 1] - x[i])

    return p(0.25), p(0.75)


def wilson(aciertos, n, z=Z_975):
    """Intervalo de Wilson (1927) para una proporción."""
    if n <= 0:
        raise ValueError("n debe ser positivo")
    phat = aciertos / n
    centro = (phat + z * z / (2 * n)) / (1 + z * z / n)
    semi = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centro - semi), min(1.0, centro + semi)


def resumir(valores, mediana_publicada=None, tolerancia=1e-9):
    """n, mediana, Q1 y Q3. Si se da la mediana publicada y no se reproduce, ValueError."""
    m = median(valores)
    if mediana_publicada is not None and abs(m - mediana_publicada) > tolerancia:
        raise ValueError(f"La mediana calculada ({m}) no reproduce la publicada ({mediana_publicada})")
    q1, q3 = cuartiles(valores)
    return {"n": len(valores), "mediana": m, "q1": q1, "q3": q3}


def diferencias_por_tipo(diferencias_por_estrato):
    return {tipo: [d for e in estratos for d in diferencias_por_estrato.get(e, [])] for tipo, estratos in TIPOS.items()}


def minutos_por_grupo(secciones, grupo_de, orden):
    """Minutos de cada trámite manual por grupo de secciones, con la misma regla de resumir_piloto._secciones_manual: el total
    suma todas las secciones, una sección en 0:00 no cuenta en su grupo y un grupo con un solo trámite no se publica."""
    por_grupo = {}
    for f in secciones:
        clase = str(f.get("con_soporte_documental") or "").strip().lower().replace("sí", "si")
        if f.get("par") and f.get("segundos") is not None and clase in ("si", "no", "aparte"):
            minutos = float(f["segundos"]) / 60
            total = por_grupo.setdefault("Total del trámite", {})
            total[str(f["par"])] = total.get(str(f["par"]), 0.0) + minutos
            if minutos > 0:
                g = por_grupo.setdefault(grupo_de(f.get("seccion"), clase), {})
                g[str(f["par"])] = g.get(str(f["par"]), 0.0) + minutos
    return {g: list(por_grupo[g].values()) for g in orden if len(por_grupo.get(g, {})) >= 2}


def rango_texto(grupo, ingles=False):
    q1, q3 = f"{grupo['q1']:.2f}", f"{grupo['q3']:.2f}"
    return f"{q1} to {q3}" if ingles else f"{q1} a {q3}".replace(".", ",")


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(AQUI, archivo))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


def _pares_y_composicion(captura):
    """Pares válidos {tramite: (manual, asistida)}, estrato de cada trámite y minutos del formulario completo de cada trámite
    manual, con los mismos filtros de sensibilidad_tiempos.analizar."""
    st = _cargar("sensibilidad_tiempos_ric", "sensibilidad_tiempos.py")
    from openpyxl import load_workbook
    wb = load_workbook(captura, data_only=True)
    detalle = st.oe4.leer_hoja(wb, "Tiempos_detalle")
    secciones = st.oe4.leer_hoja(wb, "Secciones_manual")
    preparado = st.pt.preparar(st.pt.normalizar_filas(detalle))
    if preparado["errores"]:
        raise ValueError("La hoja de captura tiene errores: " + "; ".join(preparado["errores"]))
    tiempos = preparado["tiempos"]
    fuera = {(str(f["par"]), str(f["gestor"])) for f in tiempos if str(f["tramite_id"]) in st.at.excluidos(tiempos)}
    validos = {(str(f["par"]), str(f["gestor"])) for f in tiempos}
    secciones = [s for s in secciones if (str(s.get("par")), str(s.get("codigo_sesion"))) in validos - fuera]
    pares = {t: (m, a) for t, (m, a, _, _) in st.at.parear(tiempos).items()}
    estrato = {f["tramite_id"]: str(f.get("estrato")) for f in tiempos}
    grupos = minutos_por_grupo(secciones, st.rp._grupo, st.rp.ORDEN_DE_GRUPOS)
    return pares, estrato, grupos


def calcular(captura, sensibilidad=None, exactitud=None):
    sensibilidad = sensibilidad or os.path.join(MEDICION, "sensibilidad.json")
    exactitud = exactitud or os.path.join(MEDICION, "exactitud_digitacion.json")
    with open(sensibilidad, encoding="utf-8") as f:
        s = json.load(f)
    with open(exactitud, encoding="utf-8") as f:
        g5 = json.load(f)["g5"]
    pares, estrato, grupos = _pares_y_composicion(captura)

    def grupo(claves, publicado):
        m = [pares[t][0] for t in claves]
        a = [pares[t][1] for t in claves]
        return {"manual": resumir(m, publicado["mediana_manual"]),
                "asistida": resumir(a, publicado["mediana_asistida"]),
                "diferencia": resumir([x - y for x, y in zip(m, a)], publicado["mediana_diferencia"])}

    salida = {"metodo": "Q1 y Q3 con interpolación lineal (numpy.percentile, método 'linear'); minutos",
              "principal": grupo(list(pares), s["principal"]), "por_estrato": {}, "por_tipo_de_persona": {}}
    for e in sorted(s["por_estrato"]):
        claves = [t for t in pares if estrato[t] == e]
        salida["por_estrato"][e] = grupo(claves, s["por_estrato"][e])
        calculadas = sorted(round(pares[t][0] - pares[t][1], 9) for t in claves)
        if calculadas != [round(d, 9) for d in s["diferencias_por_estrato"][e]]:
            raise ValueError(f"Las diferencias del estrato {e} no reproducen las de sensibilidad.json")
    for tipo, estratos in TIPOS.items():
        claves = [t for t in pares if estrato[t] in estratos]
        salida["por_tipo_de_persona"][tipo] = grupo(claves, s["por_tipo_de_persona"][tipo])
    salida["formulario_completo_manual"] = resumir(grupos["Total del trámite"], s["composicion_manual"]["mediana_total_min"])
    publicados = {g["grupo"]: g["mediana_min"] for g in s["secciones_manual"]}
    if set(publicados) != set(grupos):
        raise ValueError("Los grupos de secciones no reproducen los de sensibilidad.json")
    salida["secciones_manual"] = {g: resumir(v, publicados[g]) for g, v in grupos.items()}
    aciertos = g5["ambos_aciertan"] + g5["solo_manual"]
    bajo, alto = wilson(aciertos, g5["pares"])
    salida["exactitud_manual"] = {"aciertos": aciertos, "campos": g5["pares"], "proporcion": aciertos / g5["pares"],
                                  "wilson_95": [bajo, alto]}
    return salida


def _p(x):
    return f"{x:.2f}".replace(".", ",")


def informe_md(r):
    filas = [("Todos los pares", r["principal"])]
    filas += [(f"Estrato {e}", v) for e, v in r["por_estrato"].items()]
    filas += [("Personas naturales (E1 y E2)", r["por_tipo_de_persona"]["natural"]),
              ("Personas jurídicas (E3 y E4)", r["por_tipo_de_persona"]["juridica"])]
    s = ["# Rango intercuartil de los tiempos y Wilson de la exactitud manual", "",
         "Generado por `scripts/evaluacion/ric_y_wilson.py` a partir de la hoja de captura de la medición del 16 de noviembre. "
         "Cada mediana reproduce la de `sensibilidad.json`. " + r["metodo"] + ".", "",
         "| Grupo | Pares | Manual: mediana (Q1 a Q3) | Asistida: mediana (Q1 a Q3) | Diferencia: mediana (Q1 a Q3) |",
         "|---|---|---|---|---|"]
    for nombre, g in filas:
        s.append(f"| {nombre} | {g['diferencia']['n']} | " + " | ".join(
            f"{_p(g[v]['mediana'])} ({rango_texto(g[v])})" for v in ("manual", "asistida", "diferencia")) + " |")
    f = r["formulario_completo_manual"]
    e = r["exactitud_manual"]
    s += ["", "| Grupo de secciones de la vía manual | Trámites | Mediana (Q1 a Q3) |", "|---|---|---|"]
    s += [f"| {g} | {v['n']} | {_p(v['mediana'])} ({rango_texto(v)}) |" for g, v in r["secciones_manual"].items()]
    s += ["", f"Formulario completo de la vía manual: mediana {_p(f['mediana'])} min ({rango_texto(f)}), {f['n']} trámites.", "",
          f"Exactitud de lo guardado por los gestores: {e['aciertos']} de {e['campos']} campos, "
          f"{_p(100 * e['proporcion'])} %; intervalo de Wilson del 95 %: {_p(100 * e['wilson_95'][0])} a "
          f"{_p(100 * e['wilson_95'][1])} %.", ""]
    return "\n".join(s)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("captura")
    ap.add_argument("--salida", default=os.path.join(MEDICION, "ric_y_wilson"))
    args = ap.parse_args(argv)
    r = calcular(args.captura)
    with open(args.salida + ".json", "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    with open(args.salida + ".md", "w", encoding="utf-8") as f:
        f.write(informe_md(r))
    print(informe_md(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
