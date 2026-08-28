# Contexto y Estado del Proyecto (Laboratorio 2 ETL)

Este documento es una guía paso a paso que preparé para que el equipo pueda seguir nuestro progreso a la par del **documento PDF del laboratorio**. Aquí van a encontrar exactamente qué pedía el PDF en cada sección, cómo lo resolví en la práctica y por qué tomé esas decisiones.

Todo está explicado de forma directa y natural para que nos sirva de brújula.

---

## 1. El Escenario del Negocio (Business Requirements)

**Lo que pedía el PDF:** 
El laboratorio nos plantea el caso de una empresa de retail de tecnología con 2 tiendas físicas y 1 online. Los gerentes (CEO, CFO, CMO, etc.) necesitan responder **5 preguntas clave** (R1 a R5) sobre cuál tienda vende más, qué productos generan más ingresos, canales rentables, impacto de promociones y rentabilidad por región. Los datos origen están en un archivo `sales_transactions.csv` y un `reference_data.json`.

**¿Cómo lo resolví?:** 
Decidí que construiríamos un **Data Warehouse (Modelo Dimensional)** específicamente diseñado para responder a esas 5 preguntas sin tener que cruzar archivos manualmente nunca más.

---

## 2. Lo que he hecho hasta ahora (Partes A hasta E)

Ya cubrí toda la etapa de diseño teórico (A, B, C) y la construcción práctica de la base de datos (D, E). Aquí está el desglose punto por punto según el PDF:

### ✔️ Parte A: Matriz de Trazabilidad (Traceability Matrix)
* **Lo que pedía el PDF:** *"Identify the grain of the business process. Identify the dimensions needed to answer the business questions. Guiding question: What information must the Data Warehouse contain in order to answer each requirement?"*
* **¿Cómo lo resolví?:** Creé una tabla de trazabilidad en el `README.md`. Agarré cada una de las 5 preguntas del negocio (R1 a R5) y mapeé de dónde íbamos a sacar exactamente la información (si del CSV o del JSON) para poder responderlas.
* **¿Por qué lo hice así?:** Porque no podemos meter datos a ciegas a una base de datos. Si guardamos "datos basura" o columnas que nadie pidió, el sistema se vuelve lento. Esta matriz garantiza que solo guardaremos lo que sirve para responder a los jefes.

### ✔️ Parte B: Diseño Dimensional (Dimensional Design)
* **Lo que pedía el PDF:** *"Apply Kimball’s 4-step dimensional design process: 1. Select the business process, 2. Declare the grain, 3. Identify the dimensions, 4. Identify the facts."*
* **¿Cómo lo resolví?:** Documenté los 4 pasos de Kimball en el `README.md`. 
  1. *Proceso:* Ventas minoristas. 
  2. *Grano:* Cada línea individual de producto dentro de una factura. 
  3. *Dimensiones (Contexto):* Fecha, Producto, Tienda, Canal y Promoción. 
  4. *Hechos (Métricas):* Cantidades, precios, ventas brutas/netas, costos y ganancias.
* **¿Por qué lo hice así?:** Porque el Modelo en Estrella de Kimball es el estándar mundial. Separar el "contexto" de los "números puros" hace que las consultas de los analistas corran rapidísimo.

### ✔️ Parte C: Diagrama del Esquema en Estrella (Star Schema Diagram)
* **Lo que pedía el PDF:** *"Create a Star Schema diagram. Include Fact and Dimension tables, Columns with data types, Primary keys and Foreign keys, Relationships between tables."*
* **¿Cómo lo resolví?:** Dibujé el diagrama directamente en el `README.md` usando código Mermaid. Ahí se ve claramente la tabla central de ventas (`Fact_Sales`) conectada a las 5 dimensiones satélite.
* **¿Por qué lo hice así?:** Para que el equipo tenga un mapa visual exacto de las tablas y los identificadores numéricos (PK y FK) antes de tirar una sola línea de código SQL. 

### ✔️ Parte D: Implementación del Data Warehouse (DW Implementation)
* **Lo que pedía el PDF:** *"Implement the dimensional model in SQLite. Create the dimension tables and fact table. Use surrogate integer keys. Define PK/FK relationships. Use meaningful data types. Preserve the grain. Do not create additional dimensions."*
* **¿Cómo lo resolví?:** Escribí y ejecuté un script en Python (`src/create_schema.py`). Este script creó físicamente la base de datos `database/retail_dw.db` con todas sus tablas vacías.
* **¿Por qué lo hice así?:** Porque necesitábamos crear los "cimientos" primero. Apliqué todas las reglas del PDF: le puse claves enteras (INTEGER PRIMARY KEY AUTOINCREMENT) a las dimensiones, conecté todo con claves foráneas para mayor seguridad de los datos, y respeté estrictamente no crear dimensiones inventadas que el negocio no pidió.

### ✔️ Parte E: Pipeline de Carga Mínima (Minimal Load Pipeline - ETL)
* **Lo que pedía el PDF:** *"Read the CSV and JSON. Create the Date dimension. Load dimensions first and generate surrogate keys. Map source identifiers to surrogate keys. Calculate only required measures. Load FactSales after. Important: Do not store derived percentages such as gross margin."*
* **¿Cómo lo resolví?:** Armé dos scripts (`src/load_dimensions.py` y `src/load_fact.py`) que ya se encargaron de leer los archivos crudos, transformarlos y cargar la base de datos `retail_dw.db`.
* **¿Por qué lo hice así y cómo cumplí el PDF?:** 
  - La dimensión de Fecha la construí desarmando la columna `sale_date` del CSV en año, mes, etc., tal cual pedía el PDF.
  - Cargué primero las dimensiones para que SQLite generara los IDs numéricos (Surrogate Keys).
  - En la tabla de hechos, crucé (mapeé) los IDs feos (como 'P001') por los nuevos IDs numéricos.
  - Calculé la matemática pesada (como las ganancias), pero **obedecí estrictamente la regla de no guardar el margen bruto (%)**, ya que en bases de datos los promedios de promedios mienten; eso lo calcularemos en el siguiente paso.

---

## 3. ¿Qué le falta al equipo por hacer? (El Trabajo Práctico)

Como ya terminé el diseño (A, B, C) y dejé la base de datos creada, limpia y con 1,000 registros cargados (D, E), al resto del equipo le toca la parte analítica basándose en el PDF:

1. **Parte F — Validate the Model Against the Requirements:** Tienen que escribir 5 consultas de código SQL en un archivo `src/queries.py` para responder matemáticamente a las 5 preguntas (R1 a R5) de los gerentes.
2. **Parte G — Simple Analytical Outputs:** Con los resultados de esas consultas, tienen que usar código (como Matplotlib o Seaborn) para armar 2 gráficos, guardarlos como imágenes en una carpeta `docs/` e insertarlos en el `README.md`.
3. **Punto 11 — Final Reflection:** Tienen que responder al final del `README.md` las 3 preguntas teóricas finales que hace el PDF sobre el impacto del diseño dimensional y las tablas innecesarias.
