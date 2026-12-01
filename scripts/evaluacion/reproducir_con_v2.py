# -*- coding: utf-8 -*-
"""
Reproduce con la versión 2 del prototipo dos resultados que se calcularon antes de congelar la versión 1:

  - Tabla K1, casos sembrados de los paquetes de salida (semilla 11; registrados el 9 de octubre de 2026 en
    docs/resultados_sembrados/casos_sembrados_semilla11.json), con scripts/casos_sembrados.py;
  - Tablas M1 y M2, puntaje de extracción de documentos sintéticos (semilla 41; registradas en
    docs/umbral-aprobacion-automatica.md el 10 al 12 de octubre), con scripts/distribucion_score.py.

Exige que src/, config/ y el cuaderno coincidan con la etiqueta `evaluacion-congelada-v2`. Son corridas deterministas con
datos sintéticos, no mediciones nuevas con personas. Escribe resultados/reproduccion_v2.json y .md.

Uso:
    python scripts/evaluacion/reproducir_con_v2.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K1_REGISTRADO = os.path.join(RAIZ, "docs", "resultados_sembrados", "casos_sembrados_semilla11.json")
ETIQUETA = "evaluacion-congelada-v2"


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
    r = subprocess.run(["git", "-C", RAIZ, "diff", "--quiet", ETIQUETA, "--", "src", "config",
                        "Pipeline_IDP_Terceros.ipynb"])
    return r.returncode == 0


def main():
    if not _congelado():
        print(f"El código no coincide con la etiqueta {ETIQUETA}: no se reproduce nada.")
        return 2
    commit = subprocess.run(["git", "-C", RAIZ, "rev-parse", "--short", f"{ETIQUETA}^{{commit}}"], capture_output=True,
                            text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "casos_sembrados.py"), "--semilla", "11",
                        "--limpios", "200", "--por-defecto", "25", "--salida", tmp], cwd=RAIZ, check=True,
                       capture_output=True)
        nuevo = json.load(open(os.path.join(tmp, next(f for f in os.listdir(tmp) if f.endswith(".json"))),
                               encoding="utf-8"))
    registrado = json.load(open(K1_REGISTRADO, encoding="utf-8"))
    puntaje = subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "distribucion_score.py")], cwd=RAIZ,
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout
    r = {"version": ETIQUETA, "commit": commit, "k1_identico": k1_igual(registrado, nuevo),
         "k1_resumen_v2": nuevo.get("resumen"), "puntaje_v2": leer_puntaje(puntaje)}
    carpeta = os.path.join(RAIZ, "resultados")
    with open(os.path.join(carpeta, "reproduccion_v2.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    lineas = ["# Reproducción con la versión 2 de resultados calculados antes de congelar la versión 1", "",
              f"Versión: `{ETIQUETA}` ({commit}). Corridas deterministas con datos sintéticos; no son mediciones nuevas.", "",
              f"- Tabla K1 (casos sembrados, semilla 11): los agregados reproducidos con la versión 2 "
              f"{'coinciden exactamente' if r['k1_identico'] else 'NO coinciden'} con los registrados el 9 de octubre "
              f"(`docs/resultados_sembrados/casos_sembrados_semilla11.json`).",
              "- Tablas M1 y M2 (puntaje, semilla 41), con la versión 2:", ""]
    lineas += [f"  - {k}: {v}" for k, v in r["puntaje_v2"].items()]
    with open(os.path.join(carpeta, "reproduccion_v2.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    print("\n".join(lineas))
    return 0 if r["k1_identico"] else 1


if __name__ == "__main__":
    sys.exit(main())
