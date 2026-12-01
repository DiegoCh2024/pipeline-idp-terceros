# -*- coding: utf-8 -*-
"""
Auditoría independiente de la verdad de referencia del kit (revisión de la asesora, R06; comentario 51 y bloque A8).

La verdad de cada campo es la del generador (hoja Campos_verificados del kit, que escribe verdad_desde_kit.py). Este script la
contrasta con lo que de verdad dice cada PDF, leído con pdftotext (poppler), una biblioteca distinta de pdfplumber, que es la del
prototipo y la del lector de los formularios:
  1. cada valor verificado aparece en el texto del documento junto a su etiqueta, con las reglas de normalización de la evaluación
     (evaluar_oe4.normalizar); si no, se busca en el resto del documento y, en las fechas, en las otras formas en que el generador
     las escribe (fecha larga), y la discrepancia queda con su causa;
  2. los campos registrados como ausentes (la razón social en el RUT de una persona natural y el nombre completo en el de una
     jurídica) no aparecen: su etiqueta no está en el documento;
  3. cada lista tiene el número de personas y de códigos registrado: representantes y socios del RUT (hojas 3 y 4), representantes
     del certificado de cámara y códigos de la casilla 53, con los mismos números.
Solo agregados: ningún valor ni documento en el informe. Si hubiera una discrepancia, la verdad se corrige y se documenta, y la
exactitud se recalcula sin tocar el prototipo.

Uso:
    python scripts/evaluacion/auditoria_verdad.py [--kit sinteticos_kit_medicion_2026-11-08] [--salida resultados/auditoria_verdad]
"""
import argparse
import glob
import io
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
KIT = os.path.join(RAIZ, "sinteticos_kit_medicion_2026-11-08")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre")
# Etiqueta junto a la que va cada campo, por tipo de documento (lo que la tesis llama el lugar del campo)
ETIQUETAS = {
    "RUT": {"nit": "5. Número de Identificación Tributaria", "dv": "5. Número de Identificación Tributaria",
            "razon_social": "35. Razón social", "nombre_completo": "31. Primer apellido",
            "direccion_principal": "41. Dirección principal", "ciudad": "40. Ciudad/Municipio",
            "correo_electronico": "42. Correo electrónico", "telefono_1": "44. Teléfono 1", "actividad_principal_codigo": "46. Código",
            "fecha_generacion_documento": "Fecha generación documento PDF"},
    "CAMARA": {"nit": "Nit:", "razon_social": "Razón Social:", "camara_comercio_emisora": "Cámara de Comercio de",
               "matricula_no": "Matrícula No.", "fecha_expedicion": "xpedición", "ultimo_ano_renovado": "Último año renovado",
               "ciiu_principal": "Código CIIU"},
    "BANCO": {},     # una sola página sin etiquetas fijas: los valores se buscan en todo el documento
}
VENTANA = 240
TIPO_CUENTA = {"CUENTA_CORRIENTE": ("Cuenta Corriente",), "CUENTA_AHORROS": ("Cuenta de Ahorros",)}


def unir_digitos(texto):
    """Une los dígitos que el RUT escribe separados por un espacio («9 0 0 1» -> «9001»)."""
    return re.sub(r"(?<=\d) (?=\d)", "", texto)


def formas_de_fecha(valor):
    """Las formas en que el generador escribe una fecha registrada como dd-mm-aaaa."""
    d, m, a = valor.split("-")
    mes = MESES[int(m) - 1]
    return {valor, f"{d}/{m}/{a}", f"{int(d)} de {mes} de {a}", f"{int(d)} del mes de {mes} del año {a}"}


def codigos_casilla_53(texto):
    # pdftotext puede unir las líneas de un bloque con espacios: no se usan los saltos de línea
    bloque = texto.split("53. Código", 1)[1].split("Usuarios aduaneros", 1)[0] if "53. Código" in texto else ""
    return re.findall(r"(?<!\d)(\d{2})- ", bloque)


def personas_rut(texto):
    salida = {"representante": [], "socio": []}
    h3 = texto.split("Hoja 3", 1)[1].split("Hoja 4", 1)[0] if "Hoja 3" in texto else ""
    # dígitos sueltos separados por un espacio, hasta la etiqueta numerada que sigue («104. Primer apellido»)
    salida["representante"] = [re.sub(r" ", "", m) for m in re.findall(r"Cédula de Ciudadanía 1 3 ((?:\d )*\d)(?=\s+\d{2,3}\.)", h3)]
    h4 = texto.split("Hoja 4", 1)[1] if "Hoja 4" in texto else ""
    salida["socio"] = [re.sub(r" ", "", m) for m in re.findall(r"(?:NIT|Cédula de Ciudadanía) \d \d ((?:\d ?)+?) ?COLOMBIA", h4)]
    salida = {k: [x.strip() for x in v] for k, v in salida.items()}
    return salida


def personas_camara(texto):
    bloque = texto.split("REPRESENTANTES LEGALES", 1)[1].split("REFORMAS", 1)[0] if "REPRESENTANTES LEGALES" in texto else ""
    return [m.replace(".", "") for m in re.findall(r"C\.C\. No\. ([\d.]+)", bloque)]


def estado(en_su_lugar, en_el_documento, en_otro_formato):
    if en_su_lugar:
        return "coincide"
    if en_el_documento:
        return "fuera de su lugar"
    if en_otro_formato:
        return "en otro formato"
    return "no aparece"


def _pdftotext(ruta):
    r = subprocess.run(["pdftotext", "-enc", "UTF-8", ruta, "-"], capture_output=True, check=True)
    return r.stdout.decode("utf-8", errors="replace")


def _aparece(oe4, campo, valor, texto):
    """El valor normalizado con la regla de la evaluación está en el texto normalizado con la misma regla."""
    v = oe4.normalizar(campo, valor)
    if v is None:
        return False
    if campo in oe4.CAMPOS_DIGITOS:
        # dígitos completos: el valor no debe ser parte de un número más largo salvo que el RUT lo pegue al DV
        return re.search(rf"(?<!\d){re.escape(v)}", re.sub(r"[.]", "", unir_digitos(texto))) is not None
    if campo == "correo_electronico":
        return v in texto.lower()
    if campo.startswith("fecha"):
        return v in re.sub(r"[/.]", "-", texto)
    t = oe4.normalizar(campo, texto) or ""
    return v in t


def _otro_formato(campo, valor, texto):
    if campo.startswith("fecha") and re.fullmatch(r"\d{2}-\d{2}-\d{4}", str(valor)):
        plano = " ".join(texto.split())
        return any(f in plano for f in formas_de_fecha(str(valor)))
    if campo == "tipo_cuenta":
        return any(x.lower() in texto.lower() for x in TIPO_CUENTA.get(str(valor), ()))
    return False


def auditar(kit=KIT):
    import evaluar_oe4 as oe4
    datos = oe4.cargar_verificacion(os.path.join(kit, "3_hoja_de_captura.xlsx"))
    pdfs = os.path.join(kit, "6_pdfs_por_doc_id")
    textos = {os.path.basename(r)[:-4]: _pdftotext(r) for r in sorted(glob.glob(os.path.join(pdfs, "*.pdf")))}
    campos, ausentes = Counter(), Counter()
    for f in datos["Campos_verificados"]:
        doc, campo = f["doc_id"], f["campo"]
        tipo = doc.rsplit("_", 1)[1]
        texto = textos[doc]
        etiqueta = ETIQUETAS[tipo].get(campo)
        if str(f.get("estado")) == "ausente":
            ausentes[(tipo, campo, "su etiqueta no aparece" if not etiqueta or etiqueta not in texto else "su etiqueta aparece")] += 1
            continue
        valor = f["valor_verificado"]
        if etiqueta and etiqueta in texto:
            inicio = texto.index(etiqueta) + len(etiqueta)
            ventana = texto[inicio: inicio + VENTANA]
        else:
            ventana = texto
        if campo == "dv":       # el DV va pegado al NIT: se verifica la pareja
            nit = next(x["valor_verificado"] for x in datos["Campos_verificados"] if x["doc_id"] == doc and x["campo"] == "nit")
            lugar = (nit + str(valor)) in unir_digitos(ventana)
            documento = (nit + str(valor)) in unir_digitos(texto)
            campos[(tipo, campo, estado(lugar, documento, False))] += 1
            continue
        lugar = _aparece(oe4, campo, valor, ventana)
        documento = lugar or _aparece(oe4, campo, valor, texto)
        campos[(tipo, campo, estado(lugar, documento, _otro_formato(campo, valor, texto)))] += 1
    # listas
    esperadas = defaultdict(lambda: defaultdict(list))
    for p in datos["Personas_verificadas"]:
        esperadas[p["doc_id"]][p["rol"]].append(str(p["numero_identificacion"]))
    listas = Counter()
    for doc, texto in textos.items():
        tipo = doc.rsplit("_", 1)[1]
        if tipo == "RUT":
            leidas = personas_rut(texto)
            for rol in ("representante", "socio"):
                esp, lei = esperadas[doc][rol], leidas[rol]
                listas[(f"RUT {rol}s", "documentos")] += 1
                listas[(f"RUT {rol}s", "esperadas")] += len(esp)
                listas[(f"RUT {rol}s", "en el documento")] += len(lei)
                iguales = sum(1 for n in esp if any(x == n or (x.startswith(n) and len(x) == len(n) + 1) for x in lei))
                listas[(f"RUT {rol}s", "con su número")] += iguales
                listas[(f"RUT {rol}s", "documentos con el mismo número de personas")] += len(esp) == len(lei)
        elif tipo == "CAMARA":
            esp, lei = esperadas[doc]["representante"], personas_camara(texto)
            listas[("Cámara representantes", "documentos")] += 1
            listas[("Cámara representantes", "esperadas")] += len(esp)
            listas[("Cámara representantes", "en el documento")] += len(lei)
            listas[("Cámara representantes", "con su número")] += sum(1 for n in esp if n in lei)
            listas[("Cámara representantes", "documentos con el mismo número de personas")] += len(esp) == len(lei)
    from openpyxl import load_workbook
    hoja = load_workbook(os.path.join(kit, "3_hoja_de_captura.xlsx"), read_only=True, data_only=True)["Responsabilidades_verificadas"]
    filas = list(hoja.iter_rows(values_only=True))
    for f in (dict(zip(filas[0], x)) for x in filas[1:]):
        esp = [c.strip() for c in str(f["codigos"]).split(",") if c.strip()]
        lei = codigos_casilla_53(textos[f["doc_id"]])
        listas[("Casilla 53", "documentos")] += 1
        listas[("Casilla 53", "esperadas")] += len(esp)
        listas[("Casilla 53", "en el documento")] += len(lei)
        listas[("Casilla 53", "con su número")] += len(set(esp) & set(lei))
        listas[("Casilla 53", "documentos con el mismo número de personas")] += sorted(esp) == sorted(lei)
    return {"kit": os.path.basename(os.path.normpath(kit)), "documentos": len(textos),
            "campos": {"|".join(k): v for k, v in sorted(campos.items())},
            "ausentes": {"|".join(k): v for k, v in sorted(ausentes.items())},
            "listas": {"|".join(k): v for k, v in sorted(listas.items())}}


def informe_md(r):
    nombres = {"RUT": "RUT", "CAMARA": "Certificado de cámara", "BANCO": "Certificación bancaria"}
    por = defaultdict(Counter)
    for k, v in r["campos"].items():
        tipo, campo, est = k.split("|")
        por[(tipo, campo)][est] += v
    tot = Counter()
    for c in por.values():
        tot.update(c)
    t = ["# Auditoría independiente de la verdad de referencia (R06)", "",
         f"Kit {r['kit']}: {r['documentos']} documentos sintéticos leídos con pdftotext (poppler), una biblioteca distinta de la del "
         "prototipo. Cada valor de la verdad se busca junto a su etiqueta con las reglas de normalización de la evaluación. Solo "
         "agregados.", "",
         "## Campos verificados", "",
         f"Coinciden {tot['coincide']} de {sum(tot.values())}; fuera de su lugar: {tot['fuera de su lugar']}; en otro formato: "
         f"{tot['en otro formato']}; no aparecen: {tot['no aparece']}.", "",
         "| Documento | Campo | Coincide | Fuera de su lugar | En otro formato | No aparece |", "|---|---|---|---|---|---|"]
    for (tipo, campo), c in sorted(por.items()):
        t.append(f"| {nombres[tipo]} | {campo} | {c['coincide']} | {c['fuera de su lugar']} | {c['en otro formato']} | "
                 f"{c['no aparece']} |")
    t += ["", "«En otro formato»: la fecha está escrita en letras (por ejemplo, «8 de noviembre de 2026») o el tipo de cuenta con su "
          "nombre largo; la regla de la evaluación compara la forma normalizada, y el lector del prototipo convierte esas formas.", "",
          "## Campos registrados como ausentes", "", "| Documento | Campo | Resultado | Documentos |", "|---|---|---|---|"]
    for k, v in r["ausentes"].items():
        tipo, campo, res = k.split("|")
        t.append(f"| {nombres[tipo]} | {campo} | {res} | {v} |")
    t += ["", "## Listas", "", "| Lista | Documentos | Elementos en la verdad | En el documento | Con su número | "
          "Documentos con el mismo número de elementos |", "|---|---|---|---|---|---|"]
    listas = defaultdict(dict)
    for k, v in r["listas"].items():
        lista, medida = k.split("|")
        listas[lista][medida] = v
    for lista, m in listas.items():
        t.append(f"| {lista} | {m.get('documentos', 0)} | {m.get('esperadas', 0)} | {m.get('en el documento', 0)} | "
                 f"{m.get('con su número', 0)} | {m.get('documentos con el mismo número de personas', 0)} |")
    ausente_aparece = sum(v for k, v in r["ausentes"].items() if k.endswith("su etiqueta aparece"))
    listas_bien = all(m.get("esperadas") == m.get("en el documento") == m.get("con su número")
                      and m.get("documentos") == m.get("documentos con el mismo número de personas") for m in listas.values())
    sin_discrepancias = not tot["no aparece"] and not tot["fuera de su lugar"] and not ausente_aparece and listas_bien
    t += ["", "## Conclusión", "",
          ("Ninguna discrepancia: cada valor de la verdad está en su documento (en su lugar o, en las fechas y el tipo de cuenta, en "
           "otra forma, que el lector del prototipo convierte), los campos ausentes no aparecen y cada lista tiene los elementos "
           "registrados. La verdad no se corrige y la exactitud no se recalcula."
           if sin_discrepancias else
           "Hay discrepancias: la verdad se corrige donde corresponda, se documenta y la exactitud se recalcula sin tocar el prototipo."),
          ""]
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kit", default=KIT)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "auditoria_verdad"))
    args = ap.parse_args(argv)
    r = auditar(args.kit)
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    print(informe_md(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
