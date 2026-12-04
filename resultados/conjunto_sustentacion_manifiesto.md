# Manifiesto del conjunto de sustentación

Registro de la generación del conjunto de sustentación que fija `docs/conjunto-sustentacion.md`. Se escribió antes de abrir ningún
documento del conjunto en el prototipo. Los PDF no se versionan (`sinteticos*/` está en `.gitignore`).

## Generación del 3 de diciembre de 2026

| Elemento | Valor |
|---|---|
| Fecha de generación | 3 de diciembre de 2026 (el generador fecha los documentos ese día) |
| Comando | `python scripts/generar_documentos_sinteticos.py --semilla 5001 --cantidad 10 --salida sinteticos_sustentacion` |
| Código del generador | Etiqueta `version-final-tesis` del repositorio público (`be91174`), en una copia de trabajo aparte; `scripts/generar_documentos_sinteticos.py`, `scripts/casos_sembrados.py` y `src/` son iguales en esa etiqueta y en la rama de trabajo |
| Sin `--verificar` | No se extrajo ningún documento: esa opción usa el código de `src/`, que no es la versión evaluada |
| Composición | 10 terceros: 7 personas jurídicas y 3 naturales; 27 PDF (un RUT y una certificación bancaria por tercero, y un certificado de la cámara de comercio por persona jurídica) y `verdad.json` |
| Regeneración | `generar(5001, 10, carpeta, hoy=3 de diciembre de 2026)` produce los mismos 28 archivos, con las mismas huellas: los PDF no llevan fecha ni hora de creación |

### Vigencia en el prototipo

La versión evaluada (etiqueta `evaluacion-congelada`, `src/idp_terceros/parametros.py`) acepta el RUT hasta 90 días después de su
fecha y el certificado de la cámara de comercio y la certificación bancaria hasta 30 días. El generador fecha el RUT entre 0 y 60
días antes del día en que se corre, y los otros dos documentos entre 0 y 20 días antes.

El primer documento que vence es el certificado de la cámara de comercio de SYN-0007, del 13 de noviembre de 2026: el conjunto
completo pasa la regla de vigencia **hasta el 13 de diciembre de 2026**. Si la sustentación es después, se regenera con la misma
semilla en la semana de la defensa y se agrega aquí una sección con su fecha y sus huellas, antes de abrirlo en el prototipo. El
código evaluado está congelado desde el 15 de octubre de 2026, de modo que ningún conjunto generado después pudo servir para ajustar
sus reglas.

### Huellas SHA-256

| Archivo | SHA-256 |
|---|---|
| `SYN-0001_BANCO.pdf` | `88e30971a424a4b1110a2f2e63d9e0ad7a1a1dd245a8d31a131856215ea7b92c` |
| `SYN-0001_CAMARA.pdf` | `d33686ae743af5678c21091b835b4981d1f41628362aa73f9e7c029c14419789` |
| `SYN-0001_RUT.pdf` | `43df362edf444cd79d046c13bdc6af87fe3da6217b3af344637f62ebfcdf8c38` |
| `SYN-0002_BANCO.pdf` | `f824f12ecaef789dd4736fbe30105959053a977a7cddd0dc325919a5c78f66fe` |
| `SYN-0002_RUT.pdf` | `c4d8afeeb783ab169a37384049e544b3cc5f84c18ddb511a275bf18be156d1f3` |
| `SYN-0003_BANCO.pdf` | `4bc99fc762030a6a3e11b5583886f0332e6c475d0d7b5a6f3b8a2026fe6c5602` |
| `SYN-0003_CAMARA.pdf` | `89065159957845fde3dbcde59ca2fa1fc313c6676a7c9340cd5ad242847486e7` |
| `SYN-0003_RUT.pdf` | `99a6ea20417250e43dc705502611f22a1f1ba9f8ce535677c1d3fcd56d387304` |
| `SYN-0004_BANCO.pdf` | `2d79fad9225fc67fef8fc3cb51797912f5c751e3eead9ab62db9b0ae26dceaf2` |
| `SYN-0004_CAMARA.pdf` | `76bdb8486986ad6c3163ed3c6d53095ef23489a8ec941925c97122ae968de327` |
| `SYN-0004_RUT.pdf` | `b80fc1cd295b70f60ee82af87141ceb846c9a7e21d9e99756a1df23a1d465c8f` |
| `SYN-0005_BANCO.pdf` | `03b1d4f6d6e2df4d19857140f9095d10007ed56156f36556ccb9e5475340b31c` |
| `SYN-0005_RUT.pdf` | `4853c3851efe10b6c4b496d8b759b446f360b593d7c0c9d5859231b197fa9658` |
| `SYN-0006_BANCO.pdf` | `255396da9cedac98d83032a84ca810327969893a068d2cc3d2f5e604764a3c55` |
| `SYN-0006_CAMARA.pdf` | `c9253dc250a200401fbf56d37be6982aa061128024d45e48e0069d704369a469` |
| `SYN-0006_RUT.pdf` | `21d74edb9902facf2c2107f8729bce10abd4459547afc66b95c7dd034a003548` |
| `SYN-0007_BANCO.pdf` | `77dc17ad1bb355cd796b8563f9290c81869fc6c7d159fa3195a4d38ee6e7d588` |
| `SYN-0007_CAMARA.pdf` | `ddbc1edadbd489d808bac01d05dc35595c6772fbee61f1223bc5b12a13b9c1b4` |
| `SYN-0007_RUT.pdf` | `7fbccda1d65502b312f3a7efadfeba251b21b9cacdff38a35bf6fff8edc0fa59` |
| `SYN-0008_BANCO.pdf` | `15f8867d2d1aeea6ee453ccab97913e8f831f87fab755425f80a2e5747c53289` |
| `SYN-0008_CAMARA.pdf` | `212d8fc2147948802f6bca87deab8966587441ea42dd3d6715ebb7d8e73843b6` |
| `SYN-0008_RUT.pdf` | `af2145554314c75595a1bc2812a13826b060cca167aec6c817a3ff6bf0e615f6` |
| `SYN-0009_BANCO.pdf` | `9cd78fd8266d2b39f2972a1eb9f5ae2ed4ca4f8d14c7b3154376e4cd1dff6ccc` |
| `SYN-0009_RUT.pdf` | `41747d6bcb8164630f5338c18d40a7b157ecbdf716bdcba0731cb2aa924fba7f` |
| `SYN-0010_BANCO.pdf` | `cd12beacb03ffeeda5e2c2a77f04cab55e77de96f65946cc9b2ea79524fb9d2a` |
| `SYN-0010_CAMARA.pdf` | `8ad49ccbae95970e47d58fd8ccd70601743e3f08e44d03412a7d2f57a52cbacf` |
| `SYN-0010_RUT.pdf` | `cc4d5c973bc161d264396e5a710ba6e2e2086f40e9dc90b47ebb3899a48932c5` |
| `verdad.json` | `b3d32339c9595eef42719a882bbba8361fc41d7e02b71bb0cc83cd56adee65a3` |
