# -*- coding: utf-8 -*-
"""M2 del plan de cierre de brechas: el inventario único de documentos y su resumen."""
import copy
import importlib.util
import os

import pytest
import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("inventario_resumen", os.path.join(RAIZ, "scripts", "inventario_resumen.py"))
inv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inv)


def _doc(i, **cambios):
    base = {"id": f"D{i:03d}", "tipo": "rut", "origen": "sintetico", "formato": "nativo", "emisor": None,
            "tipo_persona": "juridica", "vigencia_a_la_carga": "vigente", "conjunto": "desarrollo",
            "motivo_regla_nueva": "no", "commit_regla": None}
    base.update(cambios)
    return base


def test_el_inventario_del_repositorio_es_valido_y_su_resumen_se_genera():
    inventario = inv.cargar()
    assert inventario["version"] == 1
    texto = inv.resumen(inventario)
    assert "Total:" in texto and "Por tipo de documento y origen" in texto


def test_el_inventario_del_repositorio_no_trae_identificadores():
    texto = open(inv.RUTA_INVENTARIO, encoding="utf-8").read()
    import re
    assert not re.search(r"\b\d{9,}\b", re.sub(r"#.*", "", texto).replace("0000000", "")), \
        "el inventario no debe contener NIT, cédulas ni cuentas"


def test_cuenta_por_tipo_origen_formato_y_conjunto():
    inventario = {"documentos": [
        _doc(1, tipo="rut", origen="real"),
        _doc(2, tipo="cc", emisor="Cámara A", formato="escaneado"),
        _doc(3, tipo="cb", emisor="Banco A", origen="real", conjunto="reservado"),
        _doc(4, tipo="cb", emisor="Banco B", conjunto="reservado"),
    ]}
    texto = inv.resumen(inventario)
    assert "Total: 4 documentos." in texto
    assert "| RUT | 1 | 1 | 0 |" in texto
    assert "| Certificación bancaria | 2 | 1 | 1 |" in texto
    assert "| reservado | 2 | 0 | 0 | 2 |" in texto
    assert "| Banco A | 1 |" in texto and "| Banco B | 1 |" in texto


def test_la_proporcion_de_documentos_de_desarrollo_que_motivaron_una_regla():
    inventario = {"documentos": [
        _doc(1, motivo_regla_nueva="si", commit_regla="abc1234"),
        _doc(2, motivo_regla_nueva="si", commit_regla="def5678"),
        _doc(3), _doc(4),
        _doc(5, conjunto="reservado"),
    ]}
    assert "| 4 | 2 | 50.0 % |" in inv.resumen(inventario)


def test_acepta_si_y_no_sin_comillas_aunque_yaml_los_lea_como_booleanos():
    inventario = yaml.safe_load("documentos:\n  - {id: D001, tipo: rut, origen: sintetico, formato: nativo, emisor: null, "
                                "tipo_persona: juridica, vigencia_a_la_carga: vigente, conjunto: desarrollo, "
                                "motivo_regla_nueva: no, commit_regla: null}\n")
    assert inv.validar(inventario)[0]["motivo_regla_nueva"] is False
    assert "Total: 1 documentos." in inv.resumen(inventario)


@pytest.mark.parametrize("cambios,fragmento", [
    ({"tipo": "pasaporte"}, "tipo="),
    ({"origen": "copiado"}, "origen="),
    ({"formato": "foto"}, "formato="),
    ({"tipo": "cb", "emisor": None}, "debe indicar el emisor"),
    ({"emisor": "Banco A"}, "el RUT no tiene emisor"),
    ({"motivo_regla_nueva": "si"}, "no indica el commit"),
    ({"commit_regla": "abc1234"}, "dice que no motivó"),
    ({"conjunto": "reservado", "motivo_regla_nueva": "si", "commit_regla": "abc1234"}, "reservado no puede"),
    ({"id": "123"}, "D001, D002"),
])
def test_rechaza_los_valores_inadmisibles_con_un_mensaje_claro(cambios, fragmento):
    with pytest.raises(inv.InventarioInvalido) as e:
        inv.validar({"documentos": [_doc(1, **cambios)]})
    assert fragmento in str(e.value)


def test_rechaza_codigos_repetidos_y_campos_ausentes():
    sin_campo = copy.deepcopy(_doc(2))
    del sin_campo["formato"]
    with pytest.raises(inv.InventarioInvalido) as e:
        inv.validar({"documentos": [_doc(1), _doc(1), sin_campo]})
    mensaje = str(e.value)
    assert "código repetido" in mensaje and "falta el campo formato" in mensaje


def test_informa_todos_los_problemas_y_no_solo_el_primero():
    with pytest.raises(inv.InventarioInvalido) as e:
        inv.validar({"documentos": [_doc(1, tipo="x"), _doc(2, origen="y")]})
    assert "D001" in str(e.value) and "D002" in str(e.value)


def test_la_linea_de_comandos_termina_con_uno_si_el_inventario_es_invalido(tmp_path, capsys):
    ruta = tmp_path / "inv.yaml"
    ruta.write_text(yaml.safe_dump({"documentos": [_doc(1, tipo="x")]}), encoding="utf-8")
    assert inv.main(["--inventario", str(ruta)]) == 1
    assert "no es uno de" in capsys.readouterr().err
