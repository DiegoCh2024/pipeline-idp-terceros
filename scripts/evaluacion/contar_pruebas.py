# -*- coding: utf-8 -*-
"""
Cuenta las pruebas automáticas por destino (D-07 de la ronda 5): las de los módulos del prototipo (archivos de prueba que
importan idp_terceros) y las de los scripts de evaluación, con las de punta a punta aparte. No mide cobertura: el entorno no
tiene coverage ni pytest-cov instalados.

Uso:
    python scripts/evaluacion/contar_pruebas.py [--salida resultados/pruebas_automaticas.md]
"""
import argparse
import collections
import glob
import io
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DE_PUNTA_A_PUNTA = {"tests/test_flujo_exentos.py": "flujo de vinculación de punta a punta",
                    "tests/test_cuaderno_autonomo.py": "cuaderno completo sin el repositorio"}


def contar():
    salida = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=RAIZ, capture_output=True,
                            text=True, encoding="utf-8", errors="ignore").stdout
    pruebas = [l.split("::")[0].replace("\\", "/") for l in salida.splitlines() if "::" in l]
    por_archivo = collections.Counter(pruebas)
    del_prototipo = {f.replace("\\", "/").replace(RAIZ.replace("\\", "/") + "/", "")
                     for f in glob.glob(os.path.join(RAIZ, "tests", "test_*.py"))
                     if "idp_terceros" in io.open(f, encoding="utf-8", errors="ignore").read()}
    proto = sum(v for k, v in por_archivo.items() if k in del_prototipo)
    return {"total": len(pruebas), "prototipo": proto, "evaluacion_y_otras": len(pruebas) - proto,
            "de_punta_a_punta": {DE_PUNTA_A_PUNTA[k]: por_archivo.get(k, 0) for k in DE_PUNTA_A_PUNTA}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "pruebas_automaticas.md"))
    a = ap.parse_args(argv)
    d = contar()
    texto = ["# Pruebas automáticas", "",
             f"- Total recolectado por pytest: {d['total']}.",
             f"- Sobre los módulos del prototipo (archivos que importan idp_terceros): {d['prototipo']}.",
             f"- Sobre los scripts de evaluación y otras herramientas: {d['evaluacion_y_otras']}.",
             "- De punta a punta, dentro de las del prototipo: "
             + "; ".join(f"{v} del {k}" for k, v in d["de_punta_a_punta"].items()) + ".",
             "- Cobertura: no se midió (el entorno no tiene coverage ni pytest-cov).", ""]
    io.open(a.salida, "w", encoding="utf-8", newline="\n").write("\n".join(texto))
    print("\n".join(texto))
    return 0


if __name__ == "__main__":
    sys.exit(main())
