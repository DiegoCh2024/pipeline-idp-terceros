# -*- coding: utf-8 -*-
"""
Guarda en resultados/entorno.json las versiones con las que se corre una evaluación: Python, cada paquete del proyecto,
Tesseract (con sus idiomas) y poppler (T8 del plan de cierre de brechas).

Una evaluación sin este archivo no es reproducible: el resultado del OCR cambia con la versión de Tesseract y con los
idiomas instalados. El cuaderno lo registra en su primera celda; este script lo hace desde la línea de comandos.

Uso:
    python scripts/registrar_entorno.py                          # resultados/entorno.json
    python scripts/registrar_entorno.py ruta/entorno.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from idp_terceros.entorno import registrar_entorno  # noqa: E402


def main(argv):
    ruta = argv[1] if len(argv) > 1 else os.path.join("resultados", "entorno.json")
    datos = registrar_entorno(ruta)
    print(f"Entorno registrado en {ruta}")
    print(json.dumps({"python": datos["python"], "tesseract": datos["tesseract"]["version"], "poppler": datos["poppler"]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
