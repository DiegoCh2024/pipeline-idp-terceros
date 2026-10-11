# -*- coding: utf-8 -*-
"""
Sustitución en origen: reemplaza los datos de documentos «reales» (aquí, sintéticos con la verdad conocida) por valores
sintéticos sin romper la estructura que leen los extractores. Todo es sintético.
"""
import io
import os
import random
import sys
from contextlib import redirect_stdout

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "scripts"))
import generar_documentos_sinteticos as gen  # noqa: E402
import sustituir_en_origen as sus  # noqa: E402
import verificar_anonimizacion as ver  # noqa: E402

from idp_terceros.camara_comercio import extraer_camara_comercio  # noqa: E402
from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria  # noqa: E402
from idp_terceros.rut import calcular_dv_nit, extraer_rut  # noqa: E402


def _con_puntos(n):
    return gen._numero_con_puntos(n, True)


@pytest.fixture(scope="module")
def caso(tmp_path_factory):
    """Una persona jurídica «real» (sintética) con representantes y socios, y su sustitución."""
    base = tmp_path_factory.mktemp("sustitucion")
    originales = base / "originales"
    verdades = gen.generar(61, 12, str(originales), tipo="juridica")
    v = next(x for x in verdades if len(x["representantes"]) >= 2 and x["socios"])
    salida = base / "sustituidos"
    archivos = [str(originales / v["archivos"][k]) for k in ("rut", "camara", "certificacion_bancaria")]
    texto = io.StringIO()
    with redirect_stdout(texto):
        estado = sus.sustituir("P01", archivos, str(salida), comprobar=True)
    return {"v": v, "salida": salida, "estado": estado, "stdout": texto.getvalue(), "archivos": archivos}


def _valores_reales(v):
    lista = [v["nit"], _con_puntos(v["nit"]), v["nit"] + v["dv"], v["nombre"], v["correo"], v["telefono"],
             v["numero_cuenta"], v["direccion"]]
    for r in v["representantes"]:
        lista += [r["numero"], _con_puntos(r["numero"]), r["nombre_rut"], r["nombre_camara"]]
    for s in v["socios"]:
        lista += [s["numero"], s["nombre"]]
    return lista


def test_termina_bien_y_crea_los_tres_documentos(caso):
    assert caso["estado"] == 0
    assert sorted(os.listdir(caso["salida"])) == ["P01_BANCO.pdf", "P01_CAMARA.pdf", "P01_RUT.pdf"]


def test_ningun_valor_original_queda_en_las_salidas(caso, tmp_path):
    lista = tmp_path / "originales.txt"
    lista.write_text("\n".join(_valores_reales(caso["v"])), encoding="utf-8")
    ids = ver.cargar_identificadores(str(lista))
    r = ver.revisar([str(caso["salida"])], ids, imprimir=lambda *_: None)
    assert r[0] == 0


def test_la_salida_de_la_herramienta_no_imprime_valores(caso):
    for valor in _valores_reales(caso["v"]):
        assert str(valor) not in caso["stdout"]


def test_los_extractores_leen_la_estructura_del_documento_sustituido(caso):
    v, s = caso["v"], caso["salida"]
    rut = extraer_rut(str(s / "P01_RUT.pdf"))
    cam = extraer_camara_comercio(str(s / "P01_CAMARA.pdf"))
    cb = extraer_certificacion_bancaria(str(s / "P01_BANCO.pdf"))
    assert rut["estado"] == "OK" and cam["estado"] == "OK"
    assert len(rut["representantes"]) == len(v["representantes"]) and len(rut["socios"]) == len(v["socios"])
    assert len(cam["representantes"]) == len(v["representantes"])
    campos = rut["campos"]
    assert sorted(r["codigo"] for r in rut["responsabilidades"]) == sorted(v["responsabilidades"])
    assert campos["actividad_principal_codigo"]["valor"] == v["ciiu"]  # lo que no identifica se conserva
    assert campos["fecha_generacion_documento"]["valor"] == v["fecha_rut"]
    assert campos["nit"]["valor"] != v["nit"]


def test_el_nit_nuevo_tiene_digito_valido_y_es_el_mismo_en_los_tres_documentos(caso):
    s = caso["salida"]
    rut = extraer_rut(str(s / "P01_RUT.pdf"))["campos"]
    cam = extraer_camara_comercio(str(s / "P01_CAMARA.pdf"))["campos"]
    nit, dv = rut["nit"]["valor"], rut["dv"]["valor"]
    assert str(calcular_dv_nit(nit)) == dv
    assert cam["nit"]["valor"] == nit and cam["dv"]["valor"] == dv
    cb = extraer_certificacion_bancaria(str(s / "P01_BANCO.pdf"))["campos"]
    assert cb["numero_identificacion_titular"]["valor"] in (nit, nit + dv)


def test_los_representantes_siguen_cruzando_entre_el_rut_y_la_camara(caso):
    s = caso["salida"]
    num_rut = sorted(r["numero_identificacion"] for r in extraer_rut(str(s / "P01_RUT.pdf"))["representantes"])
    num_cam = sorted(r["numero_identificacion"] for r in extraer_camara_comercio(str(s / "P01_CAMARA.pdf"))["representantes"])
    assert num_rut == num_cam
    assert not set(num_rut) & {r["numero"] for r in caso["v"]["representantes"]}


def test_los_nombres_son_consistentes_entre_documentos(caso):
    """El titular de la cuenta sigue siendo la razón social del RUT."""
    s = caso["salida"]
    razon = extraer_rut(str(s / "P01_RUT.pdf"))["campos"]["razon_social"]["valor"]
    titular = extraer_certificacion_bancaria(str(s / "P01_BANCO.pdf"))["campos"]["nombre_titular"]["valor"]
    assert ver.normalizar(razon).rstrip(".") == ver.normalizar(titular).rstrip(".")
    assert ver.normalizar(razon) != ver.normalizar(caso["v"]["nombre"])


def test_la_comprobacion_de_lectura_no_reporta_diferencias(caso):
    assert "DIFIEREN" not in caso["stdout"] and caso["stdout"].count("los extractores leen lo mismo") == 3


def test_el_correo_y_la_direccion_se_reemplazan_por_valores_genericos(caso):
    import pdfplumber
    with pdfplumber.open(caso["salida"] / "P01_RUT.pdf") as pdf:
        texto = pdf.pages[0].extract_text()
    assert "@ejemplo.test" in texto and caso["v"]["correo"] not in texto and "CALLE" in texto


def test_el_pdf_nuevo_no_trae_metadatos_del_original_y_lleva_su_leyenda(caso):
    import pdfplumber
    with pdfplumber.open(caso["salida"] / "P01_BANCO.pdf") as pdf:
        assert pdf.metadata.get("Title") == "Documento de P01" and not pdf.metadata.get("Author")
        assert "datos sustituidos para prueba" in pdf.pages[0].extract_text()


def test_la_misma_semilla_da_las_mismas_salidas(caso, tmp_path):
    destino = tmp_path / "otra"
    with redirect_stdout(io.StringIO()):
        sus.sustituir("P01", caso["archivos"], str(destino))
    for nombre in os.listdir(caso["salida"]):
        assert (destino / nombre).read_bytes() == (caso["salida"] / nombre).read_bytes()


def test_una_persona_natural_tambien_se_sustituye(tmp_path):
    verdad = gen.generar(62, 1, str(tmp_path / "o"), tipo="natural")[0]
    archivos = [str(tmp_path / "o" / verdad["archivos"][k]) for k in ("rut", "certificacion_bancaria")]
    with redirect_stdout(io.StringIO()):
        assert sus.sustituir("P02", archivos, str(tmp_path / "s"), comprobar=True) == 0
    rut = extraer_rut(str(tmp_path / "s" / "P02_RUT.pdf"))
    assert rut["estado"] == "OK" and rut["tipo_persona"] == "natural"
    assert rut["campos"]["nit"]["valor"] != verdad["nit"]
    assert rut["campos"]["numero_identificacion"]["valor"] == rut["campos"]["nit"]["valor"]  # NIT = cédula, igual de consistente


def test_un_pdf_escaneado_se_rechaza_con_un_mensaje_claro(tmp_path, capsys):
    verdad = gen.generar(63, 1, str(tmp_path / "o"), tipo="natural", degradar="escaneo")[0]
    escaneado = str(tmp_path / "o" / verdad["archivos"]["rut_escaneo"])
    assert sus.main(["P03", escaneado, "--salida", str(tmp_path / "s")]) == 3
    assert "no tiene capa de texto" in capsys.readouterr().out


def test_el_codigo_del_participante_no_puede_llevar_un_nombre(tmp_path, capsys):
    assert sus.main(["Juan_Perez", str(tmp_path / "x.pdf")]) == 3


def test_el_mapa_de_equivalencias_no_se_guarda_dentro_del_repositorio(caso, tmp_path):
    destino_en_repo = os.path.join(os.path.dirname(AQUI), "mapa_temporal_de_prueba.json")
    try:
        with redirect_stdout(io.StringIO()):
            codigo = sus.sustituir("P01", caso["archivos"], str(tmp_path / "s2"), mapa_salida=destino_en_repo)
        assert codigo == 3 and not os.path.exists(destino_en_repo)
    finally:
        if os.path.exists(destino_en_repo):
            os.remove(destino_en_repo)


def test_el_mapa_fuera_del_repositorio_se_guarda_con_las_equivalencias(caso, tmp_path):
    mapa = tmp_path / "mapa.json"
    with redirect_stdout(io.StringIO()):
        assert sus.sustituir("P01", caso["archivos"], str(tmp_path / "s3"), mapa_salida=str(mapa)) == 0
    assert mapa.exists() and caso["v"]["nit"] in mapa.read_text(encoding="utf-8")


def test_un_dato_que_los_extractores_no_leen_queda_marcado_para_revision(tmp_path):
    """Una hoja adicional del RUT (contador, establecimientos) no se lee; si trae un nombre, debe avisarse."""
    verdad = gen.generar(64, 1, str(tmp_path / "o"), tipo="juridica")[0]
    rut = str(tmp_path / "o" / verdad["archivos"]["rut"])
    import pdfplumber
    with pdfplumber.open(rut) as pdf:
        paginas = [(p.extract_text() or "").split("\n") for p in pdf.pages]
    paginas.append(["Hoja 5", "Contador", "ZAMBRANO QUINTANILLA ROGELIO", "Tarjeta profesional 123456"])
    con_hoja5 = str(tmp_path / "o" / "rut_con_hoja5.pdf")
    gen.escribir_pdf(paginas, con_hoja5, autoajuste=True)
    texto = io.StringIO()
    with redirect_stdout(texto):
        sus.sustituir("P04", [con_hoja5], str(tmp_path / "s"))
    salida = texto.getvalue()
    assert "línea(s) con palabras que no son etiquetas" in salida
    assert "ZAMBRANO" not in salida and "QUINTANILLA" not in salida  # el aviso no imprime las palabras


def test_una_secuencia_larga_de_digitos_sin_sustituir_queda_marcada(tmp_path):
    verdad = gen.generar(65, 1, str(tmp_path / "o"), tipo="juridica")[0]
    rut = str(tmp_path / "o" / verdad["archivos"]["rut"])
    import pdfplumber
    with pdfplumber.open(rut) as pdf:
        paginas = [(p.extract_text() or "").split("\n") for p in pdf.pages]
    paginas.append(["Hoja 5", "Cédula del contador 52 987 654 321"])
    archivo = str(tmp_path / "o" / "rut_con_cedula.pdf")
    gen.escribir_pdf(paginas, archivo, autoajuste=True)
    texto = io.StringIO()
    with redirect_stdout(texto):
        sus.sustituir("P05", [archivo], str(tmp_path / "s"))
    assert "secuencia(s) de 8 o más dígitos" in texto.getvalue() and "52987654321" not in texto.getvalue()


def test_sin_la_sustitucion_de_nombres_la_prueba_de_ningun_valor_original_falla(caso, tmp_path, monkeypatch):
    """Control del control: si la herramienta no sustituyera los nombres, el verificador lo vería."""
    monkeypatch.setattr(sus.Sustituidor, "registrar_nombre", lambda self, texto: None)
    with redirect_stdout(io.StringIO()):
        sus.sustituir("P06", caso["archivos"], str(tmp_path / "s"))
    lista = tmp_path / "originales.txt"
    lista.write_text("\n".join([caso["v"]["nombre"]] + [r["nombre_rut"] for r in caso["v"]["representantes"]]), encoding="utf-8")
    ids = ver.cargar_identificadores(str(lista))
    assert ver.revisar([str(tmp_path / "s")], ids, imprimir=lambda *_: None)[0] == 1
