# -*- coding: utf-8 -*-
"""
Convierte el listado oficial de actividades y tarifas del ICA de Bogotá (Secretaría Distrital de Hacienda,
enlazado desde su página de "Conceptos y tarifas asociadas a la liquidación del impuesto de industria y
comercio") en el JSON que usa el prototipo: src/idp_terceros/datos/tarifas_ica_bogota.json.

Es información pública de una entidad oficial: no contiene datos de terceros ni de la organización.

Uso:
    python scripts/generar_tarifas_ica.py actividades_codigo_ciiu_2022_revision_4_dane.xlsx

El archivo tiene tres hojas: GRAVADAS (agrupación, código, descripción y tarifa por mil de 2021 a 2024),
NO GRAVADAS (actividades no sujetas al impuesto) y GRUPOS (tarifa de cada agrupación).
"""
import json
import os
import re
import sys

import openpyxl

# Lo que se verificó en la página oficial al generar la tabla (9 de octubre de 2026).
PAGINA_OFICIAL = "https://www.haciendabogota.gov.co/es/impuestos/impuesto-de-industria-y-comercio-ica"
ULTIMA_ACTUALIZACION_PAGINA = "2026-10-08"
ESCENARIO = ("Empresa ubicada en Bogotá, que es el escenario de la organización de la que se tomó la muestra; sujeto a "
            "cambios en la regulación tributaria de Bogotá y nacional")

SALIDA = os.path.join(os.path.dirname(__file__), "..", "src", "idp_terceros", "datos", "tarifas_ica_bogota.json")


def _tarifa(valor):
    """Tarifa por mil como número, o None si la celda está vacía. Acepta coma decimal y asteriscos de nota."""
    if valor is None:
        return None
    texto = str(valor).strip().replace(",", ".").replace("*", "")
    if not texto:
        return None
    return float(texto)


def _codigos(valor):
    """Un código del listado puede ser compuesto ('85232/8551'); se devuelve cada parte."""
    return [p.strip() for p in str(valor).strip().split("/") if p.strip()]


def generar(ruta_xlsx):
    libro = openpyxl.load_workbook(ruta_xlsx, data_only=True)

    filas = list(libro["GRAVADAS"].iter_rows(values_only=True))
    encabezado_anios = filas[1]
    anios = [int(re.search(r"\d{4}", str(c)).group()) for c in encabezado_anios[3:7] if c]
    ultimo_rige_en_adelante = "SIGUIENTES" in str(encabezado_anios[6]).upper()
    gravadas = {}
    for fila in filas[2:]:
        if fila[1] is None:
            continue
        registro = {
            "agrupacion": str(fila[0]).strip(),
            "descripcion": " ".join(str(fila[2]).split()),
            "tarifas": {str(a): _tarifa(v) for a, v in zip(anios, fila[3:7])},
        }
        partes = _codigos(fila[1])
        for codigo in partes:
            if codigo in gravadas:
                # Un código compuesto puede repetir una parte que ya tiene su propia fila (p. ej. '85232/8551'
                # y '8551'); solo se tolera si agrupación y tarifas son idénticas.
                previo = gravadas[codigo]
                if len(partes) > 1 and previo["agrupacion"] == registro["agrupacion"] \
                        and previo["tarifas"] == registro["tarifas"]:
                    continue
                raise ValueError(f"Código duplicado en GRAVADAS: {codigo}")
            gravadas[codigo] = dict(registro, **({"compuesto_de": "/".join(partes)} if len(partes) > 1 else {}))

    no_gravadas = {}
    for fila in libro["NO GRAVADAS"].iter_rows(min_row=2, values_only=True):
        if fila[0] is None:
            continue
        codigo = str(fila[0]).strip()
        if codigo in gravadas or codigo in no_gravadas:
            raise ValueError(f"Código repetido entre hojas: {codigo}")
        no_gravadas[codigo] = " ".join(str(fila[1]).split())

    grupos = {}
    for fila in libro["GRUPOS"].iter_rows(min_row=2, values_only=True):
        if fila[1] is not None:
            grupos[str(fila[1]).strip()] = _tarifa(fila[2])

    return {
        "fuente": {
            "entidad": "Secretaría Distrital de Hacienda de Bogotá",
            "listado": "Listado de actividades y tarifas - homologación códigos CIIU "
                       "(actividades_codigo_ciiu_2022_revision_4_dane.xlsx), publicado en la página del ICA",
            "normas": ["Acuerdo 65 de 2002, art. 3", "Acuerdo 780 de 2020, art. 6", "Acuerdo 816 de 2021, art. 4",
                       "Resolución SDH-000265 de 2021 (CIIU Rev. 4 para el ICA de Bogotá)"],
            "anios_publicados": anios,
            "ultimo_anio_publicado": max(anios),
            # El encabezado de la última columna del listado dice "Año 2024 y siguientes": esa tarifa rige para los años posteriores.
            "ultimo_anio_rige_en_adelante": ultimo_rige_en_adelante,
            "pagina_oficial": PAGINA_OFICIAL,
            "ultima_actualizacion_de_la_pagina": ULTIMA_ACTUALIZACION_PAGINA,
            "escenario": ESCENARIO,
            "unidad": "tarifa por mil",
        },
        "grupos": grupos,
        "gravadas": gravadas,
        "no_gravadas": no_gravadas,
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    datos = generar(sys.argv[1])
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write("\n")
    print(f"gravadas: {len(datos['gravadas'])} | no gravadas: {len(datos['no_gravadas'])} | "
          f"grupos: {len(datos['grupos'])} | años: {datos['fuente']['anios_publicados']}")
