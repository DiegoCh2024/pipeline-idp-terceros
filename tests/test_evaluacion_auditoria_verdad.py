# -*- coding: utf-8 -*-
"""Revisión de la asesora del 27 de noviembre de 2026, tarea R06: auditoría independiente de la verdad de referencia. Los números
se arman al correr la prueba, para que este archivo no tenga cifras largas."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _av():
    spec = importlib.util.spec_from_file_location("av_r06", os.path.join(RAIZ, "scripts", "evaluacion", "auditoria_verdad.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_r06_une_los_digitos_espaciados_del_rut():
    av = _av()
    assert av.unir_digitos("NIT " + " ".join("123456789") + " 7 seccional") == "NIT 1234567897 seccional"


def test_r06_candidatos_de_una_fecha():
    av = _av()
    c = av.formas_de_fecha("08-11-2026")
    assert "08-11-2026" in c and "8 de noviembre de 2026" in c and "8 del mes de noviembre del año 2026" in c


def test_r06_codigos_de_la_casilla_53():
    av = _av()
    texto = "46. Código\n53. Código\n05- Impuesto renta\n48- Impuesto sobre las ventas\nUsuarios aduaneros Exportadores"
    assert av.codigos_casilla_53(texto) == ["05", "48"]


def test_r06_personas_del_rut_y_del_certificado():
    av = _av()
    rep, socio = "1" * 8, "9" * 9 + "3"
    rut = ("Hoja 3\nRepresentación\n100. Tipo de documento 101. Número de identificación 102. DV\nCédula de Ciudadanía 1 3 "
           + " ".join(rep) + "\n104. Primer apellido\nHoja 4\nSocios\n111. Tipo de documento\nNIT 3 1 " + " ".join(socio)
           + " COLOMBIA 1 6 9\n119. Razón social")
    assert av.personas_rut(rut) == {"representante": [rep], "socio": [socio]}
    camara = "REPRESENTANTES LEGALES\nCARGO NOMBRE IDENTIFICACIÓN\nGerente Ana C.C. No. " + ".".join(["22", "333", "444"]) \
             + "\nREFORMAS DE ESTATUTOS"
    assert av.personas_camara(camara) == ["22333444"]


def test_r06_estado_de_cada_campo():
    av = _av()
    assert av.estado(en_su_lugar=True, en_el_documento=True, en_otro_formato=False) == "coincide"
    assert av.estado(False, True, False) == "fuera de su lugar"
    assert av.estado(False, False, True) == "en otro formato"
    assert av.estado(False, False, False) == "no aparece"
