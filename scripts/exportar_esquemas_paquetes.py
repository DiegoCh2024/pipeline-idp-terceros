# -*- coding: utf-8 -*-
"""
Exporta los contratos de datos (JSON Schema) de los paquetes de salida a docs/esquemas/, para que quien consuma
un paquete (consulta en listas restrictivas, carga al ERP) los lea sin abrir el código. La fuente de verdad es
src/idp_terceros/paquetes.py; este script solo la vuelca a archivos.

Uso:
    python scripts/exportar_esquemas_paquetes.py
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

from idp_terceros.paquetes import ESQUEMAS_PAQUETES  # noqa: E402

DESTINO = os.path.join(RAIZ, "docs", "esquemas")


def nombre_archivo(tipo):
    return f"paquete_{tipo}.schema.json"


def contenido(tipo):
    return json.dumps(ESQUEMAS_PAQUETES[tipo], ensure_ascii=False, indent=2, sort_keys=False) + "\n"


if __name__ == "__main__":
    os.makedirs(DESTINO, exist_ok=True)
    for tipo in ESQUEMAS_PAQUETES:
        with open(os.path.join(DESTINO, nombre_archivo(tipo)), "w", encoding="utf-8", newline="\n") as f:
            f.write(contenido(tipo))
        print("escrito:", os.path.join("docs", "esquemas", nombre_archivo(tipo)))
