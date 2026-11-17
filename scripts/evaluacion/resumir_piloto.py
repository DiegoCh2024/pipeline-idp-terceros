# -*- coding: utf-8 -*-
"""
Resumen agregado del piloto de la medición de tiempos (D14 del plan de trabajo).

El piloto es la única medición con gestores y cronómetro que existe: la medición de 40 pares del protocolo no se ejecutó. Este
script calcula cada cifra desde el libro de captura del piloto y escribe un resumen y un JSON SOLO con agregados: ningún par,
puesto ni código de sesión. El libro no se versiona, porque trae el puesto de cada trámite y con cinco gestores conocidos por la
organización una fila por puesto permitiría reconocerlos; queda su huella SHA-256 para saber con qué archivo se calculó.

Entrada: el libro del piloto, con las hojas
  Tiempos            tramite_id (el par), via, minutos (manual = secciones con soporte documental; asistida = total), tipo_persona,
                     observaciones (un par anotado «excluido» sale del cálculo), orden
  Secciones_manual   par, puesto, seccion, segundos, con_soporte_documental (si, no o aparte = carga de documentos)

Uso:
    python scripts/evaluacion/resumir_piloto.py captura_piloto.xlsx [--salida resultados/piloto/resumen_piloto.md]
"""
import argparse
import hashlib
import importlib.util
import io
import json
import os
import sys
from collections import defaultdict
from statistics import median, stdev

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


at = _cargar("analizar_tiempos_para_piloto", os.path.join(AQUI, "analizar_tiempos.py"))
oe4 = at.oe4


def delta_del_inventario():
    """La diferencia mínima de interés (minutos por trámite), fijada antes del piloto (docs/inventario.yaml)."""
    with open(os.path.join(RAIZ, "docs", "inventario.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)["medicion_tiempos"]["diferencia_minima_de_interes_min"]


def leer(ruta):
    from openpyxl import load_workbook
    wb = load_workbook(ruta, data_only=True)
    with open(ruta, "rb") as f:
        huella = hashlib.sha256(f.read()).hexdigest()
    return {"Tiempos": oe4.leer_hoja(wb, "Tiempos"), "Secciones_manual": oe4.leer_hoja(wb, "Secciones_manual"),
            "sha256": huella, "archivo": os.path.basename(ruta)}


def _composicion_manual(secciones):
    """Minutos de cada trámite manual por tipo de sección (con soporte, sin soporte, carga de documentos) y sus medianas."""
    por_par = defaultdict(lambda: {"si": 0.0, "no": 0.0, "aparte": 0.0})
    for f in secciones:
        clase = str(f.get("con_soporte_documental") or "").strip().lower().replace("sí", "si")
        if f.get("par") and f.get("segundos") is not None and clase in ("si", "no", "aparte"):
            por_par[str(f["par"])][clase] += float(f["segundos"]) / 60
    if not por_par:
        return None
    proporcion = [v["si"] / (v["si"] + v["no"] + v["aparte"]) for v in por_par.values() if v["si"] + v["no"] + v["aparte"] > 0]
    return {"tramites": len(por_par),
            "mediana_con_soporte_min": median(v["si"] for v in por_par.values()),
            "mediana_sin_soporte_min": median(v["no"] for v in por_par.values()),
            "mediana_carga_min": median(v["aparte"] for v in por_par.values()),
            "mediana_total_min": median(v["si"] + v["no"] + v["aparte"] for v in por_par.values()),
            "mediana_de_la_proporcion_con_soporte": median(proporcion)}


ORDEN_DE_GRUPOS = ["Información básica", "Información fiscal y tributaria", "Información bancaria",
                   "Representantes, junta directiva y socios", "Correcciones por devolución", "Secciones sin soporte documental",
                   "Carga de documentos", "Total del trámite"]


def _grupo(seccion, clase):
    s = str(seccion or "").lower()
    if "devoluci" in s:
        return "Correcciones por devolución"
    if clase == "aparte":
        return "Carga de documentos"
    if clase == "no":
        return "Secciones sin soporte documental"
    if "bancari" in s or "banco" in s or "forma de pago" in s:
        return "Información bancaria"
    if "fiscal" in s or "tributari" in s:
        return "Información fiscal y tributaria"
    if "representante" in s or "junta" in s or "socio" in s:
        return "Representantes, junta directiva y socios"
    return "Información básica"


def _secciones_manual(secciones):
    """Minutos de la vía manual por grupo de secciones: trámites, mediana y rango. Un grupo con un solo trámite no se publica."""
    por_grupo = defaultdict(lambda: defaultdict(float))
    for f in secciones:
        clase = str(f.get("con_soporte_documental") or "").strip().lower().replace("sí", "si")
        if f.get("par") and f.get("segundos") is not None and clase in ("si", "no", "aparte"):
            minutos = float(f["segundos"]) / 60
            por_grupo["Total del trámite"][str(f["par"])] += minutos
            if minutos > 0:                      # una sección en 0:00 no se hizo (por ejemplo, representantes de una persona natural)
                por_grupo[_grupo(f.get("seccion"), clase)][str(f["par"])] += minutos
    salida = []
    for grupo in ORDEN_DE_GRUPOS:
        valores = list(por_grupo.get(grupo, {}).values())
        if len(valores) >= 2:
            salida.append({"grupo": grupo, "tramites": len(valores), "mediana_min": median(valores),
                           "minimo_min": min(valores), "maximo_min": max(valores)})
    return salida


def resumir(datos, delta, remuestreos=at.REMUESTREOS):
    tiempos, secciones = datos["Tiempos"], datos["Secciones_manual"]
    fuera = at.excluidos(tiempos)
    r = at.analizar_tiempos(tiempos, remuestreos=remuestreos)
    pares = at.parear(tiempos)
    difs = [m - a for m, a, _, _ in pares.values()]

    # Con los pares excluidos, solo como referencia de cuánto cambia la dispersión
    sin_marca = [dict(f, observaciones=None) for f in tiempos]
    todos = [m - a for m, a, _, _ in at.parear(sin_marca).values()]

    puesto_de = {str(f["par"]): str(f["puesto"]) for f in secciones if f.get("par") and f.get("puesto")}
    con_gestor = [dict(f, gestor=puesto_de.get(str(f.get("tramite_id")))) for f in tiempos]
    por_puesto = at.analizar_por_gestor(con_gestor, remuestreos=remuestreos)

    por_persona = defaultdict(list)
    persona_de = {str(f["tramite_id"]): str(f.get("tipo_persona") or "").strip().lower() for f in tiempos if f.get("tramite_id")}
    for t, (m, a, _, _) in pares.items():
        por_persona[persona_de.get(t, "")].append(m - a)

    reprocesos = {str(f["par"]) for f in secciones if "devoluci" in str(f.get("seccion") or "").lower()}
    manual = [m for m, _, _, _ in pares.values()]
    asistida = [a for _, a, _, _ in pares.values()]
    resumen_tiempos = {k: v for k, v in r.items() if k != "pares"}     # sin los tiempos de cada par
    return {
        "archivo": datos.get("archivo"), "sha256_del_libro": datos.get("sha256"),
        "pares_medidos": len(pares) + len(fuera), "pares_excluidos": len(fuera), "pares_validos": len(pares),
        "puestos": len(set(puesto_de.values())),
        "tiempos": resumen_tiempos,
        "rango_manual_min": [min(manual), max(manual)] if manual else None,
        "rango_asistida_min": [min(asistida), max(asistida)] if asistida else None,
        "rango_diferencia_min": [min(difs), max(difs)] if difs else None,
        "delta_min": delta,
        "pares_con_diferencia_mayor_o_igual_que_delta": sum(1 for d in difs if d >= delta),
        "desviacion_de_las_diferencias_con_los_excluidos": stdev(todos) if len(todos) > 1 else None,
        "orden": at.analizar_orden(tiempos),
        "por_puesto": {k: v for k, v in por_puesto.items()},
        "por_tipo_de_persona": {p: {"pares": len(d), "mediana_diferencia_min": median(d)} for p, d in sorted(por_persona.items()) if p},
        "tramites_manuales_con_reproceso": len(reprocesos),
        "composicion_manual": _composicion_manual(secciones),
        "secciones_manual": _secciones_manual(secciones),
    }


def _p(x, dec=2):
    return "—" if x is None else f"{x:.{dec}f}".replace(".", ",")


def informe_md(r):
    t, w, o, c, g = r["tiempos"], r["tiempos"].get("wilcoxon"), r["orden"], r["composicion_manual"], r["por_puesto"]
    s = ["# Piloto de la medición de tiempos: resumen agregado (D14)", "",
         "**Qué es y qué no es.** Es la única medición con gestores y cronómetro que existe. **No es la medición del protocolo:** "
         "los 40 pares con el orden balanceado no se midieron. El piloto se diseñó para probar el procedimiento y estimar la "
         "variabilidad, y el protocolo decía que no entraba al análisis; se reporta como **evidencia exploratoria**, con sus "
         "desviaciones, y no permite concluir que la vía asistida sea más rápida en la operación.", "",
         f"Calculado con `scripts/evaluacion/resumir_piloto.py` desde `{r['archivo']}` (SHA-256 `{r['sha256_del_libro']}`), que no se "
         "versiona porque trae el puesto de cada trámite. Este resumen solo trae agregados.", "",
         "## Condiciones y desviaciones", "",
         f"- Pares de trámites gemelos medidos: {r['pares_medidos']}, en {r['puestos']} puestos; excluidos: {r['pares_excluidos']} "
         f"(anotados como «excluido» en el libro, con su motivo); válidos: {r['pares_validos']}.",
         "- Vía manual en el ambiente de calidad de la plataforma; vía asistida en la interfaz del prototipo. El tiempo manual que se "
         "compara es el de las secciones con soporte documental; el asistido es el total de la vía.",
         "- Documentos sintéticos de texto plano, más fáciles de leer que los reales."]
    if o:
        s.append(f"- **Orden {'balanceado' if o['balanceado'] else 'no balanceado'}:** la vía manual se hizo primero en "
                 f"{o['manual_primero']} pares y la asistida primero en {o['asistida_primero']}. El aprendizaje del trámite puede "
                 "favorecer a la segunda vía, de modo que la diferencia no se puede separar del orden.")
    s += [f"- Trámites manuales con una corrección por devolución cronometrada: {r['tramites_manuales_con_reproceso']}.",
          "- En la vía asistida no se anotó la vuelta del fin de la extracción: solo el tiempo total.", ""]
    s += ["## Tiempos (pares válidos)", ""]
    if not t.get("suficiente"):
        s += ["No hay pares suficientes para un resumen.", ""]
    else:
        ic = t["mediana_diferencia_ic"]
        s += [f"- Mediana de la vía manual (secciones con soporte documental): {_p(t['mediana_manual'])} min "
              f"(de {_p(r['rango_manual_min'][0])} a {_p(r['rango_manual_min'][1])}).",
              f"- Mediana de la vía asistida: {_p(t['mediana_asistida'])} min (de {_p(r['rango_asistida_min'][0])} a "
              f"{_p(r['rango_asistida_min'][1])}).",
              f"- Mediana de la diferencia, manual menos asistida: {_p(t['mediana_diferencia'])} min (de "
              f"{_p(r['rango_diferencia_min'][0])} a {_p(r['rango_diferencia_min'][1])}); intervalo bootstrap del 95 % de "
              f"{_p(ic[0])} a {_p(ic[1])}.",
              f"- Pares en que la vía asistida tomó menos tiempo: {round(t['proporcion_que_ahorra'] * t['n'])} de {t['n']}.",
              f"- Pares con una diferencia de al menos {_p(r['delta_min'], 0)} minutos (la diferencia mínima de interés, fijada antes "
              f"del piloto): {r['pares_con_diferencia_mayor_o_igual_que_delta']} de {t['n']}.",
              f"- Desviación estándar de las diferencias: {_p(t['desviacion_diferencias'])} min; con los pares excluidos, "
              f"{_p(r['desviacion_de_las_diferencias_con_los_excluidos'])}.",
              f"- Exploratorio: Wilcoxon de rangos con signo ({w['metodo']}), W+ = {_p(w['w_mas'], 1)}, n = {w['n']}, "
              f"p = {_p(w['p'], 4)}, r = {_p(w['r'])}. Con el orden sin balancear y pocos pares, este valor p no es una prueba "
              "confirmatoria.", ""]
        if r["por_tipo_de_persona"]:
            s += ["Por tipo de persona (descriptivo): " + "; ".join(
                f"{p}, {v['pares']} pares, mediana de la diferencia {_p(v['mediana_diferencia_min'])} min"
                for p, v in r["por_tipo_de_persona"].items()) + ".", ""]
    if g.get("suficiente"):
        s += ["## Sensibilidad por puesto", "",
              f"- Puestos con al menos un par válido: {g['n_gestores']} (de {g['pares_por_gestor'][0]} a {g['pares_por_gestor'][1]} "
              "pares por puesto).",
              f"- Puestos cuya mediana de la diferencia favorece a la vía asistida: {g['con_mediana_positiva']} de {g['n_gestores']}; "
              f"rango de esas medianas: de {_p(g['mediana_minima'])} a {_p(g['mediana_maxima'])} min.",
              f"- Intervalo bootstrap que remuestrea puestos en lugar de pares: de {_p(g['ic_por_gestor'][0])} a "
              f"{_p(g['ic_por_gestor'][1])} min. Con tan pocos puestos el intervalo es inestable.", ""]
    if c:
        s += ["## Composición del tiempo de la vía manual", "",
              f"- Trámites manuales con el detalle por sección: {c['tramites']}.",
              f"- Medianas por trámite: secciones con soporte documental, {_p(c['mediana_con_soporte_min'])} min; secciones sin "
              f"soporte, {_p(c['mediana_sin_soporte_min'])} min; carga de documentos, {_p(c['mediana_carga_min'])} min; total, "
              f"{_p(c['mediana_total_min'])} min.",
              f"- Las secciones con soporte documental ocupan una mediana del {_p(100 * c['mediana_de_la_proporcion_con_soporte'], 0)} % "
              "del tiempo del trámite manual: es la parte que el prototipo puede tocar.", ""]
    if r.get("secciones_manual"):
        s += ["### Vía manual por grupo de secciones (minutos)", "",
              "| Grupo de secciones | Trámites | Mediana | Mínimo | Máximo |", "|---|---|---|---|---|"]
        s += [f"| {g['grupo']} | {g['tramites']} | {_p(g['mediana_min'])} | {_p(g['minimo_min'])} | {_p(g['maximo_min'])} |"
              for g in r["secciones_manual"]]
        s += ["", "Un grupo con un solo trámite no se muestra.", ""]
    s += ["## Qué se puede decir y qué no", "",
          "- Se puede decir: en el piloto, con documentos sintéticos y en condiciones controladas, la vía asistida tomó menos tiempo "
          "que la manual en los pares válidos, y la diferencia observada es la que se informa arriba.",
          "- No se puede decir: que el prototipo reduce el tiempo en la operación, ni cuánto. Faltan el orden balanceado, más pares, "
          "documentos con el aspecto de los reales y la medición del paso de los datos al formulario, que la vía asistida no incluye.",
          "- La comparación con la línea base de la organización es solo descriptiva: los trámites de la línea base no son los del "
          "piloto."]
    return "\n".join(s) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("libro")
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "piloto", "resumen_piloto.md"))
    ap.add_argument("--remuestreos", type=int, default=at.REMUESTREOS)
    args = ap.parse_args(argv)
    try:
        r = resumir(leer(args.libro), delta_del_inventario(), args.remuestreos)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(informe_md(r))
    with io.open(os.path.splitext(args.salida)[0] + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print(f"Resumen escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
