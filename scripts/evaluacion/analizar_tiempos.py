# -*- coding: utf-8 -*-
"""
Análisis de los tiempos y de la usabilidad (M4 del plan de cierre de brechas).

Entrada: la plantilla de verificación (hojas Tiempos y SUS de `python scripts/evaluar_oe4.py plantilla ...`):
  Tiempos  los MISMOS trámites cronometrados por la vía manual y por la vía asistida (mismo tramite_id), con la columna orden
           (1 = esa vía se hizo primero, 2 = segundo) para alternarla y que el aprendizaje no favorezca siempre a la segunda;
  SUS      una fila por analista que usó el prototipo (10 respuestas de 1 a 5).

Calcula:
  1. Wilcoxon de rangos con signo (manual frente a asistida), mediana de la diferencia con intervalo bootstrap y tamaño del
     efecto r;
  2. un análisis de potencia aproximado: qué diferencia mínima se podría detectar con el n disponible, dicho de forma explícita
     si el n no alcanza;
  3. el puntaje SUS por participante, media, intervalo y comparación con 68, indicando n;
  4. la línea base medida frente a la declarada;
  5. el efecto del orden en que se hicieron las dos vías.

Uso:
    python scripts/evaluacion/analizar_tiempos.py verificacion.xlsx [--declarado 14 16]
        [--salida resultados/oe4_tiempos_sus.md] [--figura resultados/oe4_tiempos.png]
"""
import argparse
import importlib.util
import io
import os
import re
import sys
from statistics import mean, median, stdev

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


est = _cargar("estadistica", os.path.join(AQUI, "estadistica.py"))
oe4 = _cargar("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))

REFERENCIA_SUS = oe4.UMBRAL_SUS   # 68
REMUESTREOS = 2000
SEMILLA = 2026


PALABRA_EXCLUIDO = re.compile(r"\bexcluid[oa]s?\b", re.IGNORECASE)


def excluidos(filas):
    """Identificadores de los pares anotados con la palabra «excluido» en `observaciones`, en cualquiera de sus dos filas
    (protocolo de medición: un par que se aparta de la asignación se anota así, con el motivo)."""
    return {str(f["tramite_id"]) for f in filas
            if f.get("tramite_id") is not None and PALABRA_EXCLUIDO.search(str(f.get("observaciones") or ""))}


def parear(filas):
    """{tramite_id: (manual, asistida, orden_manual, orden_asistida)} solo de los trámites que tienen las dos vías y no están
    anotados como excluidos."""
    vias = {}
    repetidos = set()
    fuera = excluidos(filas)
    for f in filas:
        if f.get("tramite_id") is None or f.get("minutos") is None or str(f["tramite_id"]) in fuera:
            continue
        v = vias.setdefault(str(f["tramite_id"]), {})
        if f["via"] in v:
            repetidos.add(f"{f['tramite_id']} ({f['via']})")
        v[f["via"]] = (float(f["minutos"]), f.get("orden"))
    if repetidos:
        # Un identificador repetido en la misma vía pisaría el tiempo de otro trámite sin avisar: mejor detenerse.
        raise ValueError("Identificadores repetidos en la hoja Tiempos: " + ", ".join(sorted(repetidos)) +
                         ". El identificador debe ser único por par y gestor (ver scripts/evaluacion/preparar_tiempos.py).")
    pares = {}
    for t, v in vias.items():
        if "manual" in v and "asistida" in v:
            pares[t] = (v["manual"][0], v["asistida"][0], v["manual"][1], v["asistida"][1])
    return pares


def analizar_tiempos(filas, remuestreos=REMUESTREOS, semilla=SEMILLA):
    """Comparación pareada de la vía manual y la asistida."""
    pares = parear(filas)
    fuera = excluidos(filas)
    total = len({str(f["tramite_id"]) for f in filas if f.get("tramite_id") is not None} - fuera)
    if len(pares) < 2:
        return {"n": len(pares), "trámites_con_una_sola_via": total - len(pares), "pares_excluidos": len(fuera), "suficiente": False}
    difs = {t: m - a for t, (m, a, _, _) in pares.items()}          # positivo = la asistida ahorra tiempo
    valores = list(difs.values())
    wil = est.wilcoxon_pareado(valores)
    sd = stdev(valores)
    minimo = est.diferencia_minima_detectable(sd, len(valores))
    ic = est.bootstrap(valores, median, remuestreos, semilla)
    manual = [m for m, _, _, _ in pares.values()]
    asistida = [a for _, a, _, _ in pares.values()]
    return {
        "suficiente": True, "n": len(pares), "trámites_con_una_sola_via": total - len(pares), "pares_excluidos": len(fuera),
        "mediana_manual": median(manual), "mediana_asistida": median(asistida),
        "mediana_diferencia": median(valores), "mediana_diferencia_ic": ic,
        "desviacion_diferencias": sd, "wilcoxon": wil,
        "diferencia_minima_detectable": minimo,
        "n_alcanza": abs(median(valores)) >= minimo if minimo is not None else None,
        "proporcion_que_ahorra": sum(1 for d in valores if d > 0) / len(valores),
        "pares": [(t, m, a) for t, (m, a, _, _) in sorted(pares.items())],
    }


def analizar_por_gestor(filas, remuestreos=REMUESTREOS, semilla=SEMILLA):
    """Sensibilidad por gestor: los pares de un mismo gestor no son independientes, y el resultado depende de pocos gestores.

    Necesita la columna `gestor` en la hoja Tiempos (la escribe preparar_tiempos.py). Cuenta cuántos gestores ahorran tiempo con
    la vía asistida y da un intervalo bootstrap que remuestrea gestores (con todos sus pares) en vez de pares sueltos. Devuelve solo
    agregados: no guarda ni imprime nada por gestor, porque con pocas personas una fila por gestor permitiría saber quién es quién."""
    pares = parear(filas)
    gestor_de = {str(f["tramite_id"]): str(f["gestor"]) for f in filas if f.get("tramite_id") is not None and f.get("gestor")}
    por_gestor = {}
    for t, (m, a, _, _) in pares.items():
        if t in gestor_de:
            por_gestor.setdefault(gestor_de[t], []).append(m - a)
    if len(por_gestor) < 2:
        return {"suficiente": False, "n_gestores": len(por_gestor)}
    medianas = {g: median(d) for g, d in por_gestor.items()}
    pooled = [x for d in por_gestor.values() for x in d]
    ic = est.bootstrap(list(por_gestor.values()), lambda unidades: median([x for u in unidades for x in u]), remuestreos, semilla)
    cuantos = [len(d) for d in por_gestor.values()]
    return {"suficiente": True, "n_gestores": len(por_gestor), "con_mediana_positiva": sum(1 for m in medianas.values() if m > 0),
            "mediana_minima": min(medianas.values()), "mediana_maxima": max(medianas.values()),
            "pares_por_gestor": (min(cuantos), max(cuantos)), "mediana_agrupada": median(pooled), "ic_por_gestor": ic}


def analizar_orden(filas):
    """¿El orden en que se hicieron las dos vías cambia la diferencia? Descriptivo; exige la columna orden."""
    pares = parear(filas)
    con_orden = {t: v for t, v in pares.items() if v[2] in (1, 2) and v[3] in (1, 2) and v[2] != v[3]}
    if not con_orden:
        return None
    manual_primero = {t: m - a for t, (m, a, om, oa) in con_orden.items() if om == 1}
    asistida_primero = {t: m - a for t, (m, a, om, oa) in con_orden.items() if oa == 1}
    return {"n": len(con_orden), "manual_primero": len(manual_primero), "asistida_primero": len(asistida_primero),
            "mediana_dif_manual_primero": median(manual_primero.values()) if manual_primero else None,
            "mediana_dif_asistida_primero": median(asistida_primero.values()) if asistida_primero else None,
            "balanceado": abs(len(manual_primero) - len(asistida_primero)) <= max(1, len(con_orden) // 5)}


def analizar_sus(filas, remuestreos=REMUESTREOS, semilla=SEMILLA):
    """Puntaje SUS por participante, media con intervalo y comparación con 68."""
    puntajes = []
    for f in filas:
        respuestas = [f.get(f"p{i}") for i in range(1, 11)]
        if any(r is None for r in respuestas):
            continue
        puntajes.append(oe4.puntaje_sus([int(r) for r in respuestas]))
    n = len(puntajes)
    if n == 0:
        return {"n": 0}
    ic = est.bootstrap(puntajes, mean, remuestreos, semilla) if n > 1 else (None, None)
    wil = est.wilcoxon_pareado([p - REFERENCIA_SUS for p in puntajes]) if n > 1 else None
    prefieren = [str(f.get("prefiere_cargar_archivos", "")).strip().lower() for f in filas if f.get("prefiere_cargar_archivos")]
    return {"n": n, "puntajes": puntajes, "media": mean(puntajes), "mediana": median(puntajes), "ic": ic,
            "referencia": REFERENCIA_SUS, "por_encima_de_la_referencia": sum(1 for p in puntajes if p > REFERENCIA_SUS),
            "wilcoxon_contra_referencia": wil,
            "prefieren_cargar_archivos": sum(1 for x in prefieren if x in ("si", "sí", "s", "1", "true")), "respondieron_preferencia": len(prefieren)}


def comparar_con_declarado(manuales, declarado):
    """La línea base medida (vía manual) frente al rango que declaraba una persona, en minutos."""
    if not manuales or not declarado:
        return None
    bajo, alto = declarado
    m = median(manuales)
    return {"mediana_medida": m, "declarado": (bajo, alto), "diferencia_con_el_piso": m - bajo, "diferencia_con_el_techo": m - alto,
            "dentro_del_rango": bajo <= m <= alto}


def dibujar_figura(pares, ruta):
    """Cajas pareadas: cada trámite une su tiempo manual con su tiempo asistido."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5, 5))
    manual = [m for _, m, _ in pares]
    asistida = [a for _, _, a in pares]
    ax.boxplot([manual, asistida], widths=0.4, showfliers=False)
    ax.set_xticks([1, 2])
    ax.set_xticklabels(["Manual", "Asistida"])
    for _, m, a in pares:
        ax.plot([1, 2], [m, a], color="#888888", alpha=0.6, linewidth=0.8, marker="o", markersize=3)
    ax.set_ylabel("Minutos por trámite")
    ax.set_title(f"Tiempo por trámite, mismos trámites (n = {len(pares)})")
    fig.tight_layout()
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def _p(x, dec=2):
    return "—" if x is None else f"{x:.{dec}f}".replace(".", ",")


def informe_md(tiempos, sus, orden=None, declarado=None, figura=None, por_gestor=None):
    s = ["# Tiempos y usabilidad (M4)", ""]
    s += ["## Tiempos: manual frente a asistida", ""]
    if not tiempos.get("suficiente"):
        s += [f"No hay datos suficientes: {tiempos['n']} trámites con las dos vías. Se necesitan al menos 2 para una comparación "
              "pareada, y muchos más para concluir algo. Falta cronometrar los mismos trámites por las dos vías.", ""]
    else:
        w = tiempos["wilcoxon"]
        ic = tiempos["mediana_diferencia_ic"]
        s += [f"- Trámites pareados: {tiempos['n']} (sin las dos vías: {tiempos['trámites_con_una_sola_via']}).",
              f"- Pares excluidos (anotados con «excluido» en las observaciones): {tiempos.get('pares_excluidos', 0)}.",
              f"- Mediana manual: {_p(tiempos['mediana_manual'])} min; mediana asistida: {_p(tiempos['mediana_asistida'])} min.",
              f"- Mediana de la diferencia (manual − asistida): {_p(tiempos['mediana_diferencia'])} min, intervalo bootstrap del 95 % "
              f"{_p(ic[0])} a {_p(ic[1])}.",
              f"- Proporción de trámites en que la asistida ahorra tiempo: {_p(100 * tiempos['proporcion_que_ahorra'], 0)} %.",
              f"- Wilcoxon de rangos con signo ({w['metodo']}): W+ = {_p(w['w_mas'], 1)}, n = {w['n']}, p = {_p(w['p'], 4)}; "
              f"tamaño del efecto r = {_p(w['r'])}.", ""]
        s += ["### Potencia (aproximada)", "",
              f"Con n = {tiempos['n']} y una desviación de las diferencias de {_p(tiempos['desviacion_diferencias'])} min, la diferencia "
              f"mínima detectable (α = 0,05, potencia 0,80) es de {_p(tiempos['diferencia_minima_detectable'])} min. "
              + ("La diferencia observada la supera." if tiempos["n_alcanza"] else
                 "**El n no alcanza**: la diferencia observada es menor que la mínima detectable, así que un resultado no significativo "
                 "no dice que no haya diferencia."), ""]
        if figura:
            s += [f"![Tiempos pareados]({os.path.basename(figura)})", ""]
    if declarado:
        s += ["### Línea base medida frente a la declarada", "",
              f"Mediana medida de la vía manual: {_p(declarado['mediana_medida'])} min; declarada: {_p(declarado['declarado'][0], 0)} a "
              f"{_p(declarado['declarado'][1], 0)} min. " + ("Está dentro del rango declarado." if declarado["dentro_del_rango"] else
              f"Está {_p(abs(declarado['diferencia_con_el_piso']))} min {'por encima' if declarado['diferencia_con_el_piso'] > 0 else 'por debajo'} del piso del rango."), ""]
    if orden:
        s += ["### Orden de las dos vías", "",
              f"{orden['n']} trámites con orden registrado: la manual primero en {orden['manual_primero']} y la asistida primero en "
              f"{orden['asistida_primero']} ({'balanceado' if orden['balanceado'] else 'NO balanceado: el aprendizaje puede estar sesgando la comparación'}). "
              f"Mediana de la diferencia con la manual primero: {_p(orden['mediana_dif_manual_primero'])} min; con la asistida primero: "
              f"{_p(orden['mediana_dif_asistida_primero'])} min.", ""]
    if por_gestor and por_gestor.get("suficiente"):
        g = por_gestor
        bajo, alto = g["ic_por_gestor"]
        s += ["## Sensibilidad por gestor", "",
              f"- Gestores con al menos un par: {g['n_gestores']} (pares por gestor: de {g['pares_por_gestor'][0]} a "
              f"{g['pares_por_gestor'][1]}).",
              f"- Gestores cuya mediana de la diferencia es positiva (la asistida ahorra tiempo): {g['con_mediana_positiva']} de "
              f"{g['n_gestores']}. Rango de las medianas por gestor: {_p(g['mediana_minima'])} a {_p(g['mediana_maxima'])} min.",
              f"- Mediana de la diferencia con todos los pares: {_p(g['mediana_agrupada'])} min; intervalo bootstrap que remuestrea "
              f"gestores en vez de pares: {_p(bajo)} a {_p(alto)} min.",
              "- Los pares de un mismo gestor no son independientes y hay pocos gestores: el intervalo es inestable y el resultado "
              "vale para estos gestores; no se generaliza a otros.", ""]
    s += ["## Usabilidad (SUS)", ""]
    if not sus.get("n"):
        s += ["No hay respuestas completas del SUS.", ""]
    else:
        s += [f"- Analistas que respondieron: n = {sus['n']}.",
              f"- Puntaje medio: {_p(sus['media'], 1)} (mediana {_p(sus['mediana'], 1)}), intervalo bootstrap del 95 % "
              f"{_p(sus['ic'][0], 1)} a {_p(sus['ic'][1], 1)}." if sus["ic"][0] is not None else f"- Puntaje: {_p(sus['media'], 1)}.",
              f"- Referencia: {sus['referencia']}. Por encima de la referencia: {sus['por_encima_de_la_referencia']} de {sus['n']}."]
        if sus["wilcoxon_contra_referencia"]:
            w = sus["wilcoxon_contra_referencia"]
            s.append(f"- Wilcoxon contra la referencia ({w['metodo']}): p = {_p(w['p'], 4)}. Con n = {sus['n']} este contraste tiene muy poca potencia.")
        if sus["respondieron_preferencia"]:
            s.append(f"- Prefieren cargar archivos a interpretar un formulario: {sus['prefieren_cargar_archivos']} de {sus['respondieron_preferencia']}.")
        s.append("")
    s += ["## Notas", "",
          "- Cada diferencia es de un par de trámites gemelos (equivalentes, hechos por el mismo gestor, uno por cada vía): no se "
          "comparan medianas de trámites distintos. Con el diseño cruzado, la velocidad propia del gestor se cancela en la diferencia.",
          "- El tiempo asistido incluye la ejecución del prototipo y la revisión humana. Hasta dónde llega (paquetes revisados o "
          "formulario guardado) lo define el protocolo y debe declararse junto al resultado; no incluye la carga en el ERP.",
          "- Con n pequeño, el intervalo importa más que el valor p."]
    return "\n".join(s) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("verificacion")
    parser.add_argument("--declarado", nargs=2, type=float, metavar=("BAJO", "ALTO"), help="rango declarado en minutos (por ejemplo 14 16)")
    parser.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "oe4_tiempos_sus.md"))
    parser.add_argument("--figura", default=None, help="PNG de las cajas pareadas (por defecto, junto al informe)")
    args = parser.parse_args(argv)
    datos = oe4.cargar_verificacion(args.verificacion)
    try:
        tiempos = analizar_tiempos(datos["Tiempos"])
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    figura = None
    if tiempos.get("suficiente"):
        figura = args.figura or os.path.splitext(args.salida)[0] + ".png"
        dibujar_figura(tiempos["pares"], figura)
    declarado = comparar_con_declarado([m for _, m, _ in tiempos.get("pares", [])], tuple(args.declarado) if args.declarado else None)
    texto = informe_md(tiempos, analizar_sus(datos["SUS"]), analizar_orden(datos["Tiempos"]), declarado, figura,
                       analizar_por_gestor(datos["Tiempos"]))
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(texto)
    print(f"Informe escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
