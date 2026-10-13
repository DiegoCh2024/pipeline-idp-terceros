# -*- coding: utf-8 -*-
"""
Verifica que la documentación diga lo mismo que el código y que los parámetros (D1 a D7 del plan de cierre de brechas).

  D1  el umbral de aprobación automática citado en la ficha, el README y el cuaderno es el de config/parametros.yaml
  D2  la certificación bancaria en gestión interna: README y ficha dicen lo que hace el código (solo con transferencia)
  D3  la nomenclatura de los archivos del repositorio documental es la de TIPO_DOCUMENTO_SUFIJO
  D4  las cifras de trámites y de documentos coinciden con docs/inventario.yaml
  D6  lista las marcas [VERIFICAR ...] que siguen abiertas (no son diferencias: son pendientes del autor)
  D7  ningún documento del proyecto está redactado como instrucción de un usuario a una herramienta

La ficha es una bitácora: las líneas que cuentan lo que pasó en su día (el umbral que era de 95 %, la nomenclatura en
mayúsculas) se declaran una por una en scripts/consistencia_excepciones.yaml, con su razón. Una excepción cuyo texto ya no
existe se informa como obsoleta.

Uso:
    python scripts/verificar_consistencia.py
Termina con código 1 si hay diferencias.
"""
import io
import json
import os
import re
import sys

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUADERNO = "Pipeline_IDP_Terceros.ipynb"
FICHA = "ficha-definicion-proyecto-idp.md"

# Una línea que habla del pasado no tiene que coincidir con el valor vigente
MARCAS_HISTORICAS = re.compile(
    r"antes|hasta el|hasta ahora|baj[oó]|bajado|baja de|bajar|hist[oó]ric|entonces|cuando se escribi|se escribió|"
    r"quedó cerca|nunca llegaba|no llegaba|gap|aquel momento|vigente hasta|\b95\s?%?\s?(?:->|→|a)\s?92", re.IGNORECASE)
PALABRAS_DE_UMBRAL = re.compile(r"umbral|aprobaci[oó]n autom|aprobada autom|actualizaci[oó]n autom", re.IGNORECASE)
VOZ_DE_USUARIO = re.compile(
    r"instrucci[oó]n(?: expl[ií]cita)? del usuario|confirmado con el usuario|\bel usuario (?:pidi[oó]|indic[oó]|confirm[oó]|"
    r"decidi[oó]|aport[oó]|dio|descarg[oó])|preferencia expl[ií]cita del usuario", re.IGNORECASE)


# ---------------------------------------------------------------------------------------------
# Fuentes
# ---------------------------------------------------------------------------------------------

def _lineas_md(ruta):
    with io.open(ruta, encoding="utf-8") as f:
        for n, linea in enumerate(f, 1):
            yield str(n), linea.rstrip("\n")


def _lineas_cuaderno(ruta):
    """Líneas de texto del cuaderno: celdas Markdown y comentarios de las celdas de código."""
    with io.open(ruta, encoding="utf-8") as f:
        nb = json.load(f)
    for i, celda in enumerate(nb["cells"]):
        for n, linea in enumerate("".join(celda["source"]).splitlines(), 1):
            if celda["cell_type"] == "markdown" or linea.lstrip().startswith("#"):
                yield f"celda {i}, línea {n}", linea


def fuentes(raiz, incluir_docs=True):
    """{archivo: [(ubicación, línea)]} de la documentación y del cuaderno."""
    salida = {}
    for nombre in ("README.md", FICHA):
        ruta = os.path.join(raiz, nombre)
        if os.path.exists(ruta):
            salida[nombre] = list(_lineas_md(ruta))
    base = os.path.join(raiz, "docs")
    if incluir_docs and os.path.isdir(base):
        for nombre in sorted(os.listdir(base)):
            if nombre.endswith(".md") and nombre != "auditoria-cifras.md":
                salida[f"docs/{nombre}"] = list(_lineas_md(os.path.join(base, nombre)))
    ruta = os.path.join(raiz, CUADERNO)
    if os.path.exists(ruta):
        salida[CUADERNO] = list(_lineas_cuaderno(ruta))
    return salida


def cargar_excepciones(raiz):
    ruta = os.path.join(raiz, "scripts", "consistencia_excepciones.yaml")
    if not os.path.exists(ruta):
        return []
    with io.open(ruta, encoding="utf-8") as f:
        return (yaml.safe_load(f) or {}).get("excepciones", [])


class Excepciones:
    """Líneas históricas declaradas. Lleva la cuenta de cuáles se usaron para informar las obsoletas."""

    def __init__(self, lista):
        self.lista = lista
        self.usadas = set()

    def cubre(self, regla, archivo, linea):
        for i, e in enumerate(self.lista):
            if e.get("regla") == regla and e.get("archivo") == archivo and e.get("fragmento", "\0") in linea:
                self.usadas.add(i)
                return True
        return False

    def obsoletas(self):
        return [e for i, e in enumerate(self.lista) if i not in self.usadas]


# ---------------------------------------------------------------------------------------------
# Verdad de referencia: el código y los archivos de configuración
# ---------------------------------------------------------------------------------------------

def umbral_vigente(raiz):
    sys.path.insert(0, os.path.join(raiz, "src"))
    ruta = os.path.join(raiz, "config", "parametros.yaml")
    with io.open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)["aprobacion_automatica"]["umbral"]


def reglas_del_codigo(raiz):
    """(sufijos de la nomenclatura, ¿la certificación bancaria se pide en gestión interna con transferencia?)."""
    sys.path.insert(0, os.path.join(raiz, "src"))
    from idp_terceros import modulo1, modulo6
    sufijos = set(modulo6.TIPO_DOCUMENTO_SUFIJO.values())
    exigidos = modulo1.DOCUMENTOS_POR_FLUJO[modulo1.FLUJO_GESTION_INTERNA]
    cb_siempre = any("certificacion_bancaria" in docs for docs in exigidos.values())
    medios = [valor for _, valor in modulo1.MEDIOS_PAGO_POR_FLUJO[modulo1.FLUJO_GESTION_INTERNA]]
    return sufijos, (not cb_siempre) and ("transferencia" in medios)


# ---------------------------------------------------------------------------------------------
# Verificaciones
# ---------------------------------------------------------------------------------------------

def d1_umbral(textos, umbral, excepciones):
    diferencias = []
    for archivo in ("README.md", FICHA, CUADERNO):
        lineas = textos.get(archivo, [])
        for i, (ubicacion, linea) in enumerate(lineas):
            anterior = lineas[i - 1][1] if i else ""  # una frase partida en dos líneas: la marca puede estar en la anterior
            if not PALABRAS_DE_UMBRAL.search(linea + " " + anterior) or MARCAS_HISTORICAS.search(linea + " " + anterior):
                continue
            valores = {float(v.replace(",", ".")) for v in re.findall(r"(?<![\d.,])(\d{2}(?:[.,]\d)?)\s?%", linea)}
            distintos = sorted(v for v in valores if 80 <= v <= 99 and v != umbral)
            if distintos and not excepciones.cubre("D1", archivo, linea):
                diferencias.append(("D1", archivo, ubicacion,
                                    f"cita un umbral de {distintos[0]:g} % y el vigente es {umbral:g} % (config/parametros.yaml)"))
    return diferencias


def _unidad(lineas, i):
    """Texto del párrafo o de la viñeta que contiene la línea i (la viñeta termina en la siguiente que empieza por «- »)."""
    ini = i
    while ini > 0 and lineas[ini][1].strip() and not lineas[ini][1].lstrip().startswith(("- ", "* ", "|"))             and lineas[ini][1].startswith(" "):
        ini -= 1
    fin = i + 1
    while fin < len(lineas) and lineas[fin][1].strip() and lineas[fin][1].startswith(" "):
        fin += 1
    return " ".join(l for _, l in lineas[ini:fin])


def d2_certificacion_en_gestion_interna(textos, cb_con_transferencia, excepciones):
    diferencias = []
    if not cb_con_transferencia:
        return [("D2", "src", "-", "el código ya no pide certificación bancaria en gestión interna con transferencia: "
                                   "actualice esta verificación y la documentación")]
    negacion = re.compile(r"(?:nunca|sin|no (?:se )?(?:pide|solicita|exige|requiere)|no incluye)\s+(?:la\s+)?certificaci[oó]n bancaria",
                          re.IGNORECASE)
    for archivo in ("README.md", FICHA):
        lineas = textos.get(archivo, [])
        for i, (ubicacion, linea) in enumerate(lineas):
            if not negacion.search(linea):
                continue
            unidad = _unidad(lineas, i)
            if not re.search(r"gesti[oó]n interna|exento", unidad, re.IGNORECASE):
                continue
            if re.search(r"transferencia|salvo|solo si", linea + " " + (lineas[i + 1][1] if i + 1 < len(lineas) else ""), re.IGNORECASE):
                continue
            if not excepciones.cubre("D2", archivo, linea):
                diferencias.append(("D2", archivo, ubicacion,
                                    "dice que la gestión interna no pide certificación bancaria, pero con transferencia sí la pide"))
    return diferencias


def d3_nomenclatura(textos, sufijos, excepciones):
    diferencias = []
    patron = re.compile(r"\{NIT\}_([A-Za-z]+)(?:_v(?:\{n\}|\d+))?\.pdf")
    for archivo, lineas in textos.items():
        for ubicacion, linea in lineas:
            for m in patron.finditer(linea):
                if m.group(1) not in sufijos and not excepciones.cubre("D3", archivo, linea):
                    diferencias.append(("D3", archivo, ubicacion,
                                        f"la nomenclatura dice «_{m.group(1)}» y el código usa {sorted(sufijos)}"))
    return diferencias


def d4_cifras(textos, inventario, excepciones):
    diferencias, avisos = [], []
    org = (inventario or {}).get("organizacion", {})
    finalizados = org.get("tramites_finalizados", {})
    permitidos = {v for v in finalizados.values() if isinstance(v, int)}
    permitidos |= {finalizados.get("campana_renovacion_envio_abril", 0) + finalizados.get("campana_renovacion_reenvio_junio", 0)}
    formularios = org.get("formularios_estimados_de_carga", {})
    permitidos |= {v for v in formularios.values() if isinstance(v, int)}
    if permitidos:
        patron = re.compile(r"(\d{1,3}(?:[ .]\d{3})+|\d{3,})\s+(?:tr[aá]mites finalizados|formularios)", re.IGNORECASE)
        for archivo in ("README.md", FICHA) + tuple(a for a in textos if a.startswith("docs/")):
            for ubicacion, linea in textos.get(archivo, []):
                for m in patron.finditer(linea):
                    valor = int(re.sub(r"[ .]", "", m.group(1)))
                    if valor not in permitidos and not excepciones.cubre("D4", archivo, linea):
                        diferencias.append(("D4", archivo, ubicacion,
                                            f"cita {valor:,} trámites y el inventario no tiene esa cifra".replace(",", " ")))
    documentos = (inventario or {}).get("documentos") or []
    if not any(d.get("origen") == "real" for d in documentos):
        avisos.append("D4 parcial: docs/inventario.yaml no tiene documentos reales, así que no se pueden comparar las cifras de "
                      "documentos de la ficha y del cuaderno (están en docs/auditoria-cifras.md).")
    return diferencias, avisos


def d6_pendientes(textos):
    return [(archivo, ubicacion, re.search(r"\[VERIFICAR[^\]]*\]", linea).group(0))
            for archivo, lineas in textos.items() for ubicacion, linea in lineas if "[VERIFICAR" in linea]


def d7_voz(textos, excepciones):
    diferencias = []
    for archivo, lineas in textos.items():
        for ubicacion, linea in lineas:
            if VOZ_DE_USUARIO.search(linea) and not excepciones.cubre("D7", archivo, linea):
                diferencias.append(("D7", archivo, ubicacion, "redactado como instrucción de un usuario: use la voz del autor"))
    return diferencias


def verificar(raiz=RAIZ):
    textos = fuentes(raiz)
    excepciones = Excepciones(cargar_excepciones(raiz))
    sufijos, cb_con_transferencia = reglas_del_codigo(raiz)
    inventario = None
    ruta_inv = os.path.join(raiz, "docs", "inventario.yaml")
    if os.path.exists(ruta_inv):
        with io.open(ruta_inv, encoding="utf-8") as f:
            inventario = yaml.safe_load(f)
    diferencias = []
    diferencias += d1_umbral(textos, umbral_vigente(raiz), excepciones)
    diferencias += d2_certificacion_en_gestion_interna(textos, cb_con_transferencia, excepciones)
    diferencias += d3_nomenclatura(textos, sufijos, excepciones)
    d4, avisos = d4_cifras(textos, inventario, excepciones)
    diferencias += d4
    diferencias += d7_voz(textos, excepciones)
    for e in excepciones.obsoletas():
        diferencias.append(("EXCEPCION", e.get("archivo", "?"), "-", f"excepción obsoleta ({e.get('regla')}): ya no existe «{e.get('fragmento')}»"))
    return diferencias, avisos, d6_pendientes(textos)


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    diferencias, avisos, pendientes = verificar(RAIZ)
    for codigo, archivo, ubicacion, mensaje in diferencias:
        print(f"{codigo}  {archivo}:{ubicacion}  {mensaje}")
    for aviso in avisos:
        print(f"AVISO  {aviso}")
    if pendientes:
        print(f"\nD6  {len(pendientes)} marcas [VERIFICAR] abiertas (las resuelve el autor):")
        for archivo, ubicacion, marca in pendientes:
            print(f"    {archivo}:{ubicacion}  {marca}")
    print(f"\n{len(diferencias)} diferencias.")
    return 1 if diferencias else 0


if __name__ == "__main__":
    sys.exit(main())
