# Contexto y Estado del Proyecto (Laboratorio 2 ETL)

Este documento es una guía rápida que preparé para que el equipo pueda entender fácilmente de qué trata el proyecto, qué he estado construyendo, por qué tomé ciertas decisiones de diseño y qué nos falta por hacer. Lo escribí de forma clara y directa, como si se los estuviera platicando en una reunión.

---

## 1. ¿De qué trata este proyecto?

Básicamente, somos el equipo de datos de una tienda de tecnología que tiene 2 locales físicos y 1 tienda online. Los gerentes me plantearon **5 preguntas clave** que necesitan responder urgentemente (por ejemplo, *¿qué tienda vende más?*, *¿qué impacto tienen las promociones?* o *¿cuáles son los canales más rentables?*).

Ahorita los datos originales que nos dieron están crudos y desordenados en dos archivos diferentes: un archivo CSV gigante con todos los tickets de venta, y un archivo JSON con los catálogos de los productos, tiendas y promociones. Mi objetivo en este laboratorio es **construir una base de datos analítica (lo que llamamos un Data Warehouse)** que esté perfectamente organizada, para que cuando la gerencia haga esas 5 preguntas, el sistema no tenga que sufrir leyendo archivos sueltos, sino que les responda al instante mediante consultas súper rápidas.

---

## 2. ¿Qué he hecho hasta ahora?

Todo lo que trabajé hasta el momento ya está documentado en el `README.md` y en el código del repositorio. Ya cubrí toda la **etapa de planeación y diseño** (Partes A, B y C) y también completé el **desarrollo práctico** de crear y llenar la base de datos (Partes D y E). 

Aquí les explico a fondo qué nos pedía el laboratorio en cada punto, cómo lo resolví y por qué lo hice así:

### ✔️ Parte A: Trazabilidad de Requerimientos
* **¿Qué pedía el laboratorio?:** Nos pedían identificar exactamente qué datos necesitábamos para responder las 5 preguntas del negocio.
* **¿Cómo lo resolví?:** Agarré cada una de las 5 preguntas de los gerentes y armé una tabla donde mapeé de dónde íbamos a sacar la información (si del CSV o del JSON). 
* **¿Por qué lo hice así?:** Porque en el mundo real no puedes simplemente meter todos los datos que te encuentras a una base de datos. Si guardas "datos basura" o columnas que nadie pidió, la base de datos se vuelve lenta y cara. Con este paso me aseguré de que solo vamos a guardar lo estrictamente necesario para responderle a los jefes.

### ✔️ Parte B: Diseño del Modelo Dimensional (Método Kimball)
* **¿Qué pedía el laboratorio?:** Diseñar la estructura teórica de la base de datos usando el método de Ralph Kimball (sus famosos 4 pasos), definiendo qué tablas tendríamos.
* **¿Cómo lo resolví?:** Decidí que el nivel de detalle más pequeño (lo que llamamos el "grano") iba a ser **cada línea de producto individual en una factura de venta**. Luego definí que usaríamos 5 tablas pequeñas para dar el "contexto" de la venta (las dimensiones: Fecha, Producto, Tienda, Canal y Promoción) y 1 tabla gigante central para guardar los "números" (la tabla de hechos: donde guardamos el dinero ganado, los descuentos, cantidades, etc.).
* **¿Por qué lo hice así?:** Porque este método (Modelo en Estrella) es el estándar de la industria para analizar ventas. Al separar el "contexto" de los "números", las búsquedas de los gerentes se vuelven increíblemente más rápidas y es mucho más fácil de entender para cualquier analista de negocios.

### ✔️ Parte C: Diagrama de la Base de Datos (Star Schema)
* **¿Qué pedía el laboratorio?:** Hacer un dibujo o diagrama visual que mostrara cómo se conectan todas las tablas que inventamos en el paso anterior.
* **¿Cómo lo resolví?:** Dibujé el plano arquitectónico de la base de datos directamente en el README usando un código de diagramación llamado Mermaid.
* **¿Por qué lo hice así?:** Para que cualquier persona del equipo pueda ver gráficamente cómo la tabla central de ventas (`Fact_Sales`) se conecta como si fuera una estrella con las otras 5 tablas satélite, usando simples identificadores numéricos (claves primarias y foráneas). Básicamente, armé el mapa de conexiones de la base de datos para no perdernos cuando nos tocara programar.

### ✔️ Parte D: Implementación del Data Warehouse
* **¿Qué pedía el laboratorio?:** Traducir todo ese diseño teórico y esos dibujos de los pasos anteriores a una base de datos real en código SQL (usando SQLite).
* **¿Cómo lo resolví?:** Escribí un script en Python (`src/create_schema.py`) y lo ejecuté. Este script creó físicamente la base de datos (`database/retail_dw.db`).
* **¿Por qué lo hice así?:** Porque necesitábamos construir los "cimientos" de la casa antes de meter los muebles. Le puse reglas de seguridad estrictas al código (como las famosas "claves foráneas") para que, si por error alguien intenta meter al sistema la venta de un producto que no existe en el catálogo, la base de datos lance un error y nos proteja de tener datos sucios.

### ✔️ Parte E: El Pipeline de Carga (ETL)
* **¿Qué pedía el laboratorio?:** Tomar por fin los datos crudos del CSV y JSON, procesarlos, limpiarlos, generar IDs nuevos y meter todo a la base de datos que acabábamos de crear. Además, nos ponían una trampa: nos pedían calcular los costos y ganancias, pero nos prohibían expresamente guardar cálculos de porcentajes en la tabla.
* **¿Cómo lo resolví?:** Armé dos scripts en Python (`src/load_dimensions.py` y `src/load_fact.py`). Estos scripts leyeron los archivos originales, pero en lugar de solo copiar y pegar, *transformaron* la información. Por ejemplo, la fecha "2026-01-01" la desarmaron en año, mes y día para poder filtrar mejor después. Luego, calcularon toda la matemática pesada de las facturas (como multiplicar cantidades por precios para sacar las ventas brutas, los costos y la ganancia real). Finalmente, guardaron todos esos números masticados en nuestra base de datos.
* **¿Por qué lo hice así?:** Porque los sistemas analíticos necesitan que la matemática ya venga hecha. Al calcular la utilidad *antes* de guardarla, nos ahorramos tener que hacer ese cálculo cada vez que un gerente pregunte algo (haciendo que el sistema sea más rápido). Y sobre la regla de los porcentajes: la respeté estrictamente. **No** guardé el margen bruto (%) en la base de datos porque en Data Warehousing "los promedios de porcentajes mienten"; decidí que esos porcentajes se calcularán al vuelo en el siguiente paso cuando hagamos las consultas.
* **En resumen:** Ahora nuestro Modelo Dimensional es 100% real, funcional y está completamente lleno con los 1,000 tickets reales del CSV, esperando a ser interrogado.

---

## 3. ¿Qué le falta al equipo por hacer? (El Trabajo Práctico)

Como ya terminé todo el diseño y dejé la base de datos creada, limpia y llena de datos, al resto del equipo le toca la mejor parte: sacarle el jugo a la información. Solo nos faltan estos 3 pasos:

1. **Parte F (Validación):** Tienen que escribir 5 consultas de código SQL en un archivo nuevo (`src/queries.py`) para extraerle a nuestra base de datos las respuestas exactas que nos pidieron los gerentes al inicio (ej. averiguar qué tienda vendió más).
2. **Parte G (Gráficos):** Usando los resultados de esas consultas, tienen que usar código (como Matplotlib o Seaborn) para armar 2 gráficos visualmente atractivos y guardarlos en una carpeta que deben llamar `docs/`.
3. **Reflexiones:** Al final, tienen que escribir en el `README.md` las respuestas a las 3 preguntas teóricas finales que pide el profesor sobre qué aprendimos y si nuestro diseño realmente funcionó.
