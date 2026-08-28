
---

## 1. ¿De qué trata este proyecto?

Básicamente, somos el equipo de datos de una tienda de tecnología que tiene 2 locales físicos y 1 tienda online. Los gerentes me plantearon **5 preguntas clave** que necesitan responder (por ejemplo, *¿qué tienda vende más?*, *¿qué impacto tienen las promociones?*).

Ahorita los datos están crudos y desordenados en dos archivos: un CSV con los tickets de venta y un JSON con los catálogos de los productos. Mi objetivo es **construir una base de datos analítica (Data Warehouse)** perfectamente organizada, para que cuando la gerencia haga esas 5 preguntas, el sistema les responda al instante mediante consultas y gráficos.

---

## 2. ¿Qué he hecho hasta ahora?

Todo lo que trabajé hasta el momento ya está documentado en el `README.md` y en el código. Ya cubrí toda la **etapa de planeación y diseño** (Partes A, B y C) y el primer paso del **desarrollo práctico** (Parte D). 

Te explico rápido qué resolví en cada parte:

### ✔️ Parte A: Trazabilidad de Requerimientos
* **En resumen:** Agarré las 5 preguntas de los gerentes y las mapeé exactamente con los datos que necesito sacar del CSV y del JSON para poder responderlas.
* **¿Por qué lo hice?:** Para asegurarme de no guardar "datos basura" o columnas que no me sirven en la nueva base de datos. Solo estoy guardando lo estrictamente necesario.

### ✔️ Parte B: Diseño del Modelo Dimensional (Método Kimball)
* **En resumen:** Tomé la decisión de cómo voy a estructurar la base de datos. Definí que el nivel de detalle más pequeño (lo que llamamos el "grano") va a ser **cada línea de producto individual en una factura de venta**.
* **¿Por qué lo hice?:** Definí que voy a usar 5 tablas para dar contexto (Dimensiones: Fecha, Producto, Tienda, Canal y Promoción) y 1 tabla central para los "Números" (Hechos: donde voy a guardar las cantidades vendidas, el dinero ganado, los descuentos, etc.).

### ✔️ Parte C: Diagrama de la Base de Datos (Star Schema)
* **En resumen:** Dibujé el plano arquitectónico de la base de datos usando código de Mermaid.
* **¿Por qué lo hice?:** Para que podamos ver gráficamente cómo la tabla central de ventas (`Fact_Sales`) se conecta con las tablas de dimensiones usando identificadores numéricos únicos (Claves Primarias y Foráneas). Básicamente, es el mapa de conexiones de mi base de datos.

### ✔️ Parte D: Implementación del Data Warehouse
* **En resumen:** Escribí mi primer script en Python (`src/create_schema.py`) y lo ejecuté. Este script creó físicamente la base de datos SQLite (`database/retail_dw.db`) siguiendo exactamente el plano que dibujé en la Parte C.
* **¿Por qué lo hice?:** Para tener los "cimientos" listos. Ya tengo las tablas vacías pero perfectamente estructuradas, con sus reglas y candados de seguridad (claves foráneas), esperando a ser llenadas con datos.

### ✔️ Parte E: El Pipeline de Carga (ETL)
* **En resumen:** Armé dos scripts en Python (`src/load_dimensions.py` y `src/load_fact.py`). Estos scripts leyeron los datos crudos del CSV y del JSON, generaron los identificadores internos, hicieron los cálculos matemáticos (como ventas brutas y utilidad) y guardaron los 1,000 tickets reales dentro de la base de datos que creé en la Parte D.
* **¿Por qué lo hice?:** Porque una base de datos vacía no sirve de nada. Ahora mi Modelo Dimensional es 100% real y funcional, poblado con los datos listos para ser analizados.
* **Detalle técnico para el equipo:** Cumplí exactamente con la rúbrica del laboratorio:
  - Leí los datos desde `sales_transactions.csv` y `reference_data.json`.
  - La dimensión de Fecha (Dim_Date) la armé automáticamente desde `sale_date` (parseando el año, mes, trimestre, etc.).
  - Generé Claves Subrogadas (Surrogate Keys) en las dimensiones primero y luego mapeé esos IDs a la tabla de hechos.
  - Calculé estrictamente las 6 métricas aditivas (`Quantity`, `Gross Sales`, `Net Sales`, `Discount Amount`, `Cost Amount`, `Gross Profit`).
  - **No** guardé el porcentaje de margen bruto (`Gross Margin %`) en la base de datos, porque los porcentajes no se deben guardar en la tabla de hechos. Eso se calculará al vuelo en las consultas.

---

## 3. ¿Qué nos falta por hacer? (El Trabajo Práctico)

Como ya terminé el diseño y dejé la base de datos creada y llena de datos, lo que sigue es el análisis. Me faltan estos 3 pasos:

1. **Parte F (Validación):** Escribir las 5 consultas SQL (`queries.py`) para sacar las respuestas exactas que me pidieron los gerentes.
2. **Parte G (Gráficos):** Armar 2 visualizaciones analíticas con código usando esos resultados.
3. **Reflexiones:** Responder unas 3 preguntas teóricas finales para el `README.md`.

---
*Documento preparado para darte contexto sobre mi progreso actual en el laboratorio.*
