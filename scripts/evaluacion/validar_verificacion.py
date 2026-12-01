# -*- coding: utf-8 -*-
"""
Revisa una plantilla de verificación diligenciada antes de usarla en la evaluación: que no falte nada, que los formatos sean
coherentes y que no se haya colado un dato real. NUNCA imprime un valor: solo el código del documento y el nombre del campo.

Comprueba:
  - documentos: código único, tipo, tipo de persona y fuente válidos, y (con el inventario) que existan y sean del conjunto;
  - campos: una fila por cada campo crítico de su tipo; ninguno pendiente; «verificado» con valor y «ausente» sin valor;
  - formatos: NIT de 9 o 10 dígitos, dígito de verificación que corresponde al NIT (un DV que no cuadra suele ser un error de
    transcripción), fechas, correo, teléfono, número de cuenta, CIIU y año renovado;
  - personas verificadas, la casilla 53 de cada RUT (hoja Responsabilidades_verificadas) y la fecha de referencia de la
    hoja Parametros;
  - con --originales: que ninguna celda contenga un identificador original (la verdad de referencia de un documento sustituido es
    el valor sintético, nunca el real);
  - que el archivo no quede dentro del repositorio sin estar ignorado por git.

Uso:
    python scripts/evaluacion/validar_verificacion.py verificacion.xlsx [--inventario docs/inventario.yaml]
        [--originales ../privado/originales.txt] [--permitir-pendientes]
Termina con código 1 si hay errores, 0 si no.
"""
import argparse
import importlib.util
import io
import os
import re
import sys
from datetime import date, datetime

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


oe4 = _cargar("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
ver = _cargar("verificar_anonimizacion", os.path.join(RAIZ, "scripts", "verificar_anonimizacion.py"))
ext = _cargar("evaluar_extraccion_val", os.path.join(AQUI, "evaluar_extraccion.py"))
from idp_terceros.rut import calcular_dv_nit  # noqa: E402

TIPOS = {"rut", "camara_comercio", "certificacion_bancaria"}
FUENTES = {"nativo", "escaneado"}
PERSONAS = {"natural", "juridica", "jurídica"}
INVENTARIO_A_TIPO = {"rut": "rut", "cc": "camara_comercio", "cb": "certificacion_bancaria"}
FECHAS = ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y")


def _vacio(v):
    return v is None or str(v).strip() == ""


def _es_fecha(valor):
    if isinstance(valor, (date, datetime)):
        return True
    for formato in FECHAS:
        try:
            datetime.strptime(str(valor).strip(), formato)
            return True
        except ValueError:
            continue
    return False


def _formato(campo, valor, fila, persona=None):
    """Mensaje si el valor no tiene el formato esperado para ese campo, o None."""
    texto = str(valor).strip()
    digitos = re.sub(r"\D", "", texto)
    if campo == "nit" and persona == "natural":
        # El NIT de una persona natural es su número de cédula, que puede tener menos de 9 dígitos
        if not 6 <= len(digitos) <= 11:
            return "el NIT de una persona natural debe tener de 6 a 10 dígitos (más el DV)"
    elif campo == "nit" and len(digitos) not in (9, 10):
        return "el NIT debe tener 9 o 10 dígitos"
    if campo == "dv" and not re.fullmatch(r"\d", digitos):
        return "el DV es un solo dígito"
    if campo.startswith("fecha") and not _es_fecha(valor):
        return "la fecha no se puede leer (use DD-MM-AAAA o AAAA-MM-DD)"
    if campo == "correo_electronico" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", texto):
        return "el correo no tiene forma de correo"
    if campo.startswith("telefono") and not 7 <= len(digitos) <= 10:
        return "el teléfono debe tener de 7 a 10 dígitos"
    if campo == "numero_cuenta" and not 6 <= len(digitos) <= 20:
        return "el número de cuenta debe tener de 6 a 20 dígitos"
    if campo in ("ciiu_principal", "actividad_principal_codigo") and len(digitos) != 4:
        return "el código de actividad económica tiene 4 dígitos"
    if campo == "ultimo_ano_renovado" and not re.fullmatch(r"20\d\d", digitos):
        return "el año renovado debe ser un año de cuatro dígitos"
    return None


def validar_casilla_53(datos):
    """(errores, pendientes) de la hoja de la casilla 53: una fila por cada RUT, códigos de uno o dos dígitos, «verificado» con
    códigos y «ausente» sin ellos. Si la plantilla no tiene la hoja (anterior al borrador 41), no hay nada que revisar."""
    filas = datos.get(ext.HOJA_CASILLA_53)
    if filas is None:
        return [], 0
    ruts = {str(d.get("doc_id")) for d in datos.get("Documentos", []) if d.get("tipo_documento") == "rut"}
    errores, pendientes, vistos = [], 0, set()
    for f in filas:
        i, codigos = str(f.get("doc_id")), f.get("codigos")
        estado = str(f.get("estado") or "").strip().lower() or ("pendiente" if _vacio(codigos) else "verificado")
        if i not in ruts:
            errores.append((i, "casilla 53 de un documento que no es un RUT de la hoja Documentos"))
            continue
        if i in vistos:
            errores.append((i, "casilla 53 repetida"))
        vistos.add(i)
        if estado == "pendiente":
            pendientes += 1
            errores.append((i, "casilla 53: pendiente"))
        elif estado == "ausente":
            if not _vacio(codigos):
                errores.append((i, "casilla 53: marcada ausente pero trae códigos"))
        elif estado == "verificado":
            if _vacio(codigos):
                errores.append((i, "casilla 53: marcada verificada pero sin códigos"))
            else:
                try:
                    ext.codigos_casilla_53(codigos)
                except ValueError as e:
                    errores.append((i, f"casilla 53: {e}"))
        else:
            errores.append((i, f"casilla 53: estado {estado!r} no válido"))
    for i in sorted(ruts - vistos):
        errores.append((i, "falta la fila de la casilla 53"))
    return errores, pendientes


def validar(datos, inventario=None, conjunto="reservado", identificadores=None, permitir_pendientes=False):
    """(errores, resumen). Cada error es (código de documento o '-', mensaje); nunca lleva un valor."""
    errores, resumen = [], {"documentos": 0, "campos": 0, "pendientes": 0}
    documentos = datos.get("Documentos", [])
    ids_vistos, tipo_de, persona_de = set(), {}, {}
    inv = {str(d["id"]): d for d in (inventario or {}).get("documentos", []) or []}
    for d in documentos:
        i = str(d.get("doc_id"))
        resumen["documentos"] += 1
        if i in ids_vistos:
            errores.append((i, "código de documento repetido"))
        ids_vistos.add(i)
        if d.get("tipo_documento") not in TIPOS:
            errores.append((i, "tipo_documento inválido"))
        if str(d.get("tipo_persona", "")).lower() not in PERSONAS:
            errores.append((i, "tipo_persona inválido"))
        if d.get("fuente") not in FUENTES:
            errores.append((i, "fuente inválida (nativo o escaneado)"))
        tipo_de[i] = d.get("tipo_documento")
        persona_de[i] = str(d.get("tipo_persona", "")).lower()
        if inventario is not None:
            if i not in inv:
                errores.append((i, "no está en el inventario"))
            else:
                if INVENTARIO_A_TIPO.get(inv[i].get("tipo")) != d.get("tipo_documento"):
                    errores.append((i, "el tipo no coincide con el del inventario"))
                if conjunto and inv[i].get("conjunto") != conjunto:
                    errores.append((i, f"en el inventario no es del conjunto {conjunto}"))
    if inventario is not None:
        for i, d in inv.items():
            if conjunto and d.get("conjunto") == conjunto and i not in ids_vistos:
                errores.append((i, "está en el inventario y falta en la plantilla"))

    filas = {}
    for f in datos.get("Campos_verificados", []):
        clave = (str(f.get("doc_id")), f.get("campo"))
        resumen["campos"] += 1
        if str(f.get("doc_id")) not in tipo_de:
            errores.append((str(f.get("doc_id")), "tiene campos pero no está en la hoja Documentos"))
            continue
        if clave in filas:
            errores.append((clave[0], f"campo {clave[1]} repetido"))
        filas[clave] = f
    for i, tipo in tipo_de.items():
        for campo in oe4.CAMPOS_CRITICOS.get(tipo, []):
            f = filas.get((i, campo))
            if f is None:
                errores.append((i, f"falta la fila del campo {campo}"))
                continue
            estado, valor = str(f.get("estado") or "").strip().lower(), f.get("valor_verificado")
            if not estado:
                estado = "pendiente" if _vacio(valor) else "verificado"
            if estado not in ("pendiente", "verificado", "ausente"):
                errores.append((i, f"campo {campo}: estado {estado!r} no válido"))
            elif estado == "pendiente":
                resumen["pendientes"] += 1
                if not permitir_pendientes:
                    errores.append((i, f"campo {campo}: pendiente"))
            elif estado == "verificado" and _vacio(valor):
                errores.append((i, f"campo {campo}: marcado verificado pero sin valor"))
            elif estado == "ausente" and not _vacio(valor):
                errores.append((i, f"campo {campo}: marcado ausente pero trae un valor"))
            elif estado == "verificado":
                problema = _formato(campo, valor, f, persona_de.get(i))
                if problema:
                    errores.append((i, f"campo {campo}: {problema}"))
        for (di, campo) in list(filas):
            if di == i and campo not in oe4.CAMPOS_CRITICOS.get(tipo, []):
                errores.append((i, f"campo {campo} no es crítico para {tipo}"))
    # El DV debe corresponder al NIT (solo cuando ambos están verificados)
    for i in tipo_de:
        nit, dv = filas.get((i, "nit")), filas.get((i, "dv"))
        if nit and dv and not _vacio(nit.get("valor_verificado")) and not _vacio(dv.get("valor_verificado")):
            n, d = re.sub(r"\D", "", str(nit["valor_verificado"])), re.sub(r"\D", "", str(dv["valor_verificado"]))
            n = n[:-1] if len(n) == 10 and not d else n
            if len(n) == 9 and d and str(calcular_dv_nit(n)) != d:
                errores.append((i, "el DV no corresponde al NIT: revise la transcripción"))
    for f in datos.get("Personas_verificadas", []):
        if str(f.get("doc_id")) not in tipo_de:
            errores.append((str(f.get("doc_id")), "personas verificadas de un documento que no está en la hoja Documentos"))
        elif not re.fullmatch(r"\d{5,12}", re.sub(r"\D", "", str(f.get("numero_identificacion") or ""))):
            errores.append((str(f.get("doc_id")), "una identificación de persona no tiene forma de número de identificación"))
    errores_53, pendientes_53 = validar_casilla_53(datos)
    resumen["pendientes"] += pendientes_53
    errores += [e for e in errores_53 if not (permitir_pendientes and e[1].endswith("pendiente"))]
    try:
        if oe4.fecha_referencia_de(datos) is None:
            errores.append(("-", "falta fecha_referencia en la hoja Parametros"))
    except ValueError:
        errores.append(("-", "fecha_referencia ilegible en la hoja Parametros"))

    if identificadores:
        for hoja in ("Documentos", "Campos_verificados", "Personas_verificadas", "Personas_manual", "Digitacion_manual"):
            for fila in datos.get(hoja, []):
                celdas = " ".join(str(v) for v in fila.values() if v is not None)
                for indice, tipo, _ in ver.buscar_en_texto(celdas, identificadores):
                    errores.append((str(fila.get("doc_id", "-")), f"hoja {hoja}: contiene el identificador original n.º {indice} ({tipo}): "
                                                                   "la verdad de un documento sustituido es el valor sintético"))
    return errores, resumen


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("verificacion")
    parser.add_argument("--inventario", default=None, help="docs/inventario.yaml, para comprobar que los documentos existen y son del conjunto")
    parser.add_argument("--conjunto", default="reservado")
    parser.add_argument("--originales", default=None, help="lista de identificadores originales (fuera del repositorio)")
    parser.add_argument("--permitir-pendientes", action="store_true")
    args = parser.parse_args(argv)
    if ver._dentro_del_repositorio_sin_ignorar(args.verificacion):
        print("ERROR: la plantilla contiene la verdad de referencia y no puede quedar dentro del repositorio sin estar ignorada.", file=sys.stderr)
        return 1
    inventario = None
    if args.inventario:
        with io.open(args.inventario, encoding="utf-8") as f:
            inventario = yaml.safe_load(f)
    identificadores = ver.cargar_identificadores(args.originales) if args.originales else None
    datos = oe4.cargar_verificacion(args.verificacion)
    filas_53 = ext.leer_casilla_53(args.verificacion)
    if filas_53 is not None:
        datos[ext.HOJA_CASILLA_53] = filas_53
    errores, resumen = validar(datos, inventario, args.conjunto, identificadores, args.permitir_pendientes)
    for codigo, mensaje in errores:
        print(f"{codigo}  {mensaje}")
    print(f"\n{resumen['documentos']} documentos, {resumen['campos']} campos ({resumen['pendientes']} pendientes): "
          f"{len(errores)} problema(s).")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
