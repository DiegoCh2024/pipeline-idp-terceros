# -*- coding: utf-8 -*-
"""
Un solo comando para evaluar la exactitud con el conjunto de prueba, en el equipo del autor (docs/guia-conjunto-de-prueba.md).

Corre en orden y se detiene en el primer paso que falle:
  1. verificar_congelamiento     el código es el de la etiqueta evaluacion-congelada-v2
  2. validar_verificacion        la hoja de verificación está completa y coherente con el inventario
  3. evaluar_oe4 extraer         el prototipo extrae cada PDF (un JSON por documento, fuera del repositorio)
  4. evaluar_extraccion          Tablas G3 y G4      -> resultados/oe4_extraccion.md
  5. evaluar_alertas             Tabla G7            -> resultados/oe4_alertas.md y .json
  6. evaluar_clasificacion       Tabla G2            -> resultados/oe4_clasificacion.md y .json
  7. comparar_con_manual         Tabla G5 (McNemar)  -> resultados/oe4_manual.md, si la hoja Digitacion_manual tiene filas
  8. inventario_resumen          Tablas 4 y G1       -> resultados/inventario.md

Los documentos, la hoja de verificación y los JSON quedan en la carpeta privada; a resultados/ solo van informes agregados, que
no traen valores ni códigos de documento. Con --sin-congelamiento (solo para un ensayo con documentos sintéticos) los informes
quedan marcados como ensayo y van a la carpeta indicada en --resultados, no a resultados/.

Uso:
    python scripts/evaluacion/evaluar_conjunto_de_prueba.py ../privado/verificacion.xlsx ../privado/originales ../privado/json
        [--otros ../privado/otros] [--resultados resultados] [--sin-congelamiento]
"""
import argparse
import importlib.util
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


def _paso(n, texto):
    print(f"\n=== {n}. {texto}", flush=True)


def ejecutar(verificacion, carpeta_pdfs, carpeta_json, otros=None, resultados=None, sin_congelamiento=False,
             inventario=None):
    resultados = resultados or os.path.join(RAIZ, "resultados")
    inventario = inventario or os.path.join(RAIZ, "docs", "inventario.yaml")
    os.makedirs(resultados, exist_ok=True)
    extra = ["--sin-congelamiento"] if sin_congelamiento else []

    _paso(1, "Código congelado")
    if sin_congelamiento:
        print("ENSAYO: no se exige el código congelado; los informes quedan marcados como ensayo.")
    else:
        _cargar("verificar_congelamiento_c", os.path.join(AQUI, "verificar_congelamiento.py")).exigir()
        print("El código coincide con la etiqueta evaluacion-congelada-v2.")

    _paso(2, "Hoja de verificación")
    validar = _cargar("validar_verificacion_c", os.path.join(AQUI, "validar_verificacion.py"))
    argumentos = [verificacion] + ([] if sin_congelamiento else ["--inventario", inventario])
    if validar.main(argumentos) != 0:
        raise SystemExit("La hoja de verificación tiene problemas: corríjalos antes de evaluar.")

    _paso(3, "Extracción con el prototipo")
    oe4 = _cargar("evaluar_oe4_c", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
    if oe4.main(["evaluar_oe4.py", "extraer", verificacion, carpeta_pdfs, carpeta_json]) != 0:
        raise SystemExit("La extracción no corrió.")

    _paso(4, "Exactitud de la extracción (Tablas G3 y G4)")
    _cargar("evaluar_extraccion_c", os.path.join(AQUI, "evaluar_extraccion.py")).main(
        [verificacion, carpeta_json, "--inventario", inventario, "--salida", os.path.join(resultados, "oe4_extraccion.md")] + extra)

    _paso(5, "Alerta de confianza baja (Tabla G7)")
    _cargar("evaluar_alertas_c", os.path.join(AQUI, "evaluar_alertas.py")).main(
        [verificacion, carpeta_json, "--salida", os.path.join(resultados, "oe4_alertas.md")] + extra)

    _paso(6, "Clasificación del tipo de documento (Tabla G2)")
    _cargar("evaluar_clasificacion_c", os.path.join(AQUI, "evaluar_clasificacion.py")).main(
        [verificacion, carpeta_pdfs, "--salida", os.path.join(resultados, "oe4_clasificacion.md")]
        + (["--otros", otros] if otros else []) + extra)

    _paso(7, "Comparación con el procesamiento manual (Tabla G5)")
    datos = oe4.cargar_verificacion(verificacion)
    # Un esqueleto sin valores no es digitación: contaría cada celda vacía como un error de la vía manual
    if any(str(f.get("valor_digitado") or "").strip() for f in datos["Digitacion_manual"]):
        _cargar("comparar_con_manual_c", os.path.join(AQUI, "comparar_con_manual.py")).main(
            [verificacion, carpeta_json, "--salida", os.path.join(resultados, "oe4_manual.md")] + extra)
    else:
        print("La hoja Digitacion_manual no tiene valores digitados: no se calcula la prueba de McNemar.")

    _paso(8, "Inventario (Tablas 4 y G1)")
    if sin_congelamiento:
        print("ENSAYO: el inventario del repositorio no corresponde a estos documentos; no se resume.")
    else:
        _cargar("inventario_resumen_c", os.path.join(RAIZ, "scripts", "inventario_resumen.py")).main(
            ["--salida", os.path.join(resultados, "inventario.md")])
    print(f"\nListo. Informes en {resultados}. Antes de compartirlos: python scripts/privacidad/escanear_historial.py --arbol")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verificacion")
    ap.add_argument("carpeta_pdfs")
    ap.add_argument("carpeta_json")
    ap.add_argument("--otros", default=None, help="carpeta con documentos que no son RUT, cámara ni certificación (para G2)")
    ap.add_argument("--resultados", default=None)
    ap.add_argument("--inventario", default=None)
    ap.add_argument("--sin-congelamiento", action="store_true")
    args = ap.parse_args(argv)
    if args.sin_congelamiento and not args.resultados:
        ap.error("con --sin-congelamiento indique --resultados con una carpeta de ensayo, fuera de resultados/")
    return ejecutar(args.verificacion, args.carpeta_pdfs, args.carpeta_json, args.otros, args.resultados,
                    args.sin_congelamiento, args.inventario)


if __name__ == "__main__":
    sys.exit(main())
