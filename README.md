# Pipeline IDP Terceros

Automatización del proceso de vinculación de proveedores nacionales
(Colombia) mediante extracción inteligente de documentos (IDP) — RUT,
Cámara de Comercio y certificación bancaria — con validación cruzada
contra reglas de negocio y normativa DIAN.

Proyecto de trabajo de grado. El documento de referencia con el alcance,
las reglas de negocio y el registro histórico de decisiones técnicas es
[`ficha-definicion-proyecto-idp.md`](ficha-definicion-proyecto-idp.md) —
esa ficha es la fuente de verdad del *qué* y el *por qué*; este README
describe el *cómo* correr y navegar el código.

## Stack

- **Python 3.13**, `pdfplumber` (PDF nativo) + `pytesseract`/`pdf2image`
  (OCR de PDF escaneado) para extracción de texto.
- **Gradio** para el prototipo interactivo del Módulo 1 (portal de carga).
- **rapidfuzz** (Levenshtein/Jaro-Winkler) para el cruce difuso de texto del Módulo 3.
- **SQLite** (stdlib de Python) para el ERP simulado y el log de trazabilidad del Módulo 5.
- **Pytest** para las pruebas unitarias de la lógica de negocio.
- Notebook de **Jupyter/Google Colab** como entorno de desarrollo y
  ejecución principal — pensado para que el equipo del proyecto (sin
  perfil de desarrollador) pueda correrlo sin instalar nada localmente.

## Estructura del proyecto

```
Modulo2_Extraccion_RUT.ipynb   Notebook principal — FUENTE DE VERDAD del código.
                                Contiene, en orden: catálogos DIAN, extracción de
                                RUT (nativo + OCR), Cámara de Comercio, certificación
                                bancaria, el prototipo Gradio del Módulo 1 (backoffice
                                + portal), el cruce/consolidación entre documentos del
                                Módulo 3, el score de confiabilidad + enrutamiento del
                                Módulo 4, el ERP simulado + trazabilidad del Módulo 5,
                                el repositorio documental del Módulo 6, y el flujo de
                                revisión manual + tipificación + mejora continua
                                (extensión del Módulo 1) con su pestaña en la interfaz
                                Gradio (reubicada al final del notebook por eso mismo).

src/idp_terceros/               Espejo importable del notebook, GENERADO
    rut.py                      automáticamente (no editar a mano) para que el
    camara_comercio.py          código se pueda importar desde pruebas y scripts
    certificacion_bancaria.py   sin depender de Jupyter.
    modulo1.py
    modulo3.py
    modulo4.py
    modulo5.py
    modulo6.py
    modulo7.py                  Revisión manual, tipificación y mejora continua.
    modulo1.py

scripts/
    build_src_from_notebook.py  Regenera src/idp_terceros/ a partir de las celdas
                                 del notebook. Correr después de cualquier cambio
                                 en el notebook:
                                     python scripts/build_src_from_notebook.py

tests/                           Pruebas Pytest sobre src/idp_terceros/ (catálogos,
                                 validaciones, cruces de reglas de negocio). Usan
                                 datos sintéticos — nunca PDFs reales de proveedores.

ficha-definicion-proyecto-idp.md  Ficha del proyecto: alcance, reglas de negocio,
                                   decisiones técnicas y su justificación.

Fase1_Diego_Chacon_actualizado.docx  Documento de la Fase 1 del trabajo de grado.
```

### Por qué el notebook sigue siendo la fuente de verdad

El notebook está pensado para ejecutarse en Google Colab por personas sin
perfil técnico (carga de PDFs vía `google.colab.files`, sin necesidad de
clonar el repositorio). Para no duplicar el mantenimiento, `src/` se
**genera** desde el notebook con `scripts/build_src_from_notebook.py` en
vez de mantenerse a mano — así las pruebas corren sobre exactamente el
mismo código que se ejecuta en Colab.

## Cómo correr las pruebas

```bash
pip install -r requirements.txt
python scripts/build_src_from_notebook.py   # regenerar src/ desde el notebook
python -m pytest
```

## Cómo correr el notebook

Abrir `Modulo2_Extraccion_RUT.ipynb` en Google Colab (o Jupyter local) y
ejecutar las celdas en orden. La primera celda de cada sección instala las
dependencias necesarias (`pdfplumber`, `pytesseract`, `gradio`).

## Reglas de negocio clave (resumen — el detalle vive en la ficha)

- Alcance solo Colombia: documentos de otros países se rechazan.
- Persona natural: RUT obligatorio, Cámara de Comercio opcional.
- Persona jurídica: RUT y Cámara de Comercio ambos obligatorios (salvo
  exención declarada manualmente y siempre con revisión humana).
- Medio de pago transferencia → certificación bancaria obligatoria.
- Medio de pago tarjeta de crédito → no requiere certificación bancaria.
- El NIT del RUT y el de la Cámara de Comercio deben coincidir, o el
  trámite se rechaza (evidencia de documentos de dos empresas distintas).
