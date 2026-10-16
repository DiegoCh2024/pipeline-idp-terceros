"""La empresa del estudio está vigilada por la Superintendencia de Sociedades: el régimen que aplica es el SAGRILAFT.

El SARLAFT corresponde a entidades vigiladas por la Superintendencia Financiera. El proyecto no debe usar un término por el
otro. Solo se admite nombrar el SARLAFT cuando la misma línea aclara de quién es (menciona a la Superintendencia Financiera).
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVOS = (
    [RAIZ / "Pipeline_IDP_Terceros.ipynb", RAIZ / "ficha-definicion-proyecto-idp.md", RAIZ / "README.md"]
    + sorted((RAIZ / "src" / "idp_terceros").glob("*.py"))
    + sorted((RAIZ / "docs").glob("*.md"))
)


def test_no_se_usa_sarlaft_como_regimen_de_la_empresa():
    usos = []
    for ruta in ARCHIVOS:
        if not ruta.exists():
            continue
        for numero, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
            if "SARLAFT" in linea.replace("SAGRILAFT", "") and "Superintendencia Financiera" not in linea:
                usos.append(f"{ruta.relative_to(RAIZ)}:{numero}")
    assert not usos, "SARLAFT usado como régimen de la empresa (debe ser SAGRILAFT): " + ", ".join(usos)
