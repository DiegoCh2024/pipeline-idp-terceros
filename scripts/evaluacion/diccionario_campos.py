# -*- coding: utf-8 -*-
"""
Diccionario de campos (revisión de la asesora, R16, punto 3).

Escribe docs/diccionario-campos.md: cada campo de las Tablas 3 y E2 de la tesis con su nombre en el código, la regla de comparación
de la evaluación (scripts/evaluar_oe4.py, normalizar), la categoría y la confianza que le asigna el extractor de la versión 1, si es
de alto riesgo y en qué campo de qué paquete de salida sale. La categoría y la confianza se leen de la extracción de un RUT de persona
jurídica, uno de persona natural, un certificado y una certificación sintéticos (semilla fija); no se escriben a mano.

Uso:
    python scripts/evaluacion/diccionario_campos.py [--salida docs/diccionario-campos.md]
"""
import argparse
import io
import os
import sys
import tempfile
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
SEMILLA, FECHA = 2026, datetime(2026, 11, 8)
DOC = {"rut": "RUT", "camara_comercio": "Certificado de cámara", "certificacion_bancaria": "Certificación bancaria"}


def _c(documento, nombre, codigo, alto_riesgo, salida, nota=""):
    return {"documento": documento, "nombre": nombre, "codigo": codigo, "alto_riesgo": alto_riesgo, "salida": salida, "nota": nota}


T = "tercero."
CAMPOS = [
    _c("rut", "NIT", "nit", "Sí, con el dígito de verificación", [("listas", T + "nit"), ("erp", T + "nit")]),
    _c("rut", "Dígito de verificación", "dv", "Sí, con el NIT", [("listas", T + "dv"), ("erp", T + "dv")]),
    _c("rut", "Razón social", "razon_social", "No", [("listas", T + "razon_social_o_nombre"), ("erp", T + "razon_social_o_nombre")],
       "Persona jurídica"),
    _c("rut", "Nombre completo", "nombre_completo", "No",
       [("listas", T + "razon_social_o_nombre"), ("erp", T + "razon_social_o_nombre")], "Persona natural"),
    _c("rut", "Dirección principal", "direccion_principal", "No", [("erp", T + "direccion")]),
    _c("rut", "Ciudad", "ciudad", "No", [("erp", T + "ciudad")]),
    _c("rut", "Correo electrónico", "correo_electronico", "No", [("erp", T + "correo_electronico")]),
    _c("rut", "Teléfono", "telefono_1", "No", [("erp", T + "telefono")]),
    _c("rut", "Código de la actividad principal", "actividad_principal_codigo", "No",
       [("erp", T + "actividad_economica_principal_ciiu")]),
    _c("rut", "Fecha de generación del documento", "fecha_generacion_documento", "No", [],
       "No sale en los paquetes: sirve para la vigencia del documento"),
    _c("rut", "Casilla 53 (lista de códigos)", "responsabilidades", "No", [("erp", "tributario.responsabilidades")],
       "Lista; se compara como conjunto de códigos de dos dígitos"),
    _c("rut", "Representantes legales y socios (lista)", "representantes, socios", "Sí, los representantes",
       [("listas", "personas_relacionadas")], "Lista, hojas 3 y 4 del RUT; se compara como conjunto de números de identificación"),
    _c("camara_comercio", "NIT", "nit", "Sí", [], "No sale: el portal lo compara con el del RUT al cargar el certificado"),
    _c("camara_comercio", "Razón social", "razon_social", "No", [], "No sale: entra al cruce con el RUT (módulo 3)"),
    _c("camara_comercio", "Cámara de comercio emisora", "camara_comercio_emisora", "No", []),
    _c("camara_comercio", "Número de matrícula", "matricula_no", "No", []),
    _c("camara_comercio", "Fecha de expedición", "fecha_expedicion", "No", [], "No sale: sirve para la vigencia"),
    _c("camara_comercio", "Último año renovado", "ultimo_ano_renovado", "No", [], "No sale: sirve para la renovación"),
    _c("camara_comercio", "Código CIIU principal", "ciiu_principal", "No", []),
    _c("camara_comercio", "Representantes legales (lista)", "representantes", "Sí", [("listas", "personas_relacionadas")],
       "Lista; se compara como conjunto de números de identificación"),
    _c("camara_comercio", "Tamaño de la empresa", "tamano_empresa", "No", [("erp", T + "tamano_empresa")],
       "Fuera de la Tabla E2: no se evalúa"),
    _c("certificacion_bancaria", "Banco", "banco", "No", [("erp", "pago.certificacion_bancaria.banco")]),
    _c("certificacion_bancaria", "Nombre del titular", "nombre_titular", "Sí",
       [("erp", "pago.certificacion_bancaria.nombre_titular")]),
    _c("certificacion_bancaria", "Identificación del titular", "numero_identificacion_titular", "Sí", [],
       "No sale: se compara con el NIT del RUT (alertas del titular de la cuenta)"),
    _c("certificacion_bancaria", "Tipo de cuenta", "tipo_cuenta", "No", [("erp", "pago.certificacion_bancaria.tipo_cuenta")]),
    _c("certificacion_bancaria", "Número de cuenta", "numero_cuenta", "Sí", [("erp", "pago.certificacion_bancaria.numero_cuenta")]),
    _c("certificacion_bancaria", "Fecha de expedición", "fecha_expedicion", "No", [], "No sale: sirve para la vigencia"),
]


def regla(codigo):
    import evaluar_oe4 as oe4
    if "," in codigo or codigo in ("representantes", "responsabilidades"):
        return "conjunto"
    if codigo in oe4.CAMPOS_DIGITOS:
        return "solo los dígitos"
    if codigo == "correo_electronico":
        return "en minúsculas"
    if codigo.startswith("fecha"):
        return "fecha con guiones"
    return "texto normalizado (sin tildes, mayúsculas, sin signos)"


def _extraccion():
    """{(documento, campo): (categoría, confianza)} de documentos sintéticos de las dos clases de persona."""
    import generar_documentos_sinteticos as gen
    from idp_terceros.camara_comercio import extraer_camara_comercio
    from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria
    from idp_terceros.rut import extraer_rut
    extractores = {"rut": ("rut", extraer_rut), "camara": ("camara_comercio", extraer_camara_comercio),
                   "certificacion_bancaria": ("certificacion_bancaria", extraer_certificacion_bancaria)}
    salida = {}
    with tempfile.TemporaryDirectory() as tmp:
        for tipo in ("juridica", "natural"):
            carpeta = os.path.join(tmp, tipo)
            os.makedirs(carpeta)
            verdad = gen.generar(SEMILLA, 1, carpeta, hoy=FECHA, tipo=tipo)[0]
            for clave, archivo in verdad["archivos"].items():
                if clave not in extractores:
                    continue
                documento, extraer = extractores[clave]
                r = extraer(os.path.join(carpeta, archivo), fecha_referencia=FECHA)
                for campo, v in (r.get("campos") or {}).items():
                    if isinstance(v, dict) and v.get("categoria"):
                        salida.setdefault((documento, campo), (v.get("categoria"), v.get("confianza")))
    return salida


def informe_md(extraccion):
    t = ["# Diccionario de campos", "",
         "Generado por scripts/evaluacion/diccionario_campos.py (revisión de la asesora, R16). Cada campo de las Tablas 3 y E2 de la "
         "tesis con su nombre en el código, la regla de comparación de la evaluación, la categoría y la confianza que le asigna el "
         "extractor de la versión 1 (leídas de documentos sintéticos; la confianza es fija por campo, no se mide), si es de alto "
         "riesgo y dónde sale en los paquetes (docs/esquemas). La categoría A pesa el doble que la B en el puntaje de extracción.", ""]
    for documento, nombre in DOC.items():
        t += [f"## {nombre}", "",
              "| Campo | Nombre en el código | Comparación | Categoría y confianza | Alto riesgo | Sale en el paquete | Nota |",
              "|---|---|---|---|---|---|---|"]
        for f in [x for x in CAMPOS if x["documento"] == documento]:
            cat = extraccion.get((documento, f["codigo"]))
            cc = f"{cat[0]}, {str(cat[1]).replace('.', ',')}" if cat else "—"
            salida = "; ".join(f"{'listas' if p == 'listas' else 'ERP'}: `{r}`" for p, r in f["salida"]) or "—"
            t.append(f"| {f['nombre']} | `{f['codigo']}` | {regla(f['codigo'])} | {cc} | {f['alto_riesgo']} | {salida} | {f['nota']} |")
        t.append("")
    t += ["Las personas de las listas (representantes y socios) llevan su propia confianza en el extractor; el paquete para listas "
          "marca para revisión a la persona leída con una confianza menor que el umbral de config/parametros.yaml.", ""]
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "docs", "diccionario-campos.md"))
    args = ap.parse_args(argv)
    texto = informe_md(_extraccion())
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(texto)
    print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
