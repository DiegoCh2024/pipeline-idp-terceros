# -*- coding: utf-8 -*-
"""Preparación y validación de la plantilla de verificación (la verdad de referencia). Todo es sintético."""
import importlib.util
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, "scripts", "evaluacion", ruta))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


prep = _cargar("preparar_verificacion_t", "preparar_verificacion.py")
val = _cargar("validar_verificacion_t", "validar_verificacion.py")
oe4 = prep.oe4

NIT = "900123456"
DV = str(val.calcular_dv_nit(NIT))
VALORES = {"nit": NIT, "dv": DV, "razon_social": "EMPRESA SINTETICA SAS", "nombre_completo": "PERSONA SINTETICA",
           "direccion_principal": "CALLE 1 2 3", "ciudad": "BOGOTA", "correo_electronico": "contacto@ejemplo.test",
           "telefono_1": "3001234567", "actividad_principal_codigo": "4711", "fecha_generacion_documento": "01-10-2026",
           "camara_comercio_emisora": "BOGOTA", "matricula_no": "1234567", "fecha_expedicion": "01-10-2026",
           "ultimo_ano_renovado": "2026", "ciiu_principal": "4711", "banco": "BANCO DE EJEMPLO",
           "nombre_titular": "EMPRESA SINTETICA SAS", "numero_identificacion_titular": NIT, "tipo_cuenta": "AHORROS",
           "numero_cuenta": "0123456789"}

INVENTARIO = {"documentos": [
    {"id": "D101", "tipo": "rut", "origen": "real", "formato": "nativo", "emisor": None, "tipo_persona": "juridica",
     "vigencia_a_la_carga": "vigente", "conjunto": "reservado", "motivo_regla_nueva": "no", "commit_regla": None},
    {"id": "D102", "tipo": "cc", "origen": "real", "formato": "nativo", "emisor": "Cámara A", "tipo_persona": "juridica",
     "vigencia_a_la_carga": "vigente", "conjunto": "reservado", "motivo_regla_nueva": "no", "commit_regla": None},
    {"id": "D103", "tipo": "cb", "origen": "real", "formato": "escaneado", "emisor": "Banco A", "tipo_persona": "juridica",
     "vigencia_a_la_carga": "vigente", "conjunto": "reservado", "motivo_regla_nueva": "no", "commit_regla": None},
    {"id": "D001", "tipo": "rut", "origen": "sintetico", "formato": "nativo", "emisor": None, "tipo_persona": "juridica",
     "vigencia_a_la_carga": "vigente", "conjunto": "desarrollo", "motivo_regla_nueva": "no", "commit_regla": None},
]}


def _plantilla(tmp_path, fecha="2026-10-12"):
    ruta = str(tmp_path / "verificacion.xlsx")
    prep.preparar(INVENTARIO, ruta, "reservado", fecha)
    return ruta


def _llenar(ruta, cambios=None):
    """Transcribe todos los campos con valores válidos; `cambios` {(doc, campo): (valor, estado)} los altera."""
    from openpyxl import load_workbook
    wb = load_workbook(ruta)
    for fila in wb["Campos_verificados"].iter_rows(min_row=2):
        doc, campo = fila[0].value, fila[1].value
        valor, estado = VALORES.get(campo, "X"), "verificado"
        if cambios and (doc, campo) in cambios:
            valor, estado = cambios[(doc, campo)]
        fila[2].value, fila[3].value = valor, estado
    wb.save(ruta)
    return ruta


def _revisar(ruta, **kw):
    return val.validar(oe4.cargar_verificacion(ruta), **kw)


# ---------------------------------------------------------------------------------------------
# Preparación
# ---------------------------------------------------------------------------------------------

def test_prepara_un_documento_por_fila_y_un_campo_critico_por_fila_pendiente(tmp_path):
    ruta = _plantilla(tmp_path)
    datos = oe4.cargar_verificacion(ruta)
    assert [d["doc_id"] for d in datos["Documentos"]] == ["D101", "D102", "D103"]
    assert {d["tipo_documento"] for d in datos["Documentos"]} == {"rut", "camara_comercio", "certificacion_bancaria"}
    assert [d["fuente"] for d in datos["Documentos"]] == ["nativo", "nativo", "escaneado"]
    esperados = sum(len(oe4.CAMPOS_CRITICOS[t]) for t in ("rut", "camara_comercio", "certificacion_bancaria"))
    assert len(datos["Campos_verificados"]) == esperados
    assert all(f["estado"] == "pendiente" and f["valor_verificado"] is None for f in datos["Campos_verificados"])
    assert str(oe4.fecha_referencia_de(datos)).startswith("2026-10-12")


def test_no_sobrescribe_el_trabajo_hecho(tmp_path):
    ruta = _plantilla(tmp_path)
    with pytest.raises(FileExistsError):
        prep.preparar(INVENTARIO, ruta, "reservado")


def test_sin_documentos_del_conjunto_falla_con_claridad(tmp_path):
    with pytest.raises(ValueError):
        prep.preparar({"documentos": [INVENTARIO["documentos"][3]]}, str(tmp_path / "v.xlsx"), "reservado")


def test_la_linea_de_comandos_avisa_que_la_plantilla_no_va_al_repositorio(tmp_path, capsys):
    import yaml
    inv = tmp_path / "inv.yaml"
    inv.write_text(yaml.safe_dump(INVENTARIO), encoding="utf-8")
    assert prep.main([str(tmp_path / "v.xlsx"), "--inventario", str(inv), "--fecha-referencia", "2026-10-12"]) == 0
    assert "fuera del repositorio" in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------------------------

def test_una_plantilla_recien_creada_tiene_todo_pendiente(tmp_path):
    errores, resumen = _revisar(_plantilla(tmp_path), inventario=INVENTARIO)
    assert resumen["pendientes"] == resumen["campos"] > 0
    assert all("pendiente" in m for _, m in errores)
    otra = tmp_path / "otra"
    otra.mkdir()
    assert _revisar(_plantilla(otra), permitir_pendientes=True)[0] == []     # con pendientes permitidos no hay otros problemas


def test_una_plantilla_completa_y_coherente_no_tiene_problemas(tmp_path):
    errores, resumen = _revisar(_llenar(_plantilla(tmp_path)), inventario=INVENTARIO)
    assert errores == [] and resumen["pendientes"] == 0


def test_un_campo_ausente_va_sin_valor_y_es_valido(tmp_path):
    ruta = _llenar(_plantilla(tmp_path), {("D101", "correo_electronico"): (None, "ausente")})
    assert _revisar(ruta)[0] == []


@pytest.mark.parametrize("cambios,fragmento", [
    ({("D101", "dv"): (str((int(DV) + 1) % 10), "verificado")}, "el DV no corresponde al NIT"),
    ({("D101", "nit"): ("12345", "verificado")}, "el NIT debe tener 9 o 10 dígitos"),
    ({("D101", "fecha_generacion_documento"): ("ayer", "verificado")}, "la fecha no se puede leer"),
    ({("D101", "correo_electronico"): ("sin-arroba", "verificado")}, "el correo no tiene forma de correo"),
    ({("D101", "telefono_1"): ("123", "verificado")}, "el teléfono debe tener"),
    ({("D103", "numero_cuenta"): ("12", "verificado")}, "el número de cuenta debe tener"),
    ({("D102", "ultimo_ano_renovado"): ("26", "verificado")}, "el año renovado"),
    ({("D101", "ciudad"): ("BOGOTA", "ausente")}, "marcado ausente pero trae un valor"),
    ({("D101", "ciudad"): (None, "verificado")}, "marcado verificado pero sin valor"),
    ({("D101", "ciudad"): (None, "quizás")}, "no válido"),
])
def test_detecta_los_errores_de_transcripcion_y_de_forma(tmp_path, cambios, fragmento):
    errores, _ = _revisar(_llenar(_plantilla(tmp_path), cambios))
    assert any(fragmento in m for _, m in errores), errores


def test_el_nit_de_una_persona_natural_es_su_cedula_y_puede_tener_menos_de_9_digitos(tmp_path):
    from openpyxl import load_workbook
    cedula = "52" + "123" + "456"                                     # 8 dígitos, inventado
    ruta = _llenar(_plantilla(tmp_path), {("D101", "nit"): (cedula, "verificado"), ("D101", "dv"): (None, "ausente")})
    assert any("el NIT debe tener 9 o 10 dígitos" in m for _, m in _revisar(ruta)[0])   # D101 es jurídica
    wb = load_workbook(ruta)
    for fila in wb["Documentos"].iter_rows(min_row=2):
        if fila[0].value == "D101":
            fila[2].value = "natural"
    wb.save(ruta)
    assert not any("NIT" in m for _, m in _revisar(ruta)[0])


def test_detecta_filas_faltantes_repetidas_y_campos_que_no_son_criticos(tmp_path):
    from openpyxl import load_workbook
    ruta = _llenar(_plantilla(tmp_path))
    wb = load_workbook(ruta)
    hoja = wb["Campos_verificados"]
    hoja.append(["D101", "campo_inventado", "x", "verificado"])
    hoja.append(["D101", "ciudad", "BOGOTA", "verificado"])      # repetida
    hoja.delete_rows(2)                                          # falta el primer campo del primer documento
    wb.save(ruta)
    mensajes = " | ".join(m for _, m in _revisar(ruta)[0])
    assert "falta la fila del campo" in mensajes and "campo_inventado no es crítico" in mensajes and "repetido" in mensajes


def test_compara_con_el_inventario(tmp_path):
    ruta = _llenar(_plantilla(tmp_path))
    inv = {"documentos": INVENTARIO["documentos"][:2]}               # D103 no está en el inventario
    assert any("no está en el inventario" in m for _, m in _revisar(ruta, inventario=inv)[0])
    inv2 = {"documentos": INVENTARIO["documentos"] + [dict(INVENTARIO["documentos"][0], id="D199")]}
    assert any("falta en la plantilla" in m for _, m in _revisar(ruta, inventario=inv2)[0])
    mal = [dict(d) for d in INVENTARIO["documentos"]]
    mal[0]["conjunto"] = "desarrollo"
    assert any("no es del conjunto" in m for _, m in _revisar(ruta, inventario={"documentos": mal})[0])


def test_sin_fecha_de_referencia_se_avisa(tmp_path):
    errores, _ = _revisar(_llenar(_plantilla(tmp_path, fecha=None)))
    assert any("fecha_referencia" in m for _, m in errores)


def test_un_identificador_original_en_la_plantilla_se_detecta_sin_mostrarlo(tmp_path):
    ruta = _llenar(_plantilla(tmp_path), {("D101", "razon_social"): ("EMPRESA REAL INVENTADA Y SA", "verificado")})
    lista = tmp_path / "originales.txt"
    lista.write_text("EMPRESA REAL INVENTADA Y SA\n", encoding="utf-8")
    errores, _ = _revisar(ruta, identificadores=val.ver.cargar_identificadores(str(lista)))
    assert any("identificador original n.º 1" in m for _, m in errores)
    assert not any("INVENTADA" in m for _, m in errores)


def test_la_salida_nunca_imprime_un_valor(tmp_path, capsys):
    ruta = _llenar(_plantilla(tmp_path), {("D101", "razon_social"): ("EMPRESA CONFIDENCIAL ZETA", "ausente")})
    assert val.main([ruta]) == 1
    salida = capsys.readouterr().out
    assert "EMPRESA CONFIDENCIAL ZETA" not in salida and "D101" in salida and "razon_social" in salida


def test_exige_un_numero_de_identificacion_valido_en_las_personas(tmp_path):
    from openpyxl import load_workbook
    ruta = _llenar(_plantilla(tmp_path))
    wb = load_workbook(ruta)
    wb["Personas_verificadas"].append(["D101", "abc", "representante"])
    wb["Personas_verificadas"].append(["D999", "1012345678", "socio"])
    wb.save(ruta)
    mensajes = " | ".join(m for _, m in _revisar(ruta)[0])
    assert "no tiene forma de número de identificación" in mensajes and "no está en la hoja Documentos" in mensajes
