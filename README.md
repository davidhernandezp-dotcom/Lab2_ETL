# Laboratorio 2: From Business Requirements to a Dimensional Data Warehouse

**Programa Académico:** Data Engineering and Artificial Intelligence  
**Curso:** ETL (G01)  
**Institución:** Universidad Autónoma de Occidente (UAO)  

---

## 1. Objetivo del Proyecto y Escenario de Negocio

### 1.1 Objetivo del Proyecto
El objetivo de este laboratorio es transformar los requerimientos de negocio de una empresa de comercio minorista (*retail*) en un **modelo dimensional (Esquema en Estrella / Star Schema)** robusto, implementarlo sobre una base de datos relacional (**SQLite**), poblarlo mediante un pipeline de carga (**ETL** en Python) respetando la integridad referencial y las claves subrogadas, y validar su capacidad analítica a través de consultas SQL y visualizaciones.

### 1.2 Escenario de Negocio
Una empresa de tecnología minorista opera **dos tiendas físicas y una tienda online a nivel nacional**. La dirección de la empresa necesita consolidar la información de ventas correspondiente a seis meses (enero – junio de 2026) en un Data Warehouse analítico para dar soporte a consultas recurrentes, análisis de rendimiento y futuros cuadros de mando (*dashboards*).

---

## 2. Requerimientos de Negocio

| ID | Requerimiento de Negocio |
| :---: | :--- |
| **R1** | Monitorear las tendencias mensuales de ventas netas e identificar períodos de crecimiento o declive. |
| **R2** | Comparar el desempeño de ventas entre tiendas y canales de venta a lo largo del tiempo. |
| **R3** | Identificar las categorías de productos y marcas de mejor desempeño según ingresos y unidades vendidas. |
| **R4** | Evaluar el desempeño de promociones comparando ventas, unidades y montos de descuento según el tipo de promoción. |
| **R5** | Analizar la utilidad bruta (*gross profit*) y el margen bruto (*gross margin*) por categoría de producto, tienda y mes. |

---

## 3. Arquitectura del Sistema y Flujo Conceptual (Pensamiento Sistémico)

El diseño del sistema se estructura mediante bloques desacoplados interconectados, donde cada componente cumple un rol específico dentro del ciclo de vida del dato:

```mermaid
flowchart LR
    A["1. Requerimientos de Negocio<br>(R1 - R5)"] --> B["2. Fuentes de Datos<br>(CSV & JSON)"]
    B --> C["3. Pipeline ETL<br>(Python)"]
    C --> D["4. Data Warehouse<br>(SQLite - Star Schema)"]
    D --> E["5. Capa Analítica<br>(SQL Queries & KPIs)"]
    E --> F["6. Decisiones de Negocio<br>& Visualizaciones"]
```

### Desglose del Sistema por Bloques (*Systems Thinking*):

| Bloque | Entradas (Inputs) | Responsabilidad (¿Qué hace?) | Salidas (Outputs) | Conexión (¿A quién se lo pasa?) |
| :--- | :--- | :--- | :--- | :--- |
| **1. Requerimientos de Negocio** | Preguntas y necesidades de la gerencia de retail. | Definir qué información es necesaria para no procesar ni almacenar datos innecesarios. | 5 requerimientos clave (R1 a R5) formalizados. | Define las reglas para las **Fuentes de Datos** y el **ETL**. |
| **2. Fuentes de Datos** | Archivos crudos del sistema transaccional. | Proveer los datos operacionales de ventas y los catálogos maestros. | `sales_transactions.csv` (1,000 ventas) y `reference_data.json` (productos, tiendas, canales, promociones). | Alimenta directamente al **Pipeline ETL**. |
| **3. Pipeline ETL (Python)** | Archivos CSV y JSON en bruto. | Extraer los datos, perfilarlos, limpiarlos, generar claves subrogadas, derivar fechas, calcular métricas matemáticas y validarlas antes de cargar. | Datos transformados, validados y listos para insertar. | Carga la base de datos en el **Data Warehouse**. |
| **4. Data Warehouse (SQLite)** | Datos estructurados provenientes del ETL. | Almacenar históricamente la información en un **Esquema en Estrella** con claves foráneas e integridad referencial. | Tablas de dimensiones (`Dim_Date`, `Dim_Product`, `Dim_Store`, etc.) y tabla de hechos (`Fact_Sales`). | Sirve como única fuente de verdad para la **Capa Analítica**. |
| **5. Capa Analítica (SQL & KPIs)** | Tablas del Data Warehouse. | Ejecutar consultas SQL agregadas (`SUM`, `GROUP BY`) y calcular métricas derivadas (como el `% Margen Bruto`). | Tablas de resultados agregados y métricas clave para cada requerimiento. | Provee la data para las **Decisiones y Visualizaciones**. |
| **6. Decisiones y Visualizaciones** | Resultados de las consultas SQL. | Convertir los datos numéricos en gráficos y reportes visuales de tendencias y comparativas. | 2 Gráficos analíticos e interpretación ejecutiva para la toma de decisiones. | Retroalimenta la estrategia comercial del negocio. |

---

## 4. Parte A — Matriz de Trazabilidad de Requerimientos (*Requirements Traceability*)

> **Pregunta Guía (*Guiding Question*):** *¿Qué información debe contener el Data Warehouse para poder responder a cada requerimiento?*

La siguiente matriz responde explícitamente a esta pregunta, justificando la inclusión de cada dimensión, atributo y métrica en el Data Warehouse en función directa de las necesidades del negocio:

| Requerimiento (ID) | Pregunta Analítica | Datos Requeridos (Dimensiones y Métricas) | KPI / Consulta Esperada |
| :--- | :--- | :--- | :--- |
| **R1:** Tendencia de ventas netas | ¿Cuál es la evolución mensual de las ventas netas y en qué períodos se presenta crecimiento o declive? | **Dimensiones:** Fecha (`sale_date` $\rightarrow$ Año, Mes, Nombre de Mes)<br>**Métricas:** `quantity`, `unit_price_sale` $\rightarrow$ `net_sales` | **KPI:** Ventas Netas Mensuales (`SUM(net_sales)` agrupado por Año y Mes) y cálculo de tasa de crecimiento intermensual (MoM). |
| **R2:** Comparación por tiendas y canales | ¿Cómo varía el desempeño de ventas comparando las tiendas físicas vs. la tienda online a lo largo del tiempo? | **Dimensiones:** Tienda (`store_name`, `city`), Canal (`channel_name`), Fecha (`year`, `month`)<br>**Métricas:** `net_sales` | **KPI:** Ventas Totales por Tienda y Canal (`SUM(net_sales)` agrupado por `channel_name`, `store_name` y mes). |
| **R3:** Top productos por categoría y marca | ¿Cuáles son las categorías de productos y marcas con mayores ingresos y volumen de ventas? | **Dimensiones:** Producto (`category`, `brand`, `product_name`)<br>**Métricas:** `net_sales`, `quantity` | **KPI:** Ranking de Ingresos y Unidades Vendidas (`SUM(net_sales)` y `SUM(quantity)` ordenados descendentemente por categoría y marca). |
| **R4:** Desempeño de promociones | ¿Qué impacto tienen las promociones en ventas netas, unidades vendidas y descuentos otorgados según el tipo de promoción? | **Dimensiones:** Promoción (`promotion_name`, `discount_pct`)<br>**Métricas:** `quantity`, `gross_sales`, `net_sales`, `discount_amount` | **KPI:** Ventas Netas, Unidades y Descuento Total Otorgado (`SUM(net_sales)`, `SUM(quantity)`, `SUM(discount_amount)` agrupados por promoción). |
| **R5:** Utilidad bruta y margen de ganancia | ¿Cuál es la utilidad bruta monetaria y el porcentaje de margen bruto obtenido por categoría, tienda y mes? | **Dimensiones:** Producto (`category`), Tienda (`store_name`), Fecha (`year`, `month`)<br>**Métricas:** `net_sales`, `cost_amount`, `gross_profit` | **KPIs:**<br>1. Utilidad Bruta = `SUM(gross_profit)`<br>2. Margen Bruto (%) = `(SUM(gross_profit) / SUM(net_sales)) * 100` *(calculado en query)*. |

---

## 5. Parte B — Diseño del Modelo Dimensional (Metodología Kimball)

Aplicando la metodología de los 4 pasos de Ralph Kimball, el diseño del Data Warehouse se define de la siguiente manera:

### Paso 1: Seleccionar el Proceso de Negocio
El proceso de negocio central a modelar son las **Ventas Minoristas (*Retail Sales Transactions*)**, abarcando las líneas de factura generadas tanto en tiendas físicas como en el canal online.

### Paso 2: Declarar el Grano de la Tabla de Hechos
El nivel de detalle (grano) más atómico que se almacena es:
> **"Una fila representa una línea de producto individual vendida dentro de una transacción de venta, en una fecha, tienda, canal y bajo una condición de promoción específica."**

### Paso 3: Identificar las Dimensiones y sus Atributos
Las dimensiones otorgan el contexto empresarial (el *quién, dónde, cuándo y cómo*) a los hechos numéricos. Se utiliza la estrategia de **Claves Subrogadas** (claves numéricas autoincrementales sin significado de negocio) como Clave Primaria (PK), manteniendo el ID original como Clave Natural (NK).

* **Dim_Date (Fecha):** `date_key` (PK), `full_date` (YYYY-MM-DD), `year`, `month`, `month_name`, `day`, `day_name`, `quarter`. *(Dimensión generada dinámicamente a partir del campo `sale_date`)*
* **Dim_Product (Producto):** `product_key` (PK), `product_id` (NK), `product_name`, `category`, `brand`, `list_price`, `unit_cost`.
* **Dim_Store (Tienda):** `store_key` (PK), `store_id` (NK), `store_name`, `city`, `region`.
* **Dim_Channel (Canal):** `channel_key` (PK), `channel_id` (NK), `channel_name`.
* **Dim_Promotion (Promoción):** `promotion_key` (PK), `promotion_id` (NK), `promotion_name`, `discount_pct`.

### Paso 4: Identificar Hechos y Métricas
Las métricas para responder a los requerimientos de negocio se calculan en el ETL y se almacenan en la tabla central **Fact_Sales**.

**Métricas Aditivas (calculadas y almacenadas físicamente):**
* `quantity`: Unidades vendidas (Valor directo del CSV).
* `gross_sales`: `quantity` × `list_price` *(Ventas brutas sin descuentos)*.
* `net_sales`: `quantity` × `unit_price_sale` *(Ventas netas reales cobradas)*.
* `discount_amount`: `gross_sales` - `net_sales` *(Monto total de descuento otorgado)*.
* `cost_amount`: `quantity` × `unit_cost` *(Costo total de los bienes vendidos)*.
* `gross_profit`: `net_sales` - `cost_amount` *(Utilidad bruta generada)*.

**Métricas No Aditivas (calculadas en tiempo de consulta):**
* `gross_margin_pct` (%): `(SUM(gross_profit) / SUM(net_sales)) * 100`.
*(Regla de Diseño: Los porcentajes derivados como el margen bruto no se almacenan en la tabla de hechos porque no son aditivos matemáticamente al agrupar múltiples filas. Deben calcularse obligatoriamente en el query analítico final).*

---

## 6. Parte C — Diagrama del Esquema en Estrella (*Star Schema Diagram*)

El siguiente diagrama entidad-relación ilustra la estructura física del Data Warehouse, mostrando las claves primarias (PK), las claves foráneas (FK), y cómo la tabla de hechos se relaciona con sus dimensiones:

```mermaid
erDiagram
    Fact_Sales {
        INTEGER sales_key PK
        TEXT sale_line_id
        TEXT transaction_id
        INTEGER date_key FK
        INTEGER product_key FK
        INTEGER store_key FK
        INTEGER channel_key FK
        INTEGER promotion_key FK
        INTEGER quantity
        REAL unit_price_sale
        REAL gross_sales
        REAL net_sales
        REAL discount_amount
        REAL cost_amount
        REAL gross_profit
    }
    
    Dim_Date {
        INTEGER date_key PK
        TEXT full_date
        INTEGER year
        INTEGER month
        TEXT month_name
        INTEGER day
        TEXT day_name
        INTEGER quarter
    }
    
    Dim_Product {
        INTEGER product_key PK
        TEXT product_id
        TEXT product_name
        TEXT category
        TEXT brand
        REAL list_price
        REAL unit_cost
    }
    
    Dim_Store {
        INTEGER store_key PK
        TEXT store_id
        TEXT store_name
        TEXT city
        TEXT region
    }
    
    Dim_Channel {
        INTEGER channel_key PK
        TEXT channel_id
        TEXT channel_name
    }
    
    Dim_Promotion {
        INTEGER promotion_key PK
        TEXT promotion_id
        TEXT promotion_name
        REAL discount_pct
    }

    %% Relaciones: La tabla de hechos (Fact_Sales) se conecta a las dimensiones
    Fact_Sales }o--|| Dim_Date : "date_key"
    Fact_Sales }o--|| Dim_Product : "product_key"
    Fact_Sales }o--|| Dim_Store : "store_key"
    Fact_Sales }o--|| Dim_Channel : "channel_key"
    Fact_Sales }o--|| Dim_Promotion : "promotion_key"
```

---

## 7. Parte D — Implementación del Data Warehouse (SQLite)

El esquema se crea en `src/create_schema.py`, que es idempotente (se puede ejecutar varias veces sin duplicar tablas: primero hace `DROP TABLE IF EXISTS` en orden inverso a las dependencias y luego vuelve a crear todo desde cero).

Decisiones de implementación:
* Todas las claves subrogadas de dimensión (`date_key`, `product_key`, `store_key`, `channel_key`, `promotion_key`) son `INTEGER PRIMARY KEY AUTOINCREMENT`, independientes de los IDs de negocio (`product_id`, `store_id`, etc.), que se conservan como clave natural (`UNIQUE NOT NULL`).
* `Fact_Sales` guarda `sale_line_id` y `transaction_id` como **dimensiones degeneradas** (datos de trazabilidad del sistema origen que no ameritan su propia tabla de dimensión).
* Cada columna FK de `Fact_Sales` está declarada explícitamente con `FOREIGN KEY ... REFERENCES` hacia su dimensión, y `PRAGMA foreign_keys = ON` se activa al crear la base para que SQLite exija esa integridad referencial.
* El grano declarado en la Parte B (una fila = una línea de venta) se preserva en todo el pipeline: nunca se agrega ni se colapsa una fila del CSV antes de llegar a `Fact_Sales`.

---

## 8. Parte E — Pipeline de Carga

El laboratorio pide un proceso de carga mínimo, ya que las fuentes se describen como "intentionally simple and mostly clean". Aun así, se optó por incluir explícitamente un perfilamiento y una validación de calidad de datos antes de cargar, como práctica defensiva de ingeniería: así el pipeline no depende de que los datos *sigan* siendo limpios en el futuro, y cualquier fila corrupta se detecta y se descarta (o bloquea la carga completa) antes de tocar la base de datos, en vez de descubrirse después de ensuciar el Data Warehouse. Esto no agrega tablas ni columnas al modelo dimensional: es una capa de robustez sobre el mismo pipeline, no un cambio al esquema en estrella de la Parte B/C.

El orden de ejecución, orquestado por `src/main.py`, es:

| Paso | Script | Responsabilidad |
| :--- | :--- | :--- |
| 0 | `create_schema.py` | Crea la base de datos y las 6 tablas del esquema en estrella (vacías). |
| 1 | `extract.py` | Lee `sales_transactions.csv` y `reference_data.json` tal cual, sin transformar. |
| 2 | `profile.py` | Perfila los datos crudos: nulos, duplicados, rangos, referencias rotas. No modifica nada. |
| 3 | `clean.py` | Aplica las correcciones que el perfilamiento justifica (recorta espacios, descarta duplicados/huérfanos/fuera de rango). |
| 4 | `transform.py` | Construye `Dim_Date`, calcula las métricas de negocio y asigna las claves subrogadas en memoria. |
| 5 | `validate.py` | Valida integridad referencial, nulos, duplicados y reconciliación de fórmulas **sobre los datos ya transformados, antes de tocar la base de datos**. Si algo falla, el pipeline se detiene aquí y el Load no se ejecuta. |
| 6 | `load_dimensions.py` + `load_fact.py` | Inserta primero las 5 dimensiones y luego `Fact_Sales`, respetando la dependencia de claves foráneas. |
| 7 | `queries.py` | Ejecuta las 5 consultas de negocio (R1-R5) sobre el Data Warehouse ya cargado. |
| 8 | `visualize.py` | Genera las 2 visualizaciones analíticas a partir de esas mismas consultas y las guarda en `docs/`. |

Las claves subrogadas se generan en memoria (con un contador secuencial), no con `AUTOINCREMENT` de SQLite al insertar. Esto es lo que permite que `validate.py` corra **antes** del `Load`: para comprobar la integridad referencial de `Fact_Sales` contra sus dimensiones, ambas necesitan ya tener sus claves asignadas, sin depender de que la base de datos exista todavía.

---

## 9. Parte F — Validación del Modelo (Consultas de Negocio R1-R5)

Cada requerimiento tiene su propia consulta SQL en `src/queries.py`, ejecutada siempre sobre las tablas del Data Warehouse (nunca sobre el CSV/JSON crudos), lo que demuestra que el Star Schema efectivamente soporta la pregunta de negocio que lo justificó.

### R1 — Tendencia mensual de ventas netas
```sql
SELECT d.year, d.month, d.month_name, ROUND(SUM(f.net_sales), 2) AS net_sales
FROM Fact_Sales f
JOIN Dim_Date d ON f.date_key = d.date_key
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month
```
La tasa de crecimiento intermensual (MoM) se calcula en Python recorriendo los resultados ya ordenados cronológicamente (no es una agregación SQL directa, depende del valor de la fila anterior).

| Mes | Ventas netas (COP) | Crecimiento MoM |
| :--- | ---: | ---: |
| Enero 2026 | 174,317,400 | N/A |
| Febrero 2026 | 202,010,000 | +15.89% |
| Marzo 2026 | 234,355,400 | +16.01% |
| Abril 2026 | 251,270,000 | +7.22% |
| Mayo 2026 | 269,076,300 | +7.09% |
| Junio 2026 | 262,383,300 | -2.49% |

**Insight:** las ventas netas crecen de forma sostenida entre enero y mayo (pico de 269.1M en mayo), pero junio presenta la primera caída del semestre (-2.49%), la única señal de declive en los seis meses analizados.

### R2 — Comparación de tiendas y canales
```sql
SELECT s.store_name, c.channel_name, d.year, d.month,
       ROUND(SUM(f.net_sales), 2) AS net_sales
FROM Fact_Sales f
JOIN Dim_Store s ON f.store_key = s.store_key
JOIN Dim_Channel c ON f.channel_key = c.channel_key
JOIN Dim_Date d ON f.date_key = d.date_key
GROUP BY s.store_name, c.channel_name, d.year, d.month
ORDER BY s.store_name, d.year, d.month
```

| Tienda | Canal | Ventas netas totales (COP) |
| :--- | :--- | ---: |
| Bogota Norte | Physical Store | 500,482,400 |
| Online Colombia | Online | 475,517,000 |
| Cali Centro | Physical Store | 417,413,000 |

**Insight:** Bogotá Norte es la tienda física líder, pero la tienda online por sí sola (475.5M) supera a Cali Centro (417.4M), lo que confirma que el canal online ya es un motor de ventas comparable al de una tienda física, no un canal secundario.

### R3 — Categorías y marcas de mejor desempeño
```sql
SELECT p.category, p.brand,
       ROUND(SUM(f.net_sales), 2) AS net_sales,
       SUM(f.quantity) AS units_sold
FROM Fact_Sales f
JOIN Dim_Product p ON f.product_key = p.product_key
GROUP BY p.category, p.brand
ORDER BY net_sales DESC
```

Ranking por categoría (agregando todas las marcas):

| Categoría | Ventas netas (COP) | Utilidad bruta (COP) | Margen bruto |
| :--- | ---: | ---: | ---: |
| Computers | 605,683,600 | 97,243,600 | 16.06% |
| Mobile Devices | 459,504,900 | 99,644,900 | 21.69% |
| Accessories | 219,875,700 | 112,097,700 | 50.98% |
| Smart Home | 108,348,200 | 50,294,200 | 46.42% |

**Insight:** en ingresos, NovaTech domina las dos categorías más grandes (Computers y Mobile Devices). Pero en la Parte F/R5 se ve el contraste completo: Computers genera más ingreso que ninguna otra categoría, con el margen bruto más bajo (16.06%); Accessories y Smart Home mueven mucho menos dinero pero son, por lejos, las categorías más rentables por peso vendido.

### R4 — Desempeño de promociones
```sql
SELECT pr.promotion_name, pr.discount_pct,
       ROUND(SUM(f.net_sales), 2) AS net_sales,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.discount_amount), 2) AS discount_amount
FROM Fact_Sales f
JOIN Dim_Promotion pr ON f.promotion_key = pr.promotion_key
GROUP BY pr.promotion_name, pr.discount_pct
ORDER BY net_sales DESC
```

| Promoción | % Descuento | Ventas netas (COP) | Unidades | Descuento total (COP) |
| :--- | ---: | ---: | ---: | ---: |
| No Promotion | 0% | 922,274,800 | 1,048 | 725,200 |
| Seasonal 10% | 10% | 226,343,400 | 377 | 25,546,600 |
| Online 15% | 15% | 196,918,400 | 231 | 34,151,600 |
| Clearance 20% | 20% | 47,875,800 | 89 | 11,994,200 |

**Insight:** la mayoría de las ventas se hacen sin promoción. Entre las promociones activas, "Seasonal 10%" mueve más volumen (377 unidades) que "Online 15%" (231 unidades), pero "Online 15%" otorga más descuento total (34.2M vs. 25.5M) por su mayor porcentaje; "Clearance 20%" es la promoción de menor volumen, coherente con su uso típico para liquidar inventario puntual.

### R5 — Utilidad bruta y margen bruto por categoría, tienda y mes
```sql
SELECT p.category, s.store_name, d.year, d.month,
       ROUND(SUM(f.net_sales), 2) AS net_sales,
       ROUND(SUM(f.gross_profit), 2) AS gross_profit
FROM Fact_Sales f
JOIN Dim_Product p ON f.product_key = p.product_key
JOIN Dim_Store s ON f.store_key = s.store_key
JOIN Dim_Date d ON f.date_key = d.date_key
GROUP BY p.category, s.store_name, d.year, d.month
ORDER BY p.category, s.store_name, d.year, d.month
```
El margen bruto (`gross_profit / net_sales * 100`) se calcula en Python después de agregar, ya que no es una métrica aditiva. Top 3 combinaciones categoría-tienda-mes por margen:

| Categoría | Tienda | Mes | Margen bruto |
| :--- | :--- | :--- | ---: |
| Accessories | Cali Centro | Marzo 2026 | 54.34% |
| Accessories | Bogota Norte | Junio 2026 | 53.49% |
| Accessories | Bogota Norte | Mayo 2026 | 53.09% |

**Insight:** Accessories sostiene los márgenes más altos de todo el negocio (por encima de 50% en varias combinaciones tienda-mes), mientras que Computers ronda el 10%-20% de margen en casi todos los meses y tiendas, confirmando el patrón de "mucho ingreso, poco margen" visto en R3.

---

## 10. Parte G — Visualizaciones Analíticas

### Visualización 1 (temporal) — soporta R1

![Tendencia mensual de ventas netas](docs/viz1_monthly_net_sales_trend.png)

Gráfico de línea de las ventas netas mensuales de enero a junio de 2026. Es la visualización más directa para un requerimiento de tendencia en el tiempo: deja ver de un vistazo el crecimiento sostenido de enero a mayo y la caída de junio, algo que una tabla numérica no comunica con la misma inmediatez.

### Visualización 2 (comparativa) — soporta R2

![Ventas netas totales por tienda y canal](docs/viz2_sales_by_store_channel.png)

Gráfico de barras de ventas netas totales por tienda, coloreadas según su canal (azul = tienda física, naranja = online). Al ser una comparación entre un número pequeño de categorías (3 tiendas), las barras permiten comparar magnitudes de un vistazo y confirman visualmente el hallazgo de R2: la tienda online supera a una de las dos tiendas físicas.

Ambos gráficos se generan con `src/visualize.py`, reutilizando las mismas funciones de consulta de `src/queries.py` (no leen el CSV/JSON originales), y se guardan como imágenes PNG en `docs/`.

---

## 11. Estructura del Repositorio

```
lab2-dimensional-dw/
│
├── data/
│   ├── sales_transactions.csv
│   └── reference_data.json
│
├── src/
│   ├── create_schema.py      # Parte D: crea el esquema en estrella
│   ├── extract.py            # Lectura cruda del CSV/JSON
│   ├── profile.py            # Perfilamiento de datos crudos
│   ├── clean.py               # Limpieza según hallazgos del perfilamiento
│   ├── transform.py          # Cálculo de métricas y claves subrogadas
│   ├── validate.py           # Validación de calidad, antes de cargar
│   ├── load_dimensions.py    # Carga de las 5 dimensiones
│   ├── load_fact.py          # Carga de Fact_Sales
│   ├── queries.py            # Parte F: consultas SQL de negocio (R1-R5)
│   ├── visualize.py          # Parte G: las 2 visualizaciones analíticas
│   └── main.py                # Orquestador de punta a punta
│
├── database/
│   └── retail_dw.db           # Se genera al ejecutar el pipeline
│
├── docs/
│   ├── viz1_monthly_net_sales_trend.png
│   └── viz2_sales_by_store_channel.png
│
├── README.md
├── DATA_DICTIONARY.md
├── requirements.txt
└── .gitignore
```

---

## 12. Execution Instructions 📖

### 1. Clone el repositorio

```bash
git clone https://github.com/michaelmaccardona-lgtm/Lab2_ETL.git
```

### 2. Cree & Active el Environment 

Asegúrate de tener `Python 3.9` o superior. De lo contrario, no podrás seguir los pasos siguientes.

Después, lo crearemos siguiendo estas instrucciones:

```bash
# Command in terminal
python -m venv .LAB2_ETL
```

Para activarlo debes usar:

```bash
.\.LAB2_ETL\Scripts\Activate
```
> En caso de que le hayas dado un nombre diferente, reemplaza `.LAB2_ETL` con el tuyo.

### 3. Instalación requerimientos y ejecución.

```bash
pip install -r requirements.txt
cd src
python main.py
```

Esto ejecuta el pipeline completo de punta a punta: crea el esquema, extrae, perfila, limpia, transforma, valida, carga, ejecuta las 5 consultas de negocio y genera las 2 visualizaciones. `database/` y `docs/` se crean automáticamente si no existen; el script es seguro de ejecutar más de una vez (recrea el esquema y vuelve a cargar los datos desde cero cada vez).

También se puede ejecutar cada etapa por separado para depurarla de forma aislada, por ejemplo:

```bash
python queries.py      # solo corre las 5 consultas sobre la BD ya cargada
python visualize.py    # solo regenera los 2 gráficos en docs/
```

---

## 13. Reflexión Final

**¿Cómo influyeron los requerimientos de negocio en el modelo dimensional?**
Cada dimensión y cada métrica de `Fact_Sales` existe porque al menos uno de R1-R5 la necesita (ver la matriz de trazabilidad de la Parte A): `Dim_Date` con año/mes existe por R1 y R5, `Dim_Store`/`Dim_Channel` por R2, los atributos `category`/`brand` de `Dim_Product` por R3, `Dim_Promotion` por R4, y las métricas `cost_amount`/`gross_profit` por R5. No se agregó ninguna dimensión ni atributo que no respondiera a una pregunta concreta de negocio.

**¿Cuál sería el impacto de elegir un grano incorrecto?**
Si el grano hubiera sido más agregado (por ejemplo, una fila por transacción completa en vez de por línea de producto), se perdería la capacidad de responder R3 y R4 correctamente, ya que una transacción puede incluir varios productos de distintas categorías/marcas y distintas promociones: al agregar de más desde el origen, esa mezcla ya no se puede desenredar. Y si el grano hubiera sido aún más agregado (una fila por día o por mes), R1 seguiría siendo posible, pero se perdería toda posibilidad de análisis por tienda, canal, producto o promoción, y no se podría recalcular ningún KPI con un criterio de agrupación distinto al que ya viniera precalculado.

**¿El modelo final contiene alguna tabla o atributo que no fuera necesario para los requerimientos seleccionados?**
No: las 5 dimensiones y todas sus columnas se usan en al menos una de las consultas R1-R5, y las métricas de `Fact_Sales` son exactamente las que sugiere la Parte E del enunciado (ninguna adicional). Lo único que va más allá de lo mínimo pedido por el laboratorio es, como se explica en la Parte E, la inclusión de una etapa explícita de perfilamiento y validación de calidad de datos antes de la carga — una decisión de robustez del *pipeline*, no una ampliación del modelo dimensional en sí.
