# -*- coding: utf-8 -*-
"""
Reproduce con la versión 1 del prototipo (etiqueta `evaluacion-congelada`, la de la medición de tiempos) dos resultados que se
calcularon antes de congelarla (revisión de la asesora, R20: la tesis se sostiene solo con la versión 1):

  - Tabla K1, casos sembrados de los paquetes de salida (semilla 11; registrados el 9 de octubre de 2026 en
    docs/resultados_sembrados/casos_sembrados_semilla11.json), con scripts/casos_sembrados.py;
  - Tablas M1 y M2, puntaje de extracción de documentos sintéticos (semilla 41; registradas en
    docs/umbral-aprobacion-automatica.md el 10 al 12 de octubre), con scripts/distribucion_score.py.

Los dos programas se corren tal como quedaron en la copia del código de la versión 1 (IDP_CODIGO, que prepara con_version_1.py),
con el prototipo de esa copia. Son corridas deterministas con datos sintéticos, no mediciones nuevas. Escribe
resultados/reproduccion_v1.json y .md.

Uso:
    python scripts/evaluacion/con_version_1.py scripts/evaluacion/reproducir_con_v1.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODIGO = os.environ.get("IDP_CODIGO") or RAIZ
K1_REGISTRADO = os.path.join(RAIZ, "docs", "resultados_sembrados", "casos_sembrados_semilla11.json")
ETIQUETA = "evaluacion-congelada"
SALIDA = os.path.join(RAIZ, "resultados", "reproduccion_v1")


def script_del_codigo(nombre):
    """Ruta del programa en la copia del código evaluado (con su propio src/)."""
    return os.path.join(CODIGO, "scripts", nombre)


def k1_igual(registrado, nuevo):
    """Los agregados de los casos sembrados (resumen y detección por defecto) coinciden."""
    return all(registrado.get(k) == nuevo.get(k) for k in ("resumen", "por_defecto"))


def leer_puntaje(texto):
    """Lee las líneas que imprime scripts/distribucion_score.py."""
    salida = {}
    for linea in texto.splitlines():
        m = re.match(r"\s*(.+?): n=(\d+) mínimo=([\d.]+) mediana=([\d.]+) máximo=([\d.]+) \| >= 95: (\d+) \| >= 92: (\d+)",
                     linea)
        if m:
            salida[m.group(1)] = {"n": int(m.group(2)), "minimo": float(m.group(3)), "mediana": float(m.group(4)),
                                  "maximo": float(m.group(5)), "ge_95": int(m.group(6)), "ge_92": int(m.group(7))}
            continue
        m = re.match(r"\s*(.+?): mediana=([\d.]+) \| aprobarían solos: (\d+) de (\d+)", linea)
        if m:
            salida[m.group(1)] = {"mediana": float(m.group(2)), "aprobarian_solos": int(m.group(3)), "de": int(m.group(4))}
    return salida


def _congelado():
    r = subprocess.run(["git", "-C", CODIGO, "diff", "--quiet", ETIQUETA, "--", "src", "config", "Pipeline_IDP_Terceros.ipynb"])
    return r.returncode == 0


def main():
    if not _congelado():
        print(f"El código no coincide con la etiqueta {ETIQUETA}: no se reproduce nada. "
              "Córralo con scripts/evaluacion/con_version_1.py.")
        return 2
    commit = subprocess.run(["git", "-C", CODIGO, "rev-parse", "--short", f"{ETIQUETA}^{{commit}}"], capture_output=True,
                            text=True, check=True).stdout.strip()
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, script_del_codigo("casos_sembrados.py"), "--semilla", "11", "--limpios", "200",
                        "--por-defecto", "25", "--salida", tmp], cwd=CODIGO, check=True, capture_output=True, env=entorno)
        nuevo = json.load(open(os.path.join(tmp, next(f for f in os.listdir(tmp) if f.endswith(".json"))), encoding="utf-8"))
    registrado = json.load(open(K1_REGISTRADO, encoding="utf-8"))
    puntaje = subprocess.run([sys.executable, script_del_codigo("distribucion_score.py")], cwd=CODIGO, capture_output=True,
                             text=True, encoding="utf-8", check=True, env=entorno).stdout
    r = {"version": ETIQUETA, "commit": commit, "k1_identico": k1_igual(registrado, nuevo),
         "k1_resumen": nuevo.get("resumen"), "puntaje": leer_puntaje(puntaje)}
    with open(SALIDA + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    lineas = ["# Reproducción con la versión 1 de resultados calculados antes de congelarla", "",
              f"Versión: `{ETIQUETA}` ({commit}), la de la medición de tiempos. Corridas deterministas con datos sintéticos; no "
              "son mediciones nuevas.", "",
              f"- Tabla K1 (casos sembrados, semilla 11): los agregados reproducidos con la versión 1 "
              f"{'coinciden exactamente' if r['k1_identico'] else 'NO coinciden'} con los registrados el 9 de octubre "
              f"(`docs/resultados_sembrados/casos_sembrados_semilla11.json`).",
              "- Tablas M1 y M2 (puntaje, semilla 41), con la versión 1:", ""]
    lineas += [f"  - {k}: {v}" for k, v in r["puntaje"].items()]
    with open(SALIDA + ".md", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lineas) + "\n")
    print("\n".join(lineas))
    return 0 if r["k1_identico"] else 1


if __name__ == "__main__":
    sys.exit(main())
