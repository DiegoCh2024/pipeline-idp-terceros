# Limpieza de datos personales en el historial de git

Este procedimiento deja el repositorio sin datos personales en ningún commit accesible. Lo ejecuta el autor: reescribir el
historial y publicar a la fuerza son acciones que no se delegan. El escáner de este proyecto
(`scripts/privacidad/escanear_historial.py`) sirve para decidir qué limpiar y para comprobar que quedó limpio.

## 1. Qué encuentra y qué no encuentra el escáner

Revisa, en cada línea que un commit agrega, cuatro tipos de dato y los binarios sensibles. **Nunca imprime el valor:** solo
commit, archivo, tipo y número de coincidencias.

| Tipo | Qué busca |
|---|---|
| `nit` | 9 o 10 dígitos, con o sin puntos y con o sin dígito de verificación |
| `cedula` | un número de 6 a 10 dígitos pegado a «C.C.», «CC» o «cédula» |
| `cuenta` | cualquier secuencia de 10 a 20 dígitos |
| `correo` | direcciones de correo fuera de los dominios reservados para pruebas |
| `binario` | PDF, imágenes, Excel, Word, bases de datos y comprimidos (por extensión) |

**No encuentra:** nombres de personas o empresas, direcciones, teléfonos sin contexto, ni el contenido de las imágenes y de los
binarios. Esos se revisan a mano: busque en el árbol y en la ficha las expresiones «real» y «caso real» y compruebe que lo que
rodea ese texto no identifica a nadie.

La **lista blanca** (`scripts/privacidad/valores_sinteticos.txt`) declara los valores inventados por el proyecto. Agregar un valor
ahí es afirmar que no pertenece a nadie; ante la duda, no se agrega y se sustituye por uno sintético.

## 2. Diagnóstico

```bash
python scripts/privacidad/escanear_historial.py --arbol    # archivos versionados hoy
python scripts/privacidad/escanear_historial.py            # todo el historial (git log -p --all)
```

El árbol actual debe salir sin hallazgos (lo comprueba `tests/test_privacidad.py`). El historial anterior a la sustitución de los
identificadores sí los tiene, y el commit inicial incluye un archivo Word de la Fase 1 que se eliminó después pero sigue en el
historial. Mientras el escáner informe commits, hay datos accesibles en GitHub.

## 3. Reescritura con `git filter-repo`

Todo esto va **fuera del repositorio de trabajo**, en una carpeta privada (por ejemplo `../privado/`) que no se versiona.

1. **Respaldo previo.** Una copia completa, para poder volver atrás si algo sale mal:
   ```bash
   git clone --mirror <url-del-repositorio> ../privado/respaldo-antes-de-limpiar.git
   ```
   El respaldo contiene los datos que se van a borrar: guárdelo en un lugar privado y elimínelo cuando termine.
2. **Archivo de reemplazos.** El escáner lo genera con los valores que encontró, fuera del repositorio:
   ```bash
   python scripts/privacidad/escanear_historial.py --exportar-reemplazos ../privado/reemplazos.txt
   ```
   Cada línea es `valor==>reemplazo`; el reemplazo conserva la forma (cada dígito pasa a 0, los puntos se mantienen) y los
   correos pasan a `correo@ejemplo.test`. El programa se niega a escribirlo dentro del repositorio. **Léalo completo antes de
   usarlo:** contiene los datos reales y puede traer falsos positivos (un número que no es de nadie) que conviene quitar.
3. **Clon nuevo.** `git filter-repo` trabaja sobre un clon recién hecho:
   ```bash
   git clone <url-del-repositorio> ../privado/limpieza
   cd ../privado/limpieza
   pip install git-filter-repo
   ```
4. **Reescribir.** Reemplazos de texto y eliminación de los archivos que no debían estar:
   ```bash
   git filter-repo --replace-text ../reemplazos.txt
   git filter-repo --path Fase1_Diego_Chacon_actualizado.docx --invert-paths
   ```
   Agregue un `--path <archivo> --invert-paths` por cada binario que el escáner informe y que no deba estar (el único binario
   permitido es la plantilla `docs/consentimiento-informado-prueba-real.docx`, que no tiene datos de nadie).
5. **Verificar.**
   ```bash
   python scripts/privacidad/escanear_historial.py --ruta .          # debe decir «Sin hallazgos»
   python -m pytest -q                                               # el código sigue funcionando
   git log --oneline | wc -l                                         # los mismos commits que antes
   ```
   Si el escáner todavía informa algo, vuelva al paso 2 con el repositorio ya reescrito.
6. **Publicar.** `git filter-repo` borra el remoto `origin` por seguridad; se vuelve a agregar y se publica a la fuerza:
   ```bash
   git remote add origin <url-del-repositorio>
   git push --force --all
   git push --force --tags
   ```
   Esto cambia todos los identificadores de commit. Quien tenga un clon, una copia o una bifurcación debe descartarlos y clonar
   de nuevo. GitHub puede conservar en caché los commits viejos y sus enlaces directos durante un tiempo: si el repositorio es
   privado y no tiene bifurcaciones, el riesgo es bajo; si hubo colaboradores o bifurcaciones, pida a GitHub Support que
   recolecte la basura del repositorio y que invalide las vistas en caché.
7. **Después.** Borre `../privado/reemplazos.txt` y el respaldo cuando compruebe que todo está bien, y deje constancia en el
   informe de que el procedimiento se hizo, sin incluir ningún valor.

## 4. Alternativa: repositorio nuevo sin historial

Si no hace falta conservar el historial de commits:

```bash
git archive --format=tar HEAD | tar -x -C ../repositorio-nuevo     # solo el árbol actual, sin .git
cd ../repositorio-nuevo && git init && git add . && git commit -m "Versión inicial sin historial"
python scripts/privacidad/escanear_historial.py --ruta .           # un solo commit: debe salir limpio
```

Se crea un repositorio nuevo en GitHub y se publica ahí. Después se elimina el repositorio viejo, lo que borra de verdad todo el
historial (con `filter-repo` quedan los identificadores viejos en la caché de GitHub un tiempo). Se pierde la historia de
decisiones, que la ficha y los mensajes de commit documentan, de modo que conviene exportar `git log` a un archivo privado antes.

## 5. Consentimientos y evidencia

Los consentimientos firmados por los participantes **no van en el repositorio**: se archivan fuera, en un lugar con acceso
restringido, y el informe documenta que existen y cuántos son, sin incluirlos (Ley 1581 de 2012).

## 6. Mantenimiento

`tests/test_privacidad.py` corre el escáner sobre el árbol en cada ejecución de las pruebas y falla si aparece un valor fuera de
la lista blanca. El historial se revisa a mano con el comando del paso 2 antes de cada publicación.
