# -*- coding: utf-8 -*-
"""
¿Los trámites del canal de excepción se concentran al cierre del mes? (M5 del plan de cierre de brechas, OE1)

El diagnóstico dice que el 38,3 % de los trámites del canal de excepción se inicia en los últimos siete días del mes, frente al 23 % que se
esperaría si se repartieran de manera uniforme. Ese 23 % es un valor fijo; aquí se calcula con los días reales de cada mes y se
contrasta con una prueba, no solo se compara.

Para cada mes se miden dos ventanas:
  - los últimos 7 días calendario;
  - desde el quinto día hábil contado desde el final del mes (calendario colombiano de festivos) hasta el último día.
La proporción esperada bajo uniformidad es la fracción de días calendario del mes que cubre la ventana.

Pruebas, con todos los meses juntos:
  - binomial exacta con una probabilidad distinta por mes (Poisson-binomial), porque la proporción esperada cambia con los días
    del mes;
  - chi-cuadrado de bondad de ajuste sobre «dentro de la ventana» y «fuera», con las cuentas esperadas de cada mes;
  - intervalo de Wilson de la proporción observada.
Supuestos: cada trámite es una observación independiente, y la hipótesis nula es que la fecha de inicio es uniforme sobre los
días calendario del mes. Si las personas no trabajan sábados y domingos esa hipótesis es generosa con la concentración, y por eso
se reporta también la ventana de días hábiles.

Entrada: CSV con una columna de fecha de inicio por trámite (por defecto `fecha_inicio`; AAAA-MM-DD o DD/MM/AAAA).

Uso:
    python scripts/evaluacion/analizar_concentracion.py inicios.csv [--columna fecha_inicio] [--filtro flujo=gestion_interna]
        [--salida resultados/oe1_concentracion.md]
"""
import argparse
import csv
import importlib.util
import io
import os
import sys
from collections import Counter
from datetime import date, datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


est = _cargar("estadistica", os.path.join(AQUI, "estadistica.py"))
cal = _cargar("calendario_colombia", os.path.join(AQUI, "calendario_colombia.py"))

VENTANAS = {"ultimos_7_dias": "Últimos 7 días calendario", "ultimos_5_habiles": "Últimos 5 días hábiles (hasta el fin de mes)"}
MESES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def leer_fechas(ruta, columna="fecha_inicio", filtro=None):
    """Fechas de inicio del CSV; informa todas las filas que no se pueden leer."""
    fechas, problemas = [], []
    with io.open(ruta, encoding="utf-8", newline="") as f:
        for n, fila in enumerate(csv.DictReader(f), 2):
            if filtro and str(fila.get(filtro[0], "")).strip() != filtro[1]:
                continue
            texto = str(fila.get(columna, "")).strip()
            for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S"):
                try:
                    fechas.append(datetime.strptime(texto, formato).date())
                    break
                except ValueError:
                    continue
            else:
                problemas.append(f"fila {n}: no se puede leer la fecha {texto!r}")
    if problemas:
        raise ValueError("Fechas ilegibles:\n  - " + "\n  - ".join(problemas[:20]) + (f"\n  ... y {len(problemas) - 20} más" if len(problemas) > 20 else ""))
    return fechas


def ventana(anio, mes, clase):
    """(primer día de la ventana, último día del mes)."""
    ultimo = date(anio, mes, cal.dias_del_mes(anio, mes))
    if clase == "ultimos_7_dias":
        return ultimo - timedelta(days=6), ultimo
    return cal.inicio_de_los_ultimos_n_habiles(anio, mes, 5), ultimo


def esperada(anio, mes, clase):
    """Proporción de los días calendario del mes que cubre la ventana: lo que se esperaría con una distribución uniforme."""
    inicio, ultimo = ventana(anio, mes, clase)
    return ((ultimo - inicio).days + 1) / cal.dias_del_mes(anio, mes)


def analizar(fechas, remuestreos=0):
    """Resultados por mes y con todos los meses juntos, para cada ventana."""
    por_mes = Counter((f.year, f.month) for f in fechas)
    resultado = {"n": len(fechas), "meses": sorted(por_mes), "por_mes": {}, "global": {}, "por_dia_del_mes": Counter(f.day for f in fechas)}
    for clase in VENTANAS:
        filas, probabilidades, dentro_total = [], [], 0
        for (anio, mes) in sorted(por_mes):
            inicio, ultimo = ventana(anio, mes, clase)
            n_mes = por_mes[(anio, mes)]
            dentro = sum(1 for f in fechas if f.year == anio and f.month == mes and inicio <= f <= ultimo)
            p = esperada(anio, mes, clase)
            filas.append({"mes": f"{MESES[mes]} de {anio}", "n": n_mes, "dentro": dentro, "observada": dentro / n_mes, "esperada": p,
                          "esperados": n_mes * p, "dias_en_la_ventana": (ultimo - inicio).days + 1, "dias_del_mes": cal.dias_del_mes(anio, mes)})
            probabilidades += [p] * n_mes
            dentro_total += dentro
        n = len(fechas)
        esperados_dentro = sum(f["esperados"] for f in filas)
        chi = None
        if 0 < esperados_dentro < n:
            estadistico, gl, p_chi = est.chi_cuadrado_bondad([dentro_total, n - dentro_total], [esperados_dentro, n - esperados_dentro])
            chi = {"estadistico": estadistico, "gl": gl, "p": p_chi, "esperado_minimo": min(esperados_dentro, n - esperados_dentro)}
        resultado["por_mes"][clase] = filas
        resultado["global"][clase] = {
            "dentro": dentro_total, "n": n, "observada": dentro_total / n if n else None,
            "esperada": esperados_dentro / n if n else None, "esperados_dentro": esperados_dentro,
            "wilson": est.wilson(dentro_total, n),
            "p_binomial": est.poisson_binomial_p(probabilidades, dentro_total) if n else None,
            "chi": chi,
        }
    return resultado


def dibujar(resultado, ruta):
    """Trámites por día del mes y por mes."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4))
    dias = list(range(1, 32))
    a.bar(dias, [resultado["por_dia_del_mes"].get(d, 0) for d in dias], color="#3b6ea5")
    a.set_xlabel("Día del mes")
    a.set_ylabel("Trámites iniciados")
    a.set_title("Por día del mes")
    filas = resultado["por_mes"]["ultimos_7_dias"]
    b.bar(range(len(filas)), [f["n"] for f in filas], color="#3b6ea5")
    b.set_xticks(range(len(filas)))
    b.set_xticklabels([f["mes"].split(" de ")[0][:3] + " " + f["mes"][-2:] for f in filas], rotation=45)
    b.set_ylabel("Trámites iniciados")
    b.set_title("Por mes")
    fig.tight_layout()
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def _pct(x, dec=1):
    return "—" if x is None else f"{100 * x:.{dec}f} %".replace(".", ",")


def _p(x):
    if x is None:
        return "—"
    return "< 0,0001" if x < 0.0001 else f"{x:.4f}".replace(".", ",")


def informe_md(resultado, figura=None):
    s = ["# Concentración de trámites al cierre del mes (M5)", "",
         f"{resultado['n']} trámites en {len(resultado['meses'])} meses. La proporción esperada se calcula con los días reales de cada "
         "mes (no con un 23 % fijo): es la fracción de días calendario que cubre la ventana.", ""]
    for clase, titulo in VENTANAS.items():
        g = resultado["global"][clase]
        s += [f"## {titulo}", "",
              f"- Observado: {g['dentro']} de {g['n']} ({_pct(g['observada'])}), intervalo de Wilson del 95 % {_pct(g['wilson'][0])} a {_pct(g['wilson'][1])}.",
              f"- Esperado con una distribución uniforme: {_pct(g['esperada'])} ({g['esperados_dentro']:.1f} trámites).",
              f"- Prueba binomial exacta (una probabilidad por mes, bilateral): p = {_p(g['p_binomial'])}."]
        if g["chi"]:
            c = g["chi"]
            s.append(f"- Chi-cuadrado de bondad de ajuste: χ² = {c['estadistico']:.2f}, {c['gl']} gl, p = {_p(c['p'])}"
                     + ("" if c["esperado_minimo"] >= 5 else " (un esperado es menor que 5: la aproximación es poco fiable)") + ".")
        s += ["", "| Mes | Trámites | Dentro | Observada | Esperada | Días de la ventana / del mes |", "|---|---|---|---|---|---|"]
        for f in resultado["por_mes"][clase]:
            s.append(f"| {f['mes']} | {f['n']} | {f['dentro']} | {_pct(f['observada'])} | {_pct(f['esperada'])} | {f['dias_en_la_ventana']} / {f['dias_del_mes']} |")
        s.append("")
    if figura:
        s += [f"![Trámites por día del mes y por mes]({os.path.basename(figura)})", ""]
    s += ["## Supuestos", "",
          "- Cada trámite es una observación independiente; los de un mismo gestor o de una misma campaña no lo son del todo.",
          "- La hipótesis nula es una fecha de inicio uniforme sobre los días calendario del mes. Como sábados, domingos y festivos casi "
          "no se inician trámites, esa hipótesis favorece encontrar concentración al cierre: la ventana de días hábiles es la lectura más exigente.",
          "- Una concentración no es un efecto del cierre contable: es compatible con él, y habría que descartar campañas y plazos de otro origen."]
    return "\n".join(s) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("inicios")
    parser.add_argument("--columna", default="fecha_inicio")
    parser.add_argument("--filtro", help="columna=valor para quedarse solo con esas filas (por ejemplo flujo=gestion_interna)")
    parser.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "oe1_concentracion.md"))
    args = parser.parse_args(argv)
    filtro = tuple(args.filtro.split("=", 1)) if args.filtro else None
    fechas = leer_fechas(args.inicios, args.columna, filtro)
    if not fechas:
        print("No hay fechas que analizar.", file=sys.stderr)
        return 1
    resultado = analizar(fechas)
    figura = os.path.splitext(args.salida)[0] + ".png"
    dibujar(resultado, figura)
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(informe_md(resultado, figura))
    print(f"Informe escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
