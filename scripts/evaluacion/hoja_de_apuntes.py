# -*- coding: utf-8 -*-
"""
Hoja de apuntes de la sesión de medición de tiempos (M4), generada desde el kit.

El orden de los trámites, el par, el estrato, la vía, el gemelo y la carpeta de documentos salen de la hoja Asignacion del kit,
para que nada se copie a mano. El observador solo anota duraciones (mm:ss) y observaciones: ninguna hora del día ni nombre.

Hojas:
  Instrucciones        cómo se llena
  S01, S02…            una por código de sesión: el gestor saca un código al azar y se usa la hoja de ese código. 20 filas (una por
                       trámite) en el orden de la asignación, con la pausa larga marcada
  Cuestionario_SUS     los diez enunciados, para imprimir una copia por gestor (sin código ni nombre)
  SUS_respuestas       para transcribir las respuestas, con un número consecutivo que no se relaciona con el código de sesión

Las columnas de tiempo tienen formato de texto: así «2:35» queda como 2 minutos y 35 segundos, y Excel no lo convierte en una hora.

Uso:
    python scripts/evaluacion/hoja_de_apuntes.py KIT [--salida KIT/7_hoja_de_apuntes.xlsx]
"""
import argparse
import os
import sys

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

# Secciones del formulario de la plataforma que diligencia el gestor. La sección 1 (crear la solicitud) la hace el observador antes
# de arrancar el cronómetro. Soporte: si = las respaldan los documentos; no = sin soporte documental; aparte = carga de documentos.
SECCIONES = [("2. Información básica", "si"), ("3. Representantes legales", "si"), ("4. PEP y activos virtuales", "no"),
             ("5. Información financiera", "no"), ("6. Fiscal / tributaria", "si"), ("7. Forma de pago y banco", "si"),
             ("8. Origen de fondos y autorización", "no"), ("9. Documentos adjuntos", "aparte")]
COLUMNAS = (["N.º", "Par", "Estrato", "Vía", "Gemelo", "Carpeta de documentos", "Tiempo total (mm:ss)"]
            + [f"{s} (mm:ss)" for s, _ in SECCIONES]
            + ["Fin de la extracción (mm:ss desde el inicio)", "N.º de alertas", "Campos corregidos",
               "Interrupción (mm:ss)", "Causa de la interrupción", "¿Incompleto? (sí/no)", "Observaciones"])
COL_TOTAL = 7
SOLO_MANUAL = list(range(8, 8 + len(SECCIONES)))                    # columnas de las secciones
SOLO_ASISTIDA = [8 + len(SECCIONES), 9 + len(SECCIONES), 10 + len(SECCIONES)]
COL_INTERRUPCION = 11 + len(SECCIONES)
COL_INCOMPLETO = 13 + len(SECCIONES)
COLUMNAS_DE_TIEMPO = [COL_TOTAL] + SOLO_MANUAL + [SOLO_ASISTIDA[0], COL_INTERRUPCION]
PRIMERA_FILA = 5
GRIS = "BFBFBF"

SUS = [  # Brooke (1996), diez enunciados; traducción del autor
    "Creo que me gustaría usar este sistema con frecuencia.",
    "Encontré el sistema innecesariamente complejo.",
    "Pensé que el sistema era fácil de usar.",
    "Creo que necesitaría el apoyo de una persona técnica para poder usar este sistema.",
    "Encontré que las distintas funciones del sistema estaban bien integradas.",
    "Pensé que había demasiada inconsistencia en el sistema.",
    "Imagino que la mayoría de las personas aprendería a usar este sistema muy rápido.",
    "Encontré el sistema muy engorroso de usar.",
    "Me sentí con mucha confianza al usar el sistema.",
    "Necesité aprender muchas cosas antes de poder empezar a usar este sistema.",
]

INSTRUCCIONES = [
    "HOJA DE APUNTES DE LA SESIÓN DE MEDICIÓN",
    "",
    "1. El gestor saca al azar un papel con el código de sesión (S01 a S04). Use la hoja con ese código. Nadie anota quién recibió cuál.",
    "2. Siga las filas en orden. Cada par son dos filas seguidas (las dos vías, con su gemelo). Deje al menos 5 minutos entre las dos.",
    "3. Escriba los tiempos como minutos:segundos, por ejemplo 2:35 o 12:08. Nunca una hora del día.",
    "4. Vía MANUAL (formulario de la plataforma, en calidad): el cronómetro arranca cuando el gestor abre el trámite ya creado. Anote la "
    "duración de cada sección al cerrarla (vuelta del cronómetro) y el tiempo total al guardar el formulario completo.",
    "5. Vía ASISTIDA (prototipo): el cronómetro arranca cuando el gestor carga el primer PDF. Anote el tiempo al terminar la extracción, "
    "el tiempo total cuando el prototipo entrega los paquetes, el número de alertas y cuántos campos corrigió el gestor.",
    "6. Las celdas grises no aplican a esa vía: déjelas vacías.",
    "7. Interrupción: si el trabajo se detiene (una llamada, una pregunta), anote cuánto duró y la causa. No detenga el cronómetro.",
    "8. Antes de detener el cronómetro, compruebe que el formulario coincida con los documentos. Si falta algo, ponga «sí» en «¿Incompleto?».",
    "9. Si un par se aparta de la asignación (otro gemelo, otro orden, un documento ya visto), escriba «excluido» y el motivo en Observaciones.",
    "10. Después del quinto par hay una PAUSA de 15 minutos: anote su duración en la fila de la pausa.",
    "11. Al final de su sesión, el gestor responde el cuestionario SUS en papel, sin código ni nombre. Transcríbalo en SUS_respuestas "
    "con un número consecutivo que no tenga relación con el código de sesión.",
    "12. No escriba nombres, cargos ni horas en ninguna hoja. No tome fotos ni grabe la pantalla.",
]


def _asignacion(kit):
    wb = load_workbook(os.path.join(kit, "3_hoja_de_captura.xlsx"), read_only=True)
    filas = [f for f in wb["Asignacion"].iter_rows(values_only=True)]
    encabezado = [str(c) for c in filas[0]]
    return [dict(zip(encabezado, f)) for f in filas[1:] if f[0]]


def _borde():
    fino = Side(style="thin", color="808080")
    return Border(left=fino, right=fino, top=fino, bottom=fino)


def _hoja_de_sesion(wb, codigo, pares):
    ws = wb.create_sheet(codigo)
    ws["A1"] = f"Sesión {codigo}: hoja de apuntes"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "Fecha de la sesión:"
    ws["A3"] = "Solo duraciones en minutos:segundos. Ningún nombre ni hora del día."
    ws["A3"].font = Font(italic=True)
    for j, titulo in enumerate(COLUMNAS, start=1):
        c = ws.cell(row=PRIMERA_FILA - 1, column=j, value=titulo)
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDEBF7")
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        c.border = _borde()
    ws.row_dimensions[PRIMERA_FILA - 1].height = 60
    gris = PatternFill("solid", fgColor=GRIS)
    tono = [PatternFill("solid", fgColor="FFFFFF"), PatternFill("solid", fgColor="F2F2F2")]
    validacion_tiempo = DataValidation(type="custom", allow_blank=True, showErrorMessage=True,
                                       errorTitle="Formato de tiempo", error="Escriba minutos:segundos, por ejemplo 2:35")
    validacion_si_no = DataValidation(type="list", formula1='"sí,no"', allow_blank=True)
    ws.add_data_validation(validacion_tiempo)
    ws.add_data_validation(validacion_si_no)

    fila, numero = PRIMERA_FILA, 0
    mitad = len(pares) // 2
    for k, p in enumerate(sorted(pares, key=lambda x: int(x["posicion_del_par"])), start=1):
        for via, gemelo in ((p["primera_via"], p["gemelo_primera_via"]), (p["segunda_via"], p["gemelo_segunda_via"])):
            numero += 1
            valores = [numero, p["par"], p["estrato"], via.upper(), gemelo, f"1_documentos/{p['par']}_{p['estrato']}/gemelo_{gemelo}"]
            for j in range(1, len(COLUMNAS) + 1):
                c = ws.cell(row=fila, column=j, value=valores[j - 1] if j <= len(valores) else None)
                c.border = _borde()
                c.fill = tono[k % 2]
                c.alignment = Alignment(vertical="center")
            ws.cell(row=fila, column=4).font = Font(bold=True)
            for j in (SOLO_ASISTIDA if via == "manual" else SOLO_MANUAL):
                ws.cell(row=fila, column=j).fill = gris
            for j in COLUMNAS_DE_TIEMPO:
                ws.cell(row=fila, column=j).number_format = "@"
            fila += 1
        if k == mitad:
            ws.cell(row=fila, column=1, value="PAUSA de 15 minutos. Duración real (mm:ss):")
            ws.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=6)
            ws.cell(row=fila, column=COL_TOTAL).number_format = "@"
            for j in range(1, len(COLUMNAS) + 1):
                ws.cell(row=fila, column=j).fill = PatternFill("solid", fgColor="FFF2CC")
                ws.cell(row=fila, column=j).border = _borde()
            ws.cell(row=fila, column=1).font = Font(bold=True)
            fila += 1
    ultima = fila - 1
    for j in COLUMNAS_DE_TIEMPO:
        letra = get_column_letter(j)
        validacion_tiempo.add(f"{letra}{PRIMERA_FILA}:{letra}{ultima}")
    letra = get_column_letter(COLUMNAS_DE_TIEMPO[0])
    validacion_tiempo.formula1 = (f'AND(ISNUMBER(FIND(":",{letra}{PRIMERA_FILA})),LEN({letra}{PRIMERA_FILA})<=6,'
                                  f'ISNUMBER(--LEFT({letra}{PRIMERA_FILA},FIND(":",{letra}{PRIMERA_FILA})-1)),'
                                  f'ISNUMBER(--MID({letra}{PRIMERA_FILA},FIND(":",{letra}{PRIMERA_FILA})+1,2)))')
    letra = get_column_letter(COL_INCOMPLETO)
    validacion_si_no.add(f"{letra}{PRIMERA_FILA}:{letra}{ultima}")

    anchos = [5, 8, 7, 10, 7, 30, 10] + [11] * len(SECCIONES) + [12, 9, 9, 11, 22, 11, 34]
    for j, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[get_column_letter(j)].width = ancho
    ws.freeze_panes = ws.cell(row=PRIMERA_FILA, column=COL_TOTAL)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = f"{PRIMERA_FILA - 1}:{PRIMERA_FILA - 1}"
    return ws


def generar(kit, salida):
    if os.path.exists(salida):
        raise FileExistsError(f"{salida} ya existe: no se sobrescribe, para no perder apuntes.")
    asignacion = _asignacion(kit)
    wb = Workbook()
    ws = wb.active
    ws.title = "Instrucciones"
    for linea in INSTRUCCIONES:
        ws.append([linea])
        ws.cell(ws.max_row, 1).alignment = Alignment(wrap_text=True)
    ws["A1"].font = Font(bold=True, size=14)
    ws.column_dimensions["A"].width = 150
    for codigo in sorted({str(a["codigo_sesion"]) for a in asignacion}):
        _hoja_de_sesion(wb, codigo, [a for a in asignacion if str(a["codigo_sesion"]) == codigo])

    ws = wb.create_sheet("Cuestionario_SUS")
    ws.append(["Cuestionario de usabilidad del prototipo (SUS). Sin código ni nombre."])
    ws.append(["Marque de 1 (totalmente en desacuerdo) a 5 (totalmente de acuerdo). Enunciados de Brooke (1996), traducción del autor."])
    ws.append(["N.º", "Enunciado", "1", "2", "3", "4", "5"])
    for i, texto in enumerate(SUS, start=1):
        ws.append([i, texto, "☐", "☐", "☐", "☐", "☐"])
    ws.append([])
    ws.append([None, "¿Prefiere cargar los archivos al prototipo en lugar de digitar el formulario?  ☐ Sí   ☐ No"])
    ws["A1"].font = Font(bold=True, size=13)
    for c in ws[3]:
        c.font = Font(bold=True)
    ws.column_dimensions["B"].width = 85
    for col in "CDEFG":
        ws.column_dimensions[col].width = 5
    ws.page_setup.orientation = "portrait"
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws = wb.create_sheet("SUS_respuestas")
    ws.append(["respondiente", "rol"] + [f"p{i}" for i in range(1, 11)] + ["prefiere_cargar_archivos"])
    for i in range(1, len({a["codigo_sesion"] for a in asignacion}) + 1):
        ws.append([i, "gestor"])
    for c in ws[1]:
        c.font = Font(bold=True)
    wb.save(salida)
    return salida


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kit")
    ap.add_argument("--salida", default=None)
    args = ap.parse_args(argv)
    salida = args.salida or os.path.join(args.kit, "7_hoja_de_apuntes.xlsx")
    try:
        generar(args.kit, salida)
    except FileExistsError as e:
        print(e, file=sys.stderr)
        return 2
    print(f"Hoja de apuntes escrita en {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
