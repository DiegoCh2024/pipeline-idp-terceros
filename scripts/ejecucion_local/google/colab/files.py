# -*- coding: utf-8 -*-
"""Sustituto local de `google.colab.files` para correr el cuaderno en un equipo propio (Jupyter) en lugar de Google Colab.

No forma parte del prototipo ni del código congelado: solo permite que las dos celdas del cuaderno que llaman a
`files.upload()` funcionen fuera de Colab. Igual que en Colab, `upload()` copia los archivos elegidos a la carpeta de trabajo y
devuelve un diccionario {nombre: contenido en bytes}.

Uso: poner la carpeta `scripts/ejecucion_local` en PYTHONPATH antes de abrir Jupyter (ver docs/ejecucion-local.md). Los
documentos nunca salen del equipo.

Para ejecutar sin ventanas (pruebas), la variable de entorno IDP_ARCHIVOS lista los archivos de cada llamada: los de una llamada
separados por «;» y las llamadas por «|», por ejemplo  rut1.pdf;rut2.pdf|camara1.pdf
"""
import os
import shutil

_llamada = 0


def _elegir_con_ventana():
    import tkinter
    from tkinter import filedialog

    raiz = tkinter.Tk()
    raiz.withdraw()
    raiz.attributes("-topmost", True)
    rutas = filedialog.askopenfilenames(title="Seleccione los archivos PDF", filetypes=[("PDF", "*.pdf")])
    raiz.destroy()
    return list(rutas)


def download(nombre):
    """En Colab descarga el archivo al navegador; aquí ya está en la carpeta de trabajo, así que solo avisa dónde quedó."""
    print("Archivo guardado en la carpeta de trabajo:", os.path.abspath(nombre))


def upload():
    global _llamada
    previsto = os.environ.get("IDP_ARCHIVOS")
    if previsto:
        grupos = previsto.split("|")
        rutas = [r for r in grupos[_llamada].split(";") if r] if _llamada < len(grupos) else []
    else:
        rutas = _elegir_con_ventana()
    _llamada += 1
    cargados = {}
    for ruta in rutas:
        nombre = os.path.basename(ruta)
        if os.path.abspath(ruta) != os.path.abspath(nombre):
            shutil.copyfile(ruta, nombre)
        with open(nombre, "rb") as f:
            cargados[nombre] = f.read()
    return cargados
