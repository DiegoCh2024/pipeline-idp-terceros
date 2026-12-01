# -*- coding: utf-8 -*-
"""
Extracción de un kit con la versión 1 del prototipo (revisión de la asesora, R20).

Corre `scripts/evaluar_oe4.py extraer` tal como quedó en la copia del código de la versión 1 (IDP_CODIGO, que prepara
con_version_1.py), con el prototipo de esa copia. Las rutas se pasan absolutas, así que la hoja, los PDF y las salidas son los
de este repositorio. Antes de correr comprueba que la copia es la de la etiqueta `evaluacion-congelada`.

Uso:
    python scripts/evaluacion/con_version_1.py scripts/evaluacion/extraer_kit.py HOJA.xlsx CARPETA_PDF CARPETA_SALIDAS
"""
import argparse
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODIGO = os.environ.get("IDP_CODIGO") or RAIZ
ETIQUETA = "evaluacion-congelada"


def _congelado():
    r = subprocess.run(["git", "-C", CODIGO, "diff", "--quiet", ETIQUETA, "--", "src", "config", "Pipeline_IDP_Terceros.ipynb"])
    return r.returncode == 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hoja")
    ap.add_argument("pdfs")
    ap.add_argument("salidas")
    ap.add_argument("--sin-verificar", action="store_true", help="solo para las pruebas automáticas")
    args = ap.parse_args(argv)
    if not args.sin_verificar and not _congelado():
        print(f"El código de {CODIGO} no es el de la etiqueta {ETIQUETA}. Córralo con scripts/evaluacion/con_version_1.py.",
              file=sys.stderr)
        return 2
    programa = os.path.join(CODIGO, "scripts", "evaluar_oe4.py")
    rutas = [os.path.abspath(x) for x in (args.hoja, args.pdfs, args.salidas)]
    return subprocess.run([sys.executable, programa, "extraer", *rutas], cwd=CODIGO,
                          env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode


if __name__ == "__main__":
    sys.exit(main())
