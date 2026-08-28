"""
Script: queries.py
Descripción: Capa ANALÍTICA (Parte F del laboratorio) del pipeline.

Corre después de Load, sobre el Data Warehouse ya poblado (database/
retail_dw.db). Contiene una consulta SQL por cada requerimiento de
negocio (R1 a R5), usando siempre las tablas del Esquema en Estrella
(Fact_Sales + dimensiones) y nunca los archivos fuente crudos.

Cada consulta se expone en dos partes:
  - Una función query_rX(conn) que ejecuta el SQL y retorna las filas
    crudas (listas de tuplas / diccionarios). Esta es la que reutiliza
    visualize.py para no repetir el SQL en dos archivos distintos.
  - Una función print_rX(rows) que imprime esas filas en formato de
    tabla legible por consola.

Regla de diseño (ver DATA_DICTIONARY / README): el margen bruto
(gross_margin_pct) es una métrica NO aditiva, así que no vive en
Fact_Sales. Se calcula aquí, en tiempo de consulta, a partir de las
métricas aditivas (gross_profit / net_sales) ya cargadas.
"""
import sqlite3
import os


def get_db_path():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, 'database', 'retail_dw.db')


def get_connection():
    return sqlite3.connect(get_db_path())


# ==========================================================
# Utilidad de impresión (sin dependencias externas)
# ==========================================================
def _print_table(headers, rows):
    """Imprime una tabla de ancho fijo alineada por columna, sin librerías externas."""
    str_rows = [[str(cell) for cell in row] for row in rows]
    widths = [len(h) for h in headers]
    for row in str_rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def format_row(values):
        return " | ".join(v.ljust(widths[i]) for i, v in enumerate(values))

    print(format_row(headers))
    print("-+-".join("-" * w for w in widths))
    for row in str_rows:
        print(format_row(row))


# ==========================================================
# R1 — Tendencia mensual de ventas netas
# ==========================================================
def query_r1_monthly_net_sales(conn):
    """
    Ventas netas agrupadas por año y mes, en orden cronológico.
    Responde: ¿cuál es la evolución mensual de las ventas netas y en
    qué períodos hay crecimiento o declive?
    """
    sql = """
        SELECT d.year, d.month, d.month_name, ROUND(SUM(f.net_sales), 2) AS net_sales
        FROM Fact_Sales f
        JOIN Dim_Date d ON f.date_key = d.date_key
        GROUP BY d.year, d.month, d.month_name
        ORDER BY d.year, d.month
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    rows = cursor.fetchall()

    # La tasa de crecimiento intermensual (MoM) no es una agregación SQL
    # directa (depende del valor de la fila anterior), así que se calcula
    # aquí mismo recorriendo los resultados ya ordenados cronológicamente.
    enriched = []
    previous_sales = None
    for year, month, month_name, net_sales in rows:
        if previous_sales in (None, 0):
            growth_pct = None
        else:
            growth_pct = round((net_sales - previous_sales) / previous_sales * 100, 2)
        enriched.append((year, month, month_name, net_sales, growth_pct))
        previous_sales = net_sales

    return enriched


def print_r1(rows):
    print("\nR1 - Tendencia mensual de ventas netas (con crecimiento MoM)")
    headers = ["Año", "Mes", "Nombre de mes", "Ventas netas", "Crecimiento MoM %"]
    display_rows = [
        (year, month, month_name, net_sales, "N/A" if growth_pct is None else f"{growth_pct}%")
        for year, month, month_name, net_sales, growth_pct in rows
    ]
    _print_table(headers, display_rows)


# ==========================================================
# R2 — Comparación por tienda y canal
# ==========================================================
def query_r2_sales_by_store_channel(conn):
    """
    Ventas netas agrupadas por tienda y canal, segmentadas por mes.
    Responde: ¿cómo se compara el desempeño de tiendas físicas frente
    a la tienda online a lo largo del tiempo?
    """
    sql = """
        SELECT s.store_name, c.channel_name, d.year, d.month,
               ROUND(SUM(f.net_sales), 2) AS net_sales
        FROM Fact_Sales f
        JOIN Dim_Store s ON f.store_key = s.store_key
        JOIN Dim_Channel c ON f.channel_key = c.channel_key
        JOIN Dim_Date d ON f.date_key = d.date_key
        GROUP BY s.store_name, c.channel_name, d.year, d.month
        ORDER BY s.store_name, d.year, d.month
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    return cursor.fetchall()


def query_r2_sales_by_store_channel_totals(conn):
    """Misma comparación que arriba, pero totalizada (sin desglose mensual). Usada por visualize.py."""
    sql = """
        SELECT s.store_name, c.channel_name, ROUND(SUM(f.net_sales), 2) AS net_sales
        FROM Fact_Sales f
        JOIN Dim_Store s ON f.store_key = s.store_key
        JOIN Dim_Channel c ON f.channel_key = c.channel_key
        GROUP BY s.store_name, c.channel_name
        ORDER BY net_sales DESC
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    return cursor.fetchall()


def print_r2(rows):
    print("\nR2 - Ventas netas por tienda y canal, por mes")
    headers = ["Tienda", "Canal", "Año", "Mes", "Ventas netas"]
    _print_table(headers, rows)


# ==========================================================
# R3 — Top categorías y marcas
# ==========================================================
def query_r3_sales_by_category_brand(conn):
    """
    Ventas netas y unidades vendidas por categoría y marca, ordenadas
    de mayor a menor ingreso. Responde: ¿qué categorías y marcas tienen
    mejor desempeño en ingresos y volumen?
    """
    sql = """
        SELECT p.category, p.brand,
               ROUND(SUM(f.net_sales), 2) AS net_sales,
               SUM(f.quantity) AS units_sold
        FROM Fact_Sales f
        JOIN Dim_Product p ON f.product_key = p.product_key
        GROUP BY p.category, p.brand
        ORDER BY net_sales DESC
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    return cursor.fetchall()


def print_r3(rows):
    print("\nR3 - Ventas netas y unidades por categoría y marca (ranking)")
    headers = ["Categoría", "Marca", "Ventas netas", "Unidades vendidas"]
    _print_table(headers, rows)


# ==========================================================
# R4 — Desempeño de promociones
# ==========================================================
def query_r4_sales_by_promotion(conn):
    """
    Ventas netas, unidades y descuento total otorgado por tipo de
    promoción. Responde: ¿qué impacto tienen las promociones en las
    ventas y cuánto descuento se está otorgando?
    """
    sql = """
        SELECT pr.promotion_name, pr.discount_pct,
               ROUND(SUM(f.net_sales), 2) AS net_sales,
               SUM(f.quantity) AS units_sold,
               ROUND(SUM(f.discount_amount), 2) AS discount_amount
        FROM Fact_Sales f
        JOIN Dim_Promotion pr ON f.promotion_key = pr.promotion_key
        GROUP BY pr.promotion_name, pr.discount_pct
        ORDER BY net_sales DESC
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    return cursor.fetchall()


def print_r4(rows):
    print("\nR4 - Ventas, unidades y descuento total por promoción")
    headers = ["Promoción", "% Descuento", "Ventas netas", "Unidades vendidas", "Descuento total"]
    _print_table(headers, rows)


# ==========================================================
# R5 — Utilidad bruta y margen bruto
# ==========================================================
def query_r5_profit_margin(conn):
    """
    Utilidad bruta por categoría, tienda y mes. El margen bruto (%) se
    calcula aquí en Python después de agregar, porque es una métrica no
    aditiva: no se puede promediar el margen de filas individuales, hay
    que calcularlo sobre las sumas ya agregadas (gross_profit / net_sales).
    """
    sql = """
        SELECT p.category, s.store_name, d.year, d.month,
               ROUND(SUM(f.net_sales), 2) AS net_sales,
               ROUND(SUM(f.gross_profit), 2) AS gross_profit
        FROM Fact_Sales f
        JOIN Dim_Product p ON f.product_key = p.product_key
        JOIN Dim_Store s ON f.store_key = s.store_key
        JOIN Dim_Date d ON f.date_key = d.date_key
        GROUP BY p.category, s.store_name, d.year, d.month
        ORDER BY p.category, s.store_name, d.year, d.month
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    rows = cursor.fetchall()

    enriched = []
    for category, store_name, year, month, net_sales, gross_profit in rows:
        margin_pct = round(gross_profit / net_sales * 100, 2) if net_sales else None
        enriched.append((category, store_name, year, month, net_sales, gross_profit, margin_pct))
    return enriched


def print_r5(rows):
    print("\nR5 - Utilidad bruta y margen bruto por categoría, tienda y mes")
    headers = ["Categoría", "Tienda", "Año", "Mes", "Ventas netas", "Utilidad bruta", "Margen bruto %"]
    display_rows = [
        (category, store_name, year, month, net_sales, gross_profit,
         "N/A" if margin_pct is None else f"{margin_pct}%")
        for category, store_name, year, month, net_sales, gross_profit, margin_pct in rows
    ]
    _print_table(headers, display_rows)


# ==========================================================
# Orquestador
# ==========================================================
def run_all_queries():
    conn = get_connection()
    try:
        print("\n" + "=" * 70)
        print("CONSULTAS DE NEGOCIO (R1-R5) — sobre el Data Warehouse")
        print("=" * 70)

        print_r1(query_r1_monthly_net_sales(conn))
        print_r2(query_r2_sales_by_store_channel(conn))
        print_r3(query_r3_sales_by_category_brand(conn))
        print_r4(query_r4_sales_by_promotion(conn))
        print_r5(query_r5_profit_margin(conn))
    finally:
        conn.close()


if __name__ == "__main__":
    run_all_queries()
