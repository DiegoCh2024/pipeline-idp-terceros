# -*- coding: utf-8 -*-
"""
Copia la tabla de tarifas del ICA de Bogotá (src/idp_terceros/datos/tarifas_ica_bogota.json) dentro del cuaderno.

El cuaderno se ejecuta en Colab sin el repositorio, así que no puede leer ese archivo. Esta celda lleva una copia que
`consultar_ica_bogota` usa cuando existe. Una prueba (tests/test_cuaderno_autonomo.py) verifica que la copia coincide
con el archivo; si se regenera la tabla con scripts/generar_tarifas_ica.py, hay que correr este script de nuevo.

Uso:
    python scripts/embeber_tarifas_en_cuaderno.py
"""
import io
import json
import os
import sys
import uuid

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUADERNO = os.path.join(RAIZ, "Modulo2_Extraccion_RUT.ipynb")
TARIFAS = os.path.join(RAIZ, "src", "idp_terceros", "datos", "tarifas_ica_bogota.json")
MARCA = "TARIFAS_ICA_BOGOTA_EMBEBIDAS"
ANTES_DE = "### 16.3 Paquetes de salida"  # la celda se inserta justo antes de esta, y antes de la interfaz

ENCABEZADO = '''# =====================================================================
# DATOS EMBEBIDOS — tarifas del ICA de Bogotá
# =====================================================================
# El cuaderno corre en Colab sin el repositorio, así que no puede leer
# src/idp_terceros/datos/tarifas_ica_bogota.json. Esta celda lleva una copia (generada con
# scripts/embeber_tarifas_en_cuaderno.py) y una prueba verifica que coincide con el archivo.
import json as _json_embebido
'''


def codigo_celda():
    with open(TARIFAS, encoding="utf-8") as f:
        datos = json.load(f)
    compacto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return ENCABEZADO + f"{MARCA} = _json_embebido.loads({compacto!r})\n"


def main():
    with io.open(CUADERNO, encoding="utf-8", newline="") as f:
        nb = json.loads(f.read())
    celdas = nb["cells"]
    codigo = codigo_celda()
    existente = [i for i, c in enumerate(celdas) if c["cell_type"] == "code" and MARCA + " =" in "".join(c["source"])]
    if existente:
        celdas[existente[0]]["source"] = [codigo]
        accion = f"actualizada en la celda {existente[0]}"
    else:
        destino = next(i for i, c in enumerate(celdas) if "".join(c["source"]).startswith(ANTES_DE))
        celda = {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": [codigo]}
        if "id" in celdas[destino]:
            celda["id"] = uuid.uuid4().hex[:8]
        celdas.insert(destino, celda)
        accion = f"insertada en la celda {destino}: los índices posteriores se corren una posición"
    with io.open(CUADERNO, "w", encoding="utf-8", newline="") as f:
        f.write((json.dumps(nb, ensure_ascii=False, indent=1) + "\n").replace("\n", "\r\n"))
    print("Tabla del ICA", accion)


if __name__ == "__main__":
    sys.exit(main())
