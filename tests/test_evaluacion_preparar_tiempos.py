# -*- coding: utf-8 -*-
"""M4-a: arma la hoja `Tiempos` (un identificador por par y gestor) desde el registro detallado de la medición."""
import importlib.util
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, "scripts", "evaluacion", ruta))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


pt = _cargar("preparar_tiempos_t", "preparar_tiempos.py")
at = _cargar("analizar_tiempos_pt", "analizar_tiempos.py")


def _d(par, gestor, via, minutos, orden, **resto):
    return {"par": par, "gestor": gestor, "via": via, "minutos": minutos, "orden": orden, **resto}


def _dos_gestores():
    return [_d("PAR-01", "G01", "manual", 7.0, 1), _d("PAR-01", "G01", "asistida", 5.0, 2),
            _d("PAR-01", "G02", "manual", 6.0, 2), _d("PAR-01", "G02", "asistida", 4.5, 1)]


# ---------------------------------------------------------------------------------------------
# Identificadores
# ---------------------------------------------------------------------------------------------

def test_un_mismo_par_con_dos_gestores_no_se_pisa():
    r = pt.preparar(_dos_gestores())
    assert r["errores"] == []
    assert {f["tramite_id"] for f in r["tiempos"]} == {"PAR-01-G01", "PAR-01-G02"}
    assert r["resumen"]["pares_completos"] == 2 and r["resumen"]["gestores"] == 2
    # y el análisis ve dos pares, no uno
    assert at.analizar_tiempos(r["tiempos"], remuestreos=50)["n"] == 2


def test_cada_fila_conserva_par_gestor_y_la_columna_orden_en_1_o_2():
    fila = pt.preparar(_dos_gestores())["tiempos"][0]
    assert fila["par"] == "PAR-01" and fila["gestor"] == "G01" and fila["orden"] in (1, 2)
    assert fila["flujo"] == "gestion_interna"


# ---------------------------------------------------------------------------------------------
# Incompletos y vías faltantes
# ---------------------------------------------------------------------------------------------

def test_un_par_marcado_incompleto_sale_del_analisis_y_se_cuenta():
    filas = _dos_gestores()
    filas[2]["incompleto"] = "sí"
    r = pt.preparar(filas)
    assert {f["tramite_id"] for f in r["tiempos"]} == {"PAR-01-G01"}
    assert r["resumen"]["pares_incompletos"] == 1 and r["resumen"]["pares_completos"] == 1


def test_un_par_con_una_sola_via_se_cuenta_aparte():
    filas = _dos_gestores()[:3]
    r = pt.preparar(filas)
    assert r["resumen"]["pares_con_una_sola_via"] == 1 and r["resumen"]["pares_completos"] == 1
    assert r["errores"] == []


# ---------------------------------------------------------------------------------------------
# Errores: no se escribe nada si los datos no son confiables
# ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cambio, texto", [
    ({"via": "mixta"}, "vía"),
    ({"minutos": "abc"}, "minutos"),
    ({"minutos": -3}, "minutos"),
    ({"orden": 3}, "orden"),
])
def test_valores_invalidos_son_errores_claros(cambio, texto):
    filas = _dos_gestores()
    filas[0].update(cambio)
    r = pt.preparar(filas)
    assert r["errores"] and texto in " ".join(r["errores"]).lower()


def test_la_misma_via_dos_veces_en_un_par_y_gestor_es_error():
    filas = _dos_gestores() + [_d("PAR-01", "G01", "manual", 9.0, 1)]
    r = pt.preparar(filas)
    assert any("repetid" in e.lower() for e in r["errores"])


def test_las_dos_vias_de_un_par_no_pueden_tener_el_mismo_orden():
    filas = _dos_gestores()
    filas[1]["orden"] = 1
    assert any("orden" in e.lower() for e in pt.preparar(filas)["errores"])


def test_los_errores_nombran_el_par_y_el_gestor_pero_no_los_minutos():
    filas = _dos_gestores()
    filas[0]["minutos"] = "7777"
    filas[0]["via"] = "mixta"
    mensaje = " ".join(pt.preparar(filas)["errores"])
    assert "PAR-01" in mensaje and "G01" in mensaje and "7777" not in mensaje


# ---------------------------------------------------------------------------------------------
# Encabezados y archivo
# ---------------------------------------------------------------------------------------------

def test_los_encabezados_se_reconocen_con_acentos_mayusculas_y_sinonimos():
    filas = [{"Par": "PAR-01", "Código gestor": "G01", "Vía": "Manual", "Tiempo activo (min)": 7, "Orden": 1},
             {"Par": "PAR-01", "Código gestor": "G01", "Vía": "Asistida", "Tiempo activo (min)": 5, "Orden": 2}]
    r = pt.preparar(pt.normalizar_filas(filas))
    assert r["errores"] == [] and r["resumen"]["pares_completos"] == 1


def _libro(ruta, filas, hoja="Tiempos_detalle"):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = hoja
    columnas = list(filas[0])
    ws.append(columnas)
    for f in filas:
        ws.append([f.get(c) for c in columnas])
    wb.create_sheet("SUS").append(["respondiente", "rol"])
    wb.save(ruta)


def test_de_punta_a_punta_escribe_una_copia_con_la_hoja_tiempos(tmp_path, capsys):
    entrada, salida = tmp_path / "captura.xlsx", tmp_path / "con_tiempos.xlsx"
    _libro(entrada, _dos_gestores())
    assert pt.main([str(entrada), "--salida", str(salida)]) == 0
    from openpyxl import load_workbook
    datos = at.oe4.cargar_verificacion(str(salida))
    assert at.analizar_tiempos(datos["Tiempos"], remuestreos=50)["n"] == 2
    assert "SUS" in load_workbook(str(salida)).sheetnames, "se conservan las demás hojas del libro"
    assert "7.0" not in capsys.readouterr().out


def test_con_errores_no_escribe_la_salida_y_termina_con_2(tmp_path):
    filas = _dos_gestores()
    filas[0]["orden"] = 9
    entrada, salida = tmp_path / "captura.xlsx", tmp_path / "salida.xlsx"
    _libro(entrada, filas)
    assert pt.main([str(entrada), "--salida", str(salida)]) == 2
    assert not salida.exists()


def test_nunca_sobrescribe_el_archivo_de_entrada(tmp_path):
    entrada = tmp_path / "captura.xlsx"
    _libro(entrada, _dos_gestores())
    assert pt.main([str(entrada), "--salida", str(entrada)]) == 2


def test_la_copia_de_analisis_no_conserva_la_hoja_de_detalle(tmp_path):
    from openpyxl import load_workbook
    entrada, salida = tmp_path / "captura.xlsx", tmp_path / "analisis.xlsx"
    _libro(entrada, _dos_gestores())
    assert pt.main([str(entrada), "--salida", str(salida)]) == 0
    assert "Tiempos_detalle" not in load_workbook(str(salida)).sheetnames
    conservada = tmp_path / "con_detalle.xlsx"
    assert pt.main([str(entrada), "--salida", str(conservada), "--conservar-detalle"]) == 0
    assert "Tiempos_detalle" in load_workbook(str(conservada)).sheetnames


def test_avisa_si_el_detalle_trae_horas_del_dia(tmp_path, capsys):
    filas = _dos_gestores()
    for f in filas:
        f["Hora inicio"], f["Hora fin"] = "09:42", "09:49"
    entrada, salida = tmp_path / "captura.xlsx", tmp_path / "analisis.xlsx"
    _libro(entrada, filas)
    assert pt.main([str(entrada), "--salida", str(salida)]) == 0
    err = capsys.readouterr().err.lower()
    assert "hora" in err and "no se copi" in err
    assert "09:42" not in err


def test_se_leen_los_encabezados_de_la_hoja_de_captura_del_kit():
    filas = [{"par": "PAR-01", "codigo_sesion": "S01", "via": "manual", "tiempo_activo_min": 4.5, "orden": 1, "incompleto_si_no": "no"},
             {"par": "PAR-01", "codigo_sesion": "S01", "via": "asistida", "tiempo_activo_min": 1.6, "orden": 2, "incompleto_si_no": "no"}]
    r = pt.preparar(pt.normalizar_filas(filas))
    assert r["errores"] == [] and r["resumen"]["pares_completos"] == 1
    assert r["tiempos"][0]["tramite_id"] == "PAR-01-S01" and r["tiempos"][0]["gestor"] == "S01"
    filas[1]["incompleto_si_no"] = "sí"
    assert pt.preparar(pt.normalizar_filas(filas))["resumen"]["pares_incompletos"] == 1


def test_las_duraciones_de_las_interrupciones_no_son_horas_del_dia(tmp_path, capsys):
    filas = _dos_gestores()
    for f in filas:
        f["interrupciones_min"], f["causa_interrupcion"] = 0, None
    entrada, salida = tmp_path / "captura.xlsx", tmp_path / "analisis.xlsx"
    _libro(entrada, filas)
    assert pt.main([str(entrada), "--salida", str(salida)]) == 0
    assert "aviso" not in capsys.readouterr().err.lower()
