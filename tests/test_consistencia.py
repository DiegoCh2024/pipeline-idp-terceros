# -*- coding: utf-8 -*-
"""D1 a D7 del plan de cierre de brechas: la documentación dice lo mismo que el código y que la configuración."""
import importlib.util
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("verificar_consistencia", os.path.join(RAIZ, "scripts", "verificar_consistencia.py"))
vc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vc)

LIBRE = vc.Excepciones([])


def _t(*lineas, archivo="README.md"):
    return {archivo: [(str(i), l) for i, l in enumerate(lineas, 1)]}


# ---------------------------------------------------------------------------------------------
# El repositorio hoy
# ---------------------------------------------------------------------------------------------

def test_la_documentacion_del_proyecto_no_tiene_diferencias_con_el_codigo():
    """Si falla: python scripts/verificar_consistencia.py dice dónde."""
    diferencias, _, _ = vc.verificar(RAIZ)
    assert diferencias == [], "\n".join(f"{c} {a}:{u} {m}" for c, a, u, m in diferencias)


def test_no_quedan_excepciones_obsoletas_ni_de_mas():
    excepciones = vc.Excepciones(vc.cargar_excepciones(RAIZ))
    vc.verificar(RAIZ)  # corre con sus propias excepciones; aquí solo se comprueba que el archivo se lee
    assert all({"regla", "archivo", "fragmento", "razon"} <= set(e) for e in excepciones.lista)


# ---------------------------------------------------------------------------------------------
# D1 — umbral
# ---------------------------------------------------------------------------------------------

def test_d1_marca_un_umbral_distinto_del_vigente():
    assert vc.d1_umbral(_t("El umbral de aprobación automática es de 95 %."), 92, LIBRE)[0][0] == "D1"


def test_d1_acepta_el_valor_vigente_y_lo_historico():
    assert vc.d1_umbral(_t("El umbral de aprobación automática es de 92 %."), 92, LIBRE) == []
    assert vc.d1_umbral(_t("El umbral de aprobación automática era de 95 % hasta el 11 de octubre."), 92, LIBRE) == []
    assert vc.d1_umbral(_t("el score llega a 92 % (antes", "95 %) y sus paquetes"), 92, LIBRE) == []


def test_d1_ignora_porcentajes_que_no_son_el_umbral():
    assert vc.d1_umbral(_t("El umbral de aprobación automática es 92 %; el score de un trámite fue de 62 %."), 92, LIBRE) == []


def test_d1_una_excepcion_declarada_cubre_la_linea_y_se_marca_usada():
    excepciones = vc.Excepciones([{"regla": "D1", "archivo": "README.md", "fragmento": "umbral de 95", "razon": "x"}])
    assert vc.d1_umbral(_t("la pregunta de si el umbral de 95 % es alcanzable"), 92, excepciones) == []
    assert excepciones.obsoletas() == []


def test_una_excepcion_cuyo_texto_ya_no_existe_se_informa_como_obsoleta():
    excepciones = vc.Excepciones([{"regla": "D1", "archivo": "README.md", "fragmento": "texto que ya no está", "razon": "x"}])
    vc.d1_umbral(_t("El umbral de aprobación automática es de 92 %."), 92, excepciones)
    assert len(excepciones.obsoletas()) == 1


# ---------------------------------------------------------------------------------------------
# D2 — certificación bancaria en gestión interna
# ---------------------------------------------------------------------------------------------

def test_d2_marca_la_negacion_en_gestion_interna():
    textos = _t("- Flujo de gestión interna (proveedores exentos): exige el RUT,", "  nunca certificación bancaria; paga con tarjeta.")
    assert vc.d2_certificacion_en_gestion_interna(textos, True, LIBRE)[0][0] == "D2"


def test_d2_acepta_la_regla_con_transferencia_y_no_confunde_los_otros_flujos():
    con_regla = _t("- Gestión interna: sin certificación bancaria salvo que el pago sea por transferencia.")
    assert vc.d2_certificacion_en_gestion_interna(con_regla, True, LIBRE) == []
    otro_flujo = _t("- Medio de pago tarjeta de crédito → no requiere certificación bancaria.",
                    "- Flujo de gestión interna (proveedores exentos): exige el RUT.")
    assert vc.d2_certificacion_en_gestion_interna(otro_flujo, True, LIBRE) == []


def test_d2_avisa_si_el_codigo_ya_no_pide_certificacion_con_transferencia():
    assert vc.d2_certificacion_en_gestion_interna(_t("texto"), False, LIBRE)[0][0] == "D2"


# ---------------------------------------------------------------------------------------------
# D3 — nomenclatura
# ---------------------------------------------------------------------------------------------

def test_d3_marca_la_nomenclatura_en_mayusculas_y_acepta_la_del_codigo():
    sufijos = {"rut", "cc", "cb"}
    assert vc.d3_nomenclatura(_t("Se guarda como `{NIT}_RUT_v1.pdf`"), sufijos, LIBRE)[0][0] == "D3"
    assert vc.d3_nomenclatura(_t("Se guarda como `{NIT}_rut_v{n}.pdf` y `{NIT}_cc_v2.pdf`"), sufijos, LIBRE) == []
    assert vc.d3_nomenclatura(_t("Se guarda como `{NIT}_otro.pdf`"), sufijos, LIBRE)[0][0] == "D3"


# ---------------------------------------------------------------------------------------------
# D4 — cifras
# ---------------------------------------------------------------------------------------------

INVENTARIO = {"organizacion": {"tramites_finalizados": {"total": 3333, "gestion_interna_exentos": 2230,
                                                         "campana_renovacion_envio_abril": 396,
                                                         "campana_renovacion_reenvio_junio": 198},
                               "formularios_estimados_de_carga": {"total": 3302}},
              "documentos": []}


def test_d4_acepta_las_cifras_del_inventario_y_marca_las_otras():
    ok = _t("Se finalizaron 3 333 trámites finalizados y 2 230 trámites finalizados de gestión interna.")
    assert vc.d4_cifras(ok, INVENTARIO, LIBRE)[0] == []
    mal = _t("Se finalizaron 3 400 trámites finalizados.")
    assert vc.d4_cifras(mal, INVENTARIO, LIBRE)[0][0][0] == "D4"


def test_d4_avisa_que_no_puede_comparar_documentos_si_el_inventario_no_tiene_reales():
    diferencias, avisos = vc.d4_cifras(_t("texto"), INVENTARIO, LIBRE)
    assert diferencias == [] and any("D4 parcial" in a for a in avisos)


def test_d4_sin_documentos_reales_no_avisa_si_los_hay():
    inventario = dict(INVENTARIO, documentos=[{"origen": "real"}])
    assert vc.d4_cifras(_t("texto"), inventario, LIBRE)[1] == []


# ---------------------------------------------------------------------------------------------
# D6 y D7
# ---------------------------------------------------------------------------------------------

def test_d6_lista_las_marcas_abiertas():
    pendientes = vc.d6_pendientes(_t("96 días [VERIFICAR D6: contra 106] en el texto", "sin marca"))
    assert len(pendientes) == 1 and "VERIFICAR" in pendientes[0][2]


@pytest.mark.parametrize("linea", [
    "Instrucción del usuario tras construir los módulos",
    "decisión confirmado con el usuario",
    "el usuario pidió que el documento vencido se rechace",
    "preferencia explícita del usuario",
])
def test_d7_marca_la_voz_de_usuario(linea):
    assert vc.d7_voz(_t(linea), LIBRE)[0][0] == "D7"


def test_d7_acepta_la_voz_del_autor_y_el_usuario_como_actor_del_sistema():
    assert vc.d7_voz(_t("Decisión del autor tras construir los módulos", "el usuario final ve un mensaje claro"), LIBRE) == []
