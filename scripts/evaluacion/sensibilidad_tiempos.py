# -*- coding: utf-8 -*-
"""
Análisis de sensibilidad de la medición de tiempos (M4), sobre la hoja de captura convertida (apuntes_a_captura.py).

Además del análisis principal (el mismo de analizar_tiempos.py), informa:
  - el resultado sin una sesión con una desviación del protocolo declarada (por ejemplo, un gestor que dejó de revisar los campos
    señalados en la vía asistida);
  - el resultado por estrato y antes y después de la pausa de la sesión (descriptivo);
  - la diferencia mínima de interés (Δ) y la meta de la vía asistida, juzgadas con el intervalo, como fija el protocolo;
  - la composición del tiempo de la vía manual por grupo de secciones;
  - las alertas y los campos corregidos anotados en la vía asistida;
  - los pares excluidos de vuelta, con su vía manual tomada como cota inferior (la suma de las secciones con soporte documental que
    sí se anotaron), con el mismo método de intervalos (revisión de la asesora, R09);
  - el método de cada intervalo (remuestreos, semilla y tipo de bootstrap; Hodges-Lehmann tal como está en el código), y Wilcoxon
    rotulado «sin ajustar».

Solo agregados: ningún código de sesión ni de par, y ninguna fila por gestor (con pocos gestores una fila por persona permitiría
reconocerlos). La sesión que se excluye se nombra por su motivo, no por su código. Δ y la meta salen de docs/inventario.yaml.

Uso:
    python scripts/evaluacion/sensibilidad_tiempos.py CAPTURA.xlsx --excluir-sesion S01 --motivo "..."
        [--salida resultados/medicion_2026-11-16/sensibilidad.md]
"""
import argparse
import importlib.util
import io
import json
import os
import re
import sys
from statistics import median

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(AQUI, archivo))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


at = _cargar("analizar_tiempos_sens", "analizar_tiempos.py")
pt = _cargar("preparar_tiempos_sens", "preparar_tiempos.py")
rp = _cargar("resumir_piloto_sens", "resumir_piloto.py")
oe4 = at.oe4


def _inventario():
    with open(os.path.join(RAIZ, "docs", "inventario.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)["medicion_tiempos"]


def delta_del_inventario():
    return _inventario()["diferencia_minima_de_interes_min"]


def meta_del_inventario():
    bajo, alto = _inventario()["meta_asistida_min"]
    return float(bajo), float(alto)


Z_975 = 1.959963984540054


def hodges_lehmann(diferencias, z=Z_975):
    """Estimador de Hodges-Lehmann (mediana de los promedios de Walsh) con su intervalo del 95 % por aproximación normal.

    Es la pseudomediana que contrasta la prueba de Wilcoxon: por eso puede no coincidir con la mediana de las diferencias ni con
    su intervalo bootstrap cuando la muestra es pequeña (revisión del 17 nov, I-02)."""
    d = sorted(float(x) for x in diferencias)
    n = len(d)
    walsh = sorted((d[i] + d[j]) / 2 for i in range(n) for j in range(i, n))
    m = len(walsh)
    estimacion = median(walsh)
    c = int((m / 2) - z * ((n * (n + 1) * (2 * n + 1) / 24) ** 0.5))
    c = max(c, 0)
    return estimacion, (walsh[c], walsh[m - 1 - c])


def prueba_de_signos(a_favor, total):
    """Valor p bilateral exacto de la prueba de signos (binomial con p = 0,5)."""
    from math import comb
    k = min(a_favor, total - a_favor)
    cola = sum(comb(total, i) for i in range(0, k + 1)) / 2 ** total
    return min(1.0, 2 * cola)


def _hl(pares):
    difs = [m - a for m, a, _, _ in pares.values()]
    if not difs:
        return None
    estimacion, ic = hodges_lehmann(difs)
    return {"n": len(difs), "estimacion": estimacion, "ic": list(ic)}


def pares_con_excluidos_como_cota(tiempos, secciones):
    """Los pares del análisis más los excluidos, con la vía manual de cada excluido tomada como cota inferior: la suma de sus
    secciones con soporte documental que sí se anotaron (la misma medida de la vía manual del análisis). Un excluido sin la vía
    asistida o sin ninguna sección con soporte anotada no entra."""
    pares = dict(at.parear(tiempos))
    for t in sorted(at.excluidos(tiempos)):
        filas = [f for f in tiempos if str(f.get("tramite_id")) == t]
        asistida = next((f for f in filas if f["via"] == "asistida" and f.get("minutos") is not None), None)
        manual = next((f for f in filas if f["via"] == "manual"), None)
        if asistida is None or manual is None:
            continue
        clave = (str(manual.get("par")), str(manual.get("gestor")))
        cota = sum(float(x["minutos"]) for x in secciones
                   if (str(x.get("par")), str(x.get("codigo_sesion"))) == clave and str(x.get("via")) == "manual"
                   and str(x.get("con_soporte_documental")).strip().lower() == "si" and x.get("minutos") not in (None, ""))
        if cota > 0:
            pares[t] = (cota, float(asistida["minutos"]), manual.get("orden"), asistida.get("orden"))
    return pares


def analisis_de_pares(pares, remuestreos=at.REMUESTREOS, semilla=at.SEMILLA):
    """Mediana de las diferencias con su intervalo, Wilcoxon y Hodges-Lehmann, con el mismo método que el análisis principal
    (analizar_tiempos.analizar_tiempos) sobre un conjunto de pares dado."""
    difs = [m - a for m, a, _, _ in pares.values()]
    if len(difs) < 2:
        return {"n": len(difs), "suficiente": False}
    estimacion, ic_hl = hodges_lehmann(difs)
    return {"suficiente": True, "n": len(difs), "mediana_manual": median([m for m, _, _, _ in pares.values()]),
            "mediana_asistida": median([a for _, a, _, _ in pares.values()]), "mediana_diferencia": median(difs),
            "mediana_diferencia_ic": list(at.est.bootstrap(difs, median, remuestreos, semilla)),
            "proporcion_que_ahorra": sum(1 for d in difs if d > 0) / len(difs), "wilcoxon": at.est.wilcoxon_pareado(difs),
            "hodges_lehmann": {"estimacion": estimacion, "ic": list(ic_hl)}}


def _sin_pares(r):
    return {k: v for k, v in r.items() if k != "pares"}


def _descriptivo(lista):
    if not lista:
        return {"pares": 0}
    difs = [m - a for m, a in lista]
    return {"pares": len(lista), "mediana_manual": median(m for m, _ in lista), "mediana_asistida": median(a for _, a in lista),
            "mediana_diferencia": median(difs), "minimo_diferencia": min(difs), "maximo_diferencia": max(difs),
            "pares_que_ahorran": sum(1 for d in difs if d > 0)}


TIPOS_DE_PERSONA = {"natural": ["E1", "E2"], "juridica": ["E3", "E4"]}


def _por_tipo_de_persona(tiempos, remuestreos):
    """S-02 (ronda 5): análisis por tipo de persona, exploratorio (los estratos se planificaron; la comparación por tipo de
    persona se decidió después de ver los datos). De las sesiones solo sale un resumen agregado, nunca una fila por sesión."""
    salida = {}
    for tipo, estratos in TIPOS_DE_PERSONA.items():
        filas = [f for f in tiempos if str(f.get("estrato")) in estratos]
        r = _sin_pares(at.analizar_tiempos(filas, remuestreos=remuestreos))
        por_sesion = {}
        for t, (m, a, _, _) in at.parear(filas).items():
            por_sesion.setdefault(t.rsplit("-", 1)[1], []).append(m - a)
        medianas = [median(v) for v in por_sesion.values()]
        r["estratos"] = estratos
        r["sesiones"] = {"sesiones": len(medianas), "a_favor_de_la_asistida": sum(1 for x in medianas if x > 0),
                         "mediana_minima": min(medianas) if medianas else None,
                         "mediana_maxima": max(medianas) if medianas else None}
        salida[tipo] = r
    return salida


def analizar(captura, excluir_sesion=None, delta=None, meta=None, remuestreos=at.REMUESTREOS):
    from openpyxl import load_workbook
    delta = delta_del_inventario() if delta is None else delta
    meta = meta_del_inventario() if meta is None else meta
    wb = load_workbook(captura, data_only=True)
    detalle = oe4.leer_hoja(wb, "Tiempos_detalle")
    secciones = oe4.leer_hoja(wb, "Secciones_manual")
    preparado = pt.preparar(pt.normalizar_filas(detalle))
    if preparado["errores"]:
        raise ValueError("La hoja de captura tiene errores: " + "; ".join(preparado["errores"]))
    tiempos = preparado["tiempos"]
    # Los pares excluidos y los incompletos tampoco entran a la composición de la vía manual
    fuera = {(str(f["par"]), str(f["gestor"])) for f in tiempos if str(f["tramite_id"]) in at.excluidos(tiempos)}
    validos = {(str(f["par"]), str(f["gestor"])) for f in tiempos}
    secciones_anotadas = secciones
    secciones = [s for s in secciones if (str(s.get("par")), str(s.get("codigo_sesion"))) in validos - fuera]

    principal = at.analizar_tiempos(tiempos, remuestreos=remuestreos)
    sin = [f for f in tiempos if f["gestor"] != excluir_sesion] if excluir_sesion else tiempos
    sin_sesion = at.analizar_tiempos(sin, remuestreos=remuestreos)

    pares = at.parear(tiempos)                                  # tramite_id = par-sesión, sin los excluidos
    estrato_de = {f["tramite_id"]: str(f.get("estrato")) for f in tiempos}
    posicion = {(str(d["par"]), str(d["codigo_sesion"]), str(d["via"])): d.get("posicion_en_sesion") for d in detalle}
    por_estrato, por_mitad = {}, {"antes de la pausa": [], "después de la pausa": []}
    mitad = max(int(p or 0) for p in posicion.values()) // 2
    for t, (m, a, _, _) in pares.items():
        por_estrato.setdefault(estrato_de[t], []).append((m, a))
        par, sesion = t.rsplit("-", 1)
        ultima = max(int(posicion.get((par, sesion, v)) or 0) for v in ("manual", "asistida"))
        por_mitad["antes de la pausa" if ultima <= mitad else "después de la pausa"].append((m, a))

    ic_bajo = principal.get("mediana_diferencia_ic", (None, None))[0]
    difs = [m - a for m, a, _, _ in pares.values()]

    alertas = {"tramites_asistidos": 0, "con_alertas_anotadas": 0, "con_al_menos_una_alerta": 0, "campos_corregidos": 0}
    for d in detalle:
        if d.get("via") != "asistida" or not d.get("par"):
            continue
        alertas["tramites_asistidos"] += 1
        m = re.search(r"alertas:\s*(\d+);\s*campos corregidos:\s*(\d+)", str(d.get("observaciones") or ""))
        if m:
            alertas["con_alertas_anotadas"] += 1
            alertas["con_al_menos_una_alerta"] += int(m.group(1)) > 0
            alertas["campos_corregidos"] += int(m.group(2))

    sus = at.analizar_sus(oe4.leer_hoja(wb, "SUS"), remuestreos=remuestreos)
    if sus.get("puntajes"):
        # Con cuatro respuestas se informa el rango y no un intervalo (I-09); los puntajes no salen, para no ligarlos a nadie
        sus["minimo"], sus["maximo"] = min(sus["puntajes"]), max(sus["puntajes"])
    por_gestor = at.analizar_por_gestor(tiempos, remuestreos=remuestreos)
    signos = None
    if por_gestor.get("suficiente"):
        difs_por_sesion = {}
        for t, (m, a, _, _) in pares.items():
            difs_por_sesion.setdefault(t.rsplit("-", 1)[1], []).append(m - a)
        medianas = [median(v) for v in difs_por_sesion.values()]
        a_favor = sum(1 for x in medianas if x > 0)
        validas = sum(1 for x in medianas if x != 0)
        signos = {"sesiones": validas, "a_favor_de_la_asistida": a_favor, "p": prueba_de_signos(a_favor, validas)}
    return {
        "principal": _sin_pares(principal),
        "sin_sesion": _sin_pares(sin_sesion),
        "por_estrato": {e: _descriptivo(v) for e, v in sorted(por_estrato.items())},
        "por_tipo_de_persona": _por_tipo_de_persona(tiempos, remuestreos),
        # Una diferencia (manual menos asistida) por par, ordenada, sin el par ni la sesión: para la figura de la tesis
        "diferencias_por_estrato": {e: sorted(float(m - a) for m, a in v) for e, v in sorted(por_estrato.items())},
        "por_mitad": {k: _descriptivo(v) for k, v in por_mitad.items()},
        "delta": {"delta_min": delta, "pares_con_diferencia_mayor_o_igual": sum(1 for d in difs if d >= delta),
                  "pares": len(difs), "limite_inferior_del_intervalo": ic_bajo,
                  "limite_inferior_supera_delta": (ic_bajo > delta) if ic_bajo is not None else None},
        "meta": {"meta_min": list(meta), "mediana_asistida": principal.get("mediana_asistida"),
                 "mediana_asistida_en_la_meta": (meta[0] <= principal["mediana_asistida"] <= meta[1])
                 if principal.get("mediana_asistida") is not None else None},
        "composicion_manual": rp._composicion_manual(secciones),
        "secciones_manual": rp._secciones_manual(secciones),
        "alertas": alertas,
        "sus": {k: v for k, v in sus.items() if k != "puntajes"},
        "rango_diferencia": [min(difs), max(difs)] if difs else None,
        "por_gestor": por_gestor,
        "hodges_lehmann": {"principal": _hl(pares), "sin_sesion": _hl(at.parear(sin))},
        # Con cuatro sesiones el bootstrap por sesiones solo admite 35 remuestreos distintos: se informa la prueba de signos
        # entre sesiones (I-03); las sesiones con mediana 0 no cuentan.
        "prueba_de_signos_entre_sesiones": signos,
        "pares_excluidos": principal.get("pares_excluidos", 0),
        "con_los_excluidos_como_cota": analisis_de_pares(pares_con_excluidos_como_cota(tiempos, secciones_anotadas),
                                                         remuestreos=remuestreos),
        "pares_incompletos": preparado["resumen"].get("pares_incompletos", 0),
    }


def _p(x, dec=2):
    return "—" if x is None else f"{x:.{dec}f}".replace(".", ",")


def _fila(nombre, v):
    if not v.get("pares"):
        return f"| {nombre} | 0 | — | — | — | — |"
    return (f"| {nombre} | {v['pares']} | {_p(v['mediana_manual'])} | {_p(v['mediana_asistida'])} | {_p(v['mediana_diferencia'])} "
            f"| {v['pares_que_ahorran']} de {v['pares']} |")


def _bloque(titulo, t):
    if not t.get("suficiente"):
        return [f"### {titulo}", "", "No hay pares suficientes.", ""]
    w, ic = t["wilcoxon"], t["mediana_diferencia_ic"]
    return [f"### {titulo}", "",
            f"- Pares: {t['n']}. Mediana de la vía manual: {_p(t['mediana_manual'])} min; de la asistida: {_p(t['mediana_asistida'])} min.",
            f"- Mediana de la diferencia: {_p(t['mediana_diferencia'])} min, intervalo bootstrap del 95 % {_p(ic[0])} a {_p(ic[1])}.",
            f"- Pares en que la vía asistida ahorra tiempo: {_p(100 * t['proporcion_que_ahorra'], 0)} %.",
            f"- Wilcoxon ({w['metodo']}), sin ajustar: p = {_p(w['p'], 4)}; r = {_p(w['r'])}.", ""]


def metodos_md():
    """El método de cada intervalo, tal como está en el código."""
    return ["### Métodos de los intervalos", "",
            f"- Mediana de la diferencia (manual menos asistida): intervalo bootstrap percentil del 95 %, remuestreando los pares (cada "
            f"par aporta su diferencia), {at.REMUESTREOS} remuestreos con semilla {at.SEMILLA}; los percentiles 2,5 y 97,5 se toman "
            "con interpolación lineal (estadistica.bootstrap). El mismo método se usa por tipo de persona y con los pares excluidos "
            "como cota inferior.",
            "- Hodges-Lehmann: la mediana de los n(n + 1)/2 promedios de Walsh de las diferencias; su intervalo del 95 % es por "
            "aproximación normal: con los m promedios ordenados, c = ⌊m/2 − 1,96·√(n(n + 1)(2n + 1)/24)⌋ y el intervalo va del "
            "promedio c + 1 al m − c, sin corrección por empates ni por continuidad.",
            "- Wilcoxon de rangos con signo, bilateral, sin las diferencias nulas: exacta con n ≤ 25 y sin empates; si no, "
            "aproximación normal con corrección por empates y por continuidad. r = |Z|/√n. El valor p y r se informan sin ajustar "
            "por comparaciones múltiples.",
            "- Prueba de signos entre sesiones: binomial exacta bilateral (p = 0,5) sobre las medianas por sesión distintas de cero. "
            "Reemplaza al bootstrap que remuestrea sesiones (en oe4_tiempos_sus.md), que con cuatro sesiones solo admite 35 "
            "remuestreos distintos.",
            ""]


def informe_md(r, motivo):
    d, m = r["delta"], r["meta"]
    s = ["# Medición de tiempos: análisis de sensibilidad", "",
         "Complementa `oe4_tiempos_sus.md`. Solo agregados: ningún código de sesión ni de par, y ninguna fila por gestor. Los "
         "tiempos son de la vía manual en las secciones con soporte documental y del total de la vía asistida.", "",
         f"Pares en el análisis principal: {r['principal'].get('n')}; excluidos por la hoja de apuntes: {r['pares_excluidos']}; "
         f"incompletos: {r['pares_incompletos']}.", ""]
    s += _bloque("Análisis principal", r["principal"])
    s += _bloque(f"Sin la sesión en que {motivo}", r["sin_sesion"])
    c40 = r.get("con_los_excluidos_como_cota") or {}
    if c40.get("suficiente") and r["pares_excluidos"]:
        ic, w, hl = c40["mediana_diferencia_ic"], c40["wilcoxon"], c40["hodges_lehmann"]
        s += ["### Con los pares excluidos, su vía manual como cota inferior", "",
              f"- Pares: {c40['n']} (los {r['principal'].get('n')} del análisis y {c40['n'] - r['principal'].get('n')} excluido, con la "
              "vía manual igual a la suma de sus secciones con soporte documental que sí se anotaron: subestima su tiempo).",
              f"- Mediana de la diferencia: {_p(c40['mediana_diferencia'])} min, intervalo bootstrap del 95 % {_p(ic[0])} a "
              f"{_p(ic[1])}. Hodges-Lehmann: {_p(hl['estimacion'])} min ({_p(hl['ic'][0])} a {_p(hl['ic'][1])}).",
              f"- Wilcoxon ({w['metodo']}), sin ajustar: p = {_p(w['p'], 4)}; r = {_p(w['r'])}.", ""]
    hl = r.get("hodges_lehmann") or {}
    if hl.get("principal"):
        filas_hl = [("Análisis principal", hl["principal"]), (f"Sin la sesión en que {motivo}", hl.get("sin_sesion"))]
        s += ["### Hodges-Lehmann", "", "| Pares | n | Estimación | IC 95 % |", "|---|---|---|---|"]
        s += [f"| {nombre} | {v['n']} | {_p(v['estimacion'])} | {_p(v['ic'][0])} a {_p(v['ic'][1])} |" for nombre, v in filas_hl if v]
        s.append("")
    s += metodos_md()
    s += ["### Diferencia mínima de interés y meta", "",
          f"- Diferencia mínima de interés (Δ), fijada antes del piloto: {_p(d['delta_min'], 0)} minutos por trámite. Pares con una "
          f"diferencia de al menos Δ: {d['pares_con_diferencia_mayor_o_igual']} de {d['pares']}. Límite inferior del intervalo de la "
          f"mediana de la diferencia: {_p(d['limite_inferior_del_intervalo'])} min, "
          + ("que supera Δ." if d["limite_inferior_supera_delta"] else "que no supera Δ: el ahorro observado no alcanza la relevancia "
                                                                       "práctica fijada de antemano."),
          f"- Meta de la vía asistida: de {_p(m['meta_min'][0], 1)} a {_p(m['meta_min'][1], 1)} minutos por formulario. Mediana "
          f"observada: {_p(m['mediana_asistida'])} min, "
          + ("dentro de la meta." if m["mediana_asistida_en_la_meta"] else "fuera de la meta."), ""]
    s += ["### Por estrato (descriptivo)", "",
          "| Estrato | Pares | Mediana manual | Mediana asistida | Mediana de la diferencia | Pares que ahorran |",
          "|---|---|---|---|---|---|"]
    nombres = {"E1": "E1, persona natural, solo RUT", "E2": "E2, persona natural, RUT y certificación bancaria",
               "E3": "E3, persona jurídica, 1 o 2 personas relacionadas", "E4": "E4, persona jurídica, 4 o más personas relacionadas"}
    s += [_fila(nombres.get(e, e), v) for e, v in r["por_estrato"].items()]
    tipos = r.get("por_tipo_de_persona") or {}
    if tipos:
        s += ["", "### Por tipo de persona (exploratorio)", "",
              "Los estratos se planificaron; la comparación por tipo de persona se decidió después de ver los datos. De las "
              "sesiones solo se informa cuántas tienen una mediana a favor de la vía asistida y el rango de esas medianas.", "",
              "| Tipo de persona | Pares | Mediana de la diferencia | Intervalo bootstrap del 95 % | Pares que ahorran | "
              "Sesiones a favor | Rango de las medianas por sesión |", "|---|---|---|---|---|---|---|"]
        etiquetas = {"natural": "Persona natural (E1 y E2)", "juridica": "Persona jurídica (E3 y E4)"}
        for tipo, g in tipos.items():
            ic, ses = g.get("mediana_diferencia_ic") or (None, None), g["sesiones"]
            s.append(f"| {etiquetas[tipo]} | {g.get('n')} | {_p(g.get('mediana_diferencia'))} | {_p(ic[0])} a {_p(ic[1])} | "
                     f"{_p(100 * g['proporcion_que_ahorra'], 0)} % | {ses['a_favor_de_la_asistida']} de {ses['sesiones']} | "
                     f"{_p(ses['mediana_minima'])} a {_p(ses['mediana_maxima'])} |")
    s += ["", "### Antes y después de la pausa (descriptivo)", "",
          "| Momento de la sesión | Pares | Mediana manual | Mediana asistida | Mediana de la diferencia | Pares que ahorran |",
          "|---|---|---|---|---|---|"]
    s += [_fila(k, v) for k, v in r["por_mitad"].items()]
    s += ["", "Los estratos no se reparten igual entre las dos mitades de cada sesión, así que esta comparación mezcla el efecto del "
          "momento de la sesión con el del tipo de trámite.", ""]
    c = r["composicion_manual"]
    if c:
        s += ["### Composición del tiempo de la vía manual", "",
              f"- Medianas por trámite: secciones con soporte documental, {_p(c['mediana_con_soporte_min'])} min; sin soporte, "
              f"{_p(c['mediana_sin_soporte_min'])} min; carga de documentos, {_p(c['mediana_carga_min'])} min; formulario completo, "
              f"{_p(c['mediana_total_min'])} min.",
              f"- Las secciones con soporte documental ocupan una mediana del {_p(100 * c['mediana_de_la_proporcion_con_soporte'], 0)} % "
              "del tiempo del trámite manual.", "",
              "| Grupo de secciones | Trámites | Mediana | Mínimo | Máximo |", "|---|---|---|---|---|"]
        s += [f"| {g['grupo']} | {g['tramites']} | {_p(g['mediana_min'])} | {_p(g['minimo_min'])} | {_p(g['maximo_min'])} |"
              for g in r["secciones_manual"]]
        s.append("")
    a = r["alertas"]
    s += ["### Alertas de la vía asistida", "",
          f"- Trámites asistidos: {a['tramites_asistidos']}; con las alertas anotadas: {a['con_alertas_anotadas']}; con al menos una "
          f"alerta: {a['con_al_menos_una_alerta']}; campos corregidos por el gestor, en total: {a['campos_corregidos']}.", ""]
    return "\n".join(s) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("captura")
    ap.add_argument("--excluir-sesion", required=True)
    ap.add_argument("--motivo", required=True, help="por qué se excluye esa sesión, como frase («el gestor dejó de revisar…»)")
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "medicion_2026-11-16", "sensibilidad.md"))
    ap.add_argument("--remuestreos", type=int, default=at.REMUESTREOS)
    args = ap.parse_args(argv)
    r = analizar(args.captura, args.excluir_sesion, remuestreos=args.remuestreos)
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(informe_md(r, args.motivo))
    r["sesion_excluida_motivo"] = args.motivo
    with io.open(os.path.splitext(args.salida)[0] + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print(f"Informe escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
