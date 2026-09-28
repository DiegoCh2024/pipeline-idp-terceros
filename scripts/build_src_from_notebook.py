# -*- coding: utf-8 -*-
"""
Regenera los módulos importables de src/idp_terceros a partir de las celdas de
código del notebook Modulo2_Extraccion_RUT.ipynb.

El notebook sigue siendo la fuente de verdad (así se puede seguir editando y
corriendo directamente en Colab); este script solo "exporta" las mismas
celdas a archivos .py planos para que scripts/tests puedan importarlas sin
depender de Jupyter. Ejecutar después de cualquier cambio en el notebook:

    python scripts/build_src_from_notebook.py
"""
import io
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_PATH = os.path.join(RAIZ, "Modulo2_Extraccion_RUT.ipynb")
SRC_DIR = os.path.join(RAIZ, "src", "idp_terceros")

CABECERA = (
    "# -*- coding: utf-8 -*-\n"
    "# ARCHIVO GENERADO — no editar a mano.\n"
    "# Fuente: Modulo2_Extraccion_RUT.ipynb (celdas {celdas})\n"
    "# Regenerar con: python scripts/build_src_from_notebook.py\n\n"
)

MODULOS = {
    "rut.py": {
        "celdas": [4, 6, 8, 10, 12, 14, 16, 18, 20],
        "imports_extra": "",
    },
    "camara_comercio.py": {
        "celdas": [29, 31, 33, 35, 37],
        "imports_extra": "import re\nfrom datetime import datetime, timedelta\n\n",
    },
    "certificacion_bancaria.py": {
        "celdas": [46, 48, 50, 52],
        "imports_extra": "import re\nfrom datetime import datetime, timedelta\n\n",
    },
    "modulo1.py": {
        "celdas": [58, 60, 62],
        "imports_extra": "import re\nfrom datetime import datetime, timedelta\n\n",
    },
    "modulo3.py": {
        "celdas": [71, 73, 75],
        "imports_extra": "import re\nfrom rapidfuzz import fuzz\n\n",
    },
    "modulo4.py": {
        "celdas": [81, 83, 85],
        "imports_extra": "from .modulo3 import normalizar_texto_comparacion\n\n",
    },
    "modulo5.py": {
        "celdas": [91, 93, 95, 97, 99, 101],
        "imports_extra": "",
    },
    "modulo6.py": {
        "celdas": [107, 109],
        "imports_extra": "",
    },
}


def celda_fuente(nb, indice):
    return "".join(nb["cells"][indice]["source"])


def main():
    with io.open(NB_PATH, encoding="utf-8") as f:
        nb = json.load(f)

    os.makedirs(SRC_DIR, exist_ok=True)
    init_path = os.path.join(SRC_DIR, "__init__.py")
    if not os.path.exists(init_path):
        io.open(init_path, "w", encoding="utf-8").close()

    for nombre_archivo, cfg in MODULOS.items():
        celdas = cfg["celdas"]
        cuerpo = cfg["imports_extra"] + "\n\n".join(
            celda_fuente(nb, i) for i in celdas
        )
        contenido = CABECERA.format(celdas=", ".join(str(c) for c in celdas)) + cuerpo
        ruta = os.path.join(SRC_DIR, nombre_archivo)
        with io.open(ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
            if not contenido.endswith("\n"):
                f.write("\n")
        print(f"generado: src/idp_terceros/{nombre_archivo} ({len(celdas)} celdas)")


if __name__ == "__main__":
    main()
