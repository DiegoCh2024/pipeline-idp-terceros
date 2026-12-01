# -*- coding: utf-8 -*-
"""
Casos sembrados de la semilla 11: denominadores y el caso parcial no detectado (revisión de la asesora, R14; comentario 111).

Verifica, sin tocar el prototipo:
  1. que los cuatro denominadores del resumen (casos limpios, detectables, parcialmente detectables e indetectables por diseño)
     son los del JSON publicado en docs/resultados_sembrados/;
  2. que el conjunto reconstruido con casos_sembrados.construir_conjunto(11, 200, 25) coincide caso a caso con el CSV publicado
     (identificador y defecto);
  3. que cada caso parcial (T03, un dígito cambiado; T04, dos dígitos contiguos transpuestos) no detectado es una coincidencia de
     residuos del módulo 11 de la DIAN: el NIT alterado tiene residuo 1 o 10 y el original el otro, y ambos dan el dígito 1.
También comprueba que ningún peso de la DIAN, ni la diferencia de dos pesos contiguos, es múltiplo de 11: un dígito cambiado o una
transposición siempre cambian el residuo, de modo que la única forma de conservar el dígito de verificación es el par {1, 10}.

El informe no muestra NIT, solo residuos y dígitos.

Uso:
    python scripts/evaluacion/verificar_caso_dv.py [--salida resultados/casos_sembrados_dv]   (escribe .md y .json)
"""
import argparse
import copy
import csv
import importlib.util
import io
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SEMBRADOS = os.path.join(RAIZ, "docs", "resultados_sembrados")
PESOS = [3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71]   # DIAN, de derecha a izquierda (idp_terceros.rut)
DENOMINADORES = {"casos_limpios": 200, "casos_detectables": 750, "casos_parcialmente_detectables": 50,
                 "casos_indetectables_por_diseno": 75}


def residuo(nit):
    """Residuo módulo 11 de la suma ponderada de la DIAN (NIT sin el dígito de verificación)."""
    nit = str(nit).zfill(15)[-15:]
    return sum(int(d) * p for d, p in zip(reversed(nit), PESOS)) % 11


def dv_de_residuo(r):
    """Dígito de verificación de un residuo: 0 y 1 quedan igual; los demás, 11 menos el residuo (10 da 1, como 1)."""
    return r if r in (0, 1) else 11 - r


def _cargar_casos_sembrados():
    spec = importlib.util.spec_from_file_location("casos_sembrados_dv", os.path.join(RAIZ, "scripts", "casos_sembrados.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def reconstruir(semilla=11, n_limpios=200, n_por_defecto=25):
    """Conjunto de la semilla con el NIT de cada caso parcial antes del defecto (no consume el generador aleatorio)."""
    cs = _cargar_casos_sembrados()
    parciales = {d["id"] for d in cs.DEFECTOS if d["parcial"]}
    originales = []
    envueltos = {}
    for d in cs.DEFECTOS:
        if d["id"] in parciales:
            original = d["aplicar"]

            def envuelto(spec, rng, _f=original):
                originales.append((spec["nit"], spec["dv"]))
                return _f(spec, rng)
            envueltos[d["id"]] = original
            d["aplicar"] = envuelto
    try:
        casos = cs.construir_conjunto(semilla, n_limpios, n_por_defecto)
    finally:
        for d in cs.DEFECTOS:
            if d["id"] in envueltos:
                d["aplicar"] = envueltos[d["id"]]
    parciales_casos = [c for c in casos if c["defecto"] in parciales]
    if len(parciales_casos) != len(originales):
        raise RuntimeError("no se registró el NIT original de todos los casos parciales")
    for c, (nit, dv) in zip(parciales_casos, originales):
        c["_nit_original"], c["_dv_original"] = nit, dv
    return casos, parciales


def verificar(semilla=11):
    with io.open(os.path.join(SEMBRADOS, f"casos_sembrados_semilla{semilla}.json"), encoding="utf-8") as f:
        resumen = json.load(f)["resumen"]
    with io.open(os.path.join(SEMBRADOS, f"casos_sembrados_semilla{semilla}.csv"), encoding="utf-8") as f:
        filas = {r["id"]: r for r in csv.DictReader(f)}
    casos, parciales = reconstruir(semilla, resumen["casos_limpios"], 25)

    denominadores = {k: {"json": resumen[k], "esperado": v, "coincide": resumen[k] == v} for k, v in DENOMINADORES.items()}
    mismos_casos = (len(casos) == len(filas)
                    and all(c["id"] in filas and (filas[c["id"]]["defecto"] or None) == c["defecto"] for c in casos))

    detalle = []
    for c in casos:
        if c["defecto"] not in parciales:
            continue
        r0, r1 = residuo(c["_nit_original"]), residuo(c["spec"]["nit"])
        detalle.append({"id": c["id"], "defecto": c["defecto"], "detectado": filas[c["id"]]["detectado"] == "True",
                        "residuo_original": r0, "dv_original": int(c["_dv_original"]), "residuo_alterado": r1,
                        "dv_alterado": dv_de_residuo(r1), "dv_conservado": dv_de_residuo(r1) == int(c["_dv_original"])})
    no_detectados = [d for d in detalle if not d["detectado"]]
    return {
        "semilla": semilla,
        "denominadores": denominadores,
        "conjunto_coincide_con_el_csv": mismos_casos,
        "pesos_sin_multiplos_de_11": all(p % 11 for p in PESOS),
        "diferencias_contiguas_sin_multiplos_de_11": all((PESOS[i + 1] - PESOS[i]) % 11 for i in range(len(PESOS) - 1)),
        "parciales": len(detalle),
        "parciales_detectados": sum(d["detectado"] for d in detalle),
        "parciales_con_dv_conservado": sum(d["dv_conservado"] for d in detalle),
        "detectados_con_dv_distinto": all(not d["dv_conservado"] for d in detalle if d["detectado"]),
        "no_detectados": no_detectados,
        "no_detectados_son_par_1_10": all({d["residuo_original"], d["residuo_alterado"]} == {1, 10} for d in no_detectados),
    }


def informe_md(r):
    si = lambda b: "sí" if b else "no"  # noqa: E731
    nombres = {"casos_limpios": "Casos limpios", "casos_detectables": "Defectos detectables",
               "casos_parcialmente_detectables": "Defectos detectables solo en parte",
               "casos_indetectables_por_diseno": "Defectos no detectables por diseño"}
    t = [f"# Casos sembrados (semilla {r['semilla']}): denominadores y caso no detectado", "",
         "Verificación del resumen publicado en docs/resultados_sembrados/ y del conjunto reconstruido con el mismo generador. "
         "Sin NIT: solo residuos módulo 11 y dígitos de verificación.", "",
         "## Denominadores", "", "| Grupo | JSON | Esperado | Coincide |", "|---|---|---|---|"]
    for k, v in r["denominadores"].items():
        t.append(f"| {nombres[k]} | {v['json']} | {v['esperado']} | {si(v['coincide'])} |")
    t += ["", f"El conjunto reconstruido coincide caso a caso con el CSV publicado: {si(r['conjunto_coincide_con_el_csv'])}.", "",
          "## Defectos parciales (T03 y T04)", "",
          f"- Casos: {r['parciales']}; detectados: {r['parciales_detectados']}; con el dígito de verificación conservado: "
          f"{r['parciales_con_dv_conservado']}.",
          f"- Todos los detectados tienen un dígito distinto del original: {si(r['detectados_con_dv_distinto'])}.",
          f"- Ningún peso de la DIAN es múltiplo de 11: {si(r['pesos_sin_multiplos_de_11'])}; ninguna diferencia de pesos contiguos "
          f"lo es: {si(r['diferencias_contiguas_sin_multiplos_de_11'])}. Un dígito cambiado o una transposición siempre cambian el "
          "residuo, así que el dígito solo se conserva si los residuos son 1 y 10.", "",
          "| Caso | Defecto | Residuo original | Dígito original | Residuo alterado | Dígito alterado |", "|---|---|---|---|---|---|"]
    for d in r["no_detectados"]:
        t.append(f"| {d['id']} | {d['defecto']} | {d['residuo_original']} | {d['dv_original']} | {d['residuo_alterado']} | "
                 f"{d['dv_alterado']} |")
    t += ["", f"Los casos no detectados son el par de residuos 1 y 10: {si(r['no_detectados_son_par_1_10'])}. Es un límite del "
          "control de la DIAN, no una falla de la implementación: cualquier alteración que lleve el residuo de 1 a 10, o de 10 a 1, "
          "conserva el dígito 1.", ""]
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--semilla", type=int, default=11)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "casos_sembrados_dv"))
    args = ap.parse_args(argv)
    r = verificar(args.semilla)
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    print(informe_md(r))
    ok = (all(v["coincide"] for v in r["denominadores"].values()) and r["conjunto_coincide_con_el_csv"]
          and r["no_detectados_son_par_1_10"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
