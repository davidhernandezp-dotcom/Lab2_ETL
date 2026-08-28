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
| **3. Pipeline ETL (Python)** | Archivos CSV y JSON en bruto. | Extraer los datos, limpiarlos, generar claves subrogadas, derivar fechas y calcular métricas matemáticas. | Datos transformados y preparados en memoria listos para insertar. | Carga la base de datos en el **Data Warehouse**. |
| **4. Data Warehouse (SQLite)** | Datos estructurados provenientes del ETL. | Almacenar históricamente la información en un **Esquema en Estrella** con claves foráneas e integridad referencial. | Tablas de dimensiones (`Dim_Date`, `Dim_Product`, `Dim_Store`, etc.) y tabla de hechos (`Fact_Sales`). | Sirve como única fuente de verdad para la **Capa Analítica**. |
| **5. Capa Analítica (SQL & KPIs)** | Tablas del Data Warehouse. | Ejecutar consultas SQL agregadas (`SUM`, `GROUP BY`) y calcular métricas derivadas (como el `% Margen Bruto`). | Tablas de resultados agregados y métricas clave para cada requerimiento. | Provee la data para las **Decisiones y Visualizaciones**. |
| **6. Decisiones y Visualizaciones** | Resultados de las consultas SQL. | Convertir los datos numéricos en gráficos y reportes visuales de tendencias y comparativas. | 2 Gráficos analíticos e interpretación ejecutiva para la toma de decisiones. | Retroalimenta la estrategia comercial del negocio. |

---

## 4. Parte A — Matriz de Trazabilidad de Requerimientos (*Requirements Traceability*)

La siguiente matriz justifica la inclusión de cada dimensión, atributo y métrica en el Data Warehouse en función directa de las preguntas del negocio:

| Requerimiento (ID) | Pregunta Analítica | Datos Requeridos (Dimensiones y Métricas) | KPI / Consulta Esperada |
| :--- | :--- | :--- | :--- |
| **R1:** Tendencia de ventas netas | ¿Cuál es la evolución mensual de las ventas netas y en qué períodos se presenta crecimiento o declive? | **Dimensiones:** Fecha (`sale_date` $\rightarrow$ Año, Mes, Nombre de Mes)<br>**Métricas:** `quantity`, `unit_price_sale` $\rightarrow$ `net_sales` | **KPI:** Ventas Netas Mensuales (`SUM(net_sales)` agrupado por Año y Mes) y cálculo de tasa de crecimiento intermensual (MoM). |
| **R2:** Comparación por tiendas y canales | ¿Cómo varía el desempeño de ventas comparando las tiendas físicas vs. la tienda online a lo largo del tiempo? | **Dimensiones:** Tienda (`store_name`, `city`), Canal (`channel_name`), Fecha (`year`, `month`)<br>**Métricas:** `net_sales` | **KPI:** Ventas Totales por Tienda y Canal (`SUM(net_sales)` agrupado por `channel_name`, `store_name` y mes). |
| **R3:** Top productos por categoría y marca | ¿Cuáles son las categorías de productos y marcas con mayores ingresos y volumen de ventas? | **Dimensiones:** Producto (`category`, `brand`, `product_name`)<br>**Métricas:** `net_sales`, `quantity` | **KPI:** Ranking de Ingresos y Unidades Vendidas (`SUM(net_sales)` y `SUM(quantity)` ordenados descendentemente por categoría y marca). |
| **R4:** Desempeño de promociones | ¿Qué impacto tienen las promociones en ventas netas, unidades vendidas y descuentos otorgados según el tipo de promoción? | **Dimensiones:** Promoción (`promotion_name`, `discount_pct`)<br>**Métricas:** `quantity`, `gross_sales`, `net_sales`, `discount_amount` | **KPI:** Ventas Netas, Unidades y Descuento Total Otorgado (`SUM(net_sales)`, `SUM(quantity)`, `SUM(discount_amount)` agrupados por promoción). |
| **R5:** Utilidad bruta y margen de ganancia | ¿Cuál es la utilidad bruta monetaria y el porcentaje de margen bruto obtenido por categoría, tienda y mes? | **Dimensiones:** Producto (`category`), Tienda (`store_name`), Fecha (`year`, `month`)<br>**Métricas:** `net_sales`, `cost_amount`, `gross_profit` | **KPIs:**<br>1. Utilidad Bruta = `SUM(gross_profit)`<br>2. Margen Bruto (%) = `(SUM(gross_profit) / SUM(net_sales)) * 100` *(calculado en query)*. |

---
