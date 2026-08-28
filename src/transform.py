"""
Script: transform.py
Descripción: Capa de TRANSFORMACIÓN (Transform) del pipeline ETL.

Recibe los datos ya LIMPIOS (clean.py) y los convierte en las estructuras
finales del modelo dimensional: tuplas de dimensión y tuplas de hechos.

Cambio importante de diseño respecto a versiones anteriores: las Claves
Subrogadas (surrogate keys) de las dimensiones ya NO las genera SQLite con
AUTOINCREMENT al insertar. Ahora se generan aquí mismo, en memoria, con un
contador secuencial (1, 2, 3, ...). Esto es lo que permite que Validate se
ejecute ANTES de Load: para poder comprobar la integridad referencial de
Fact_Sales contra sus dimensiones, primero necesitamos que ambas ya tengan
sus claves asignadas, y eso ya no depende de que la base de datos exista.

Funciones puras: misma entrada -> misma salida, sin leer archivos ni tocar
la base de datos.
"""
from datetime import datetime


# ==========================================================
# Transformación de dimensiones (asignan surrogate key secuencial)
# ==========================================================
def transform_dim_products(cleaned_products):
    """Retorna tuplas (product_key, product_id, product_name, category, brand, list_price, unit_cost)."""
    return [
        (i, p['product_id'], p['product_name'], p['category'], p['brand'],
         float(p['list_price']), float(p['unit_cost']))
        for i, p in enumerate(cleaned_products, start=1)
    ]


def transform_dim_stores(cleaned_stores):
    """Retorna tuplas (store_key, store_id, store_name, city, region)."""
    return [
        (i, s['store_id'], s['store_name'], s['city'], s['region'])
        for i, s in enumerate(cleaned_stores, start=1)
    ]


def transform_dim_channels(cleaned_channels):
    """Retorna tuplas (channel_key, channel_id, channel_name)."""
    return [
        (i, c['channel_id'], c['channel_name'])
        for i, c in enumerate(cleaned_channels, start=1)
    ]


def transform_dim_promotions(cleaned_promotions):
    """Retorna tuplas (promotion_key, promotion_id, promotion_name, discount_pct)."""
    return [
        (i, p['promotion_id'], p['promotion_name'], float(p['discount_pct']))
        for i, p in enumerate(cleaned_promotions, start=1)
    ]


def transform_dim_dates(cleaned_sales_rows):
    """
    Construye la Dimensión Fecha a partir de las fechas únicas presentes en
    las líneas de venta limpias. Retorna tuplas:
    (date_key, full_date, year, month, month_name, day, day_name, quarter)
    """
    unique_dates = sorted({row['sale_date'] for row in cleaned_sales_rows})

    date_records = []
    for i, date_str in enumerate(unique_dates, start=1):
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        quarter = (dt.month - 1) // 3 + 1
        date_records.append((
            i, date_str, dt.year, dt.month, dt.strftime("%B"),
            dt.day, dt.strftime("%A"), quarter
        ))
    return date_records


# ==========================================================
# Transformación de la tabla de hechos
# ==========================================================
def transform_fact_rows(cleaned_sales_rows, dim_dates, dim_stores, dim_channels, dim_promotions, dim_products):
    """
    Transforma cada línea de venta limpia en una fila lista para Fact_Sales.
    Los mapas de claves se construyen aquí mismo a partir de las tuplas de
    dimensión YA TRANSFORMADAS en memoria (no se consulta la base de datos).
    """
    date_map = {row[1]: row[0] for row in dim_dates}                              # full_date -> date_key
    store_map = {row[1]: row[0] for row in dim_stores}                            # store_id -> store_key
    channel_map = {row[1]: row[0] for row in dim_channels}                        # channel_id -> channel_key
    promotion_map = {row[1]: row[0] for row in dim_promotions}                    # promotion_id -> promotion_key
    product_map = {row[1]: (row[0], row[5], row[6]) for row in dim_products}      # product_id -> (key, list_price, unit_cost)

    fact_records = []
    for row in cleaned_sales_rows:
        sale_line_id = row['sale_line_id']
        transaction_id = row['transaction_id']
        sale_date = row['sale_date']

        quantity = int(row['quantity'])
        unit_price_sale = float(row['unit_price_sale'])

        date_key = date_map[sale_date]
        store_key = store_map[row['store_id']]
        channel_key = channel_map[row['channel_id']]
        promotion_key = promotion_map[row['promotion_id']]
        product_key, list_price, unit_cost = product_map[row['product_id']]

        gross_sales = quantity * list_price
        net_sales = quantity * unit_price_sale
        discount_amount = gross_sales - net_sales
        cost_amount = quantity * unit_cost
        gross_profit = net_sales - cost_amount

        fact_records.append((
            sale_line_id, transaction_id, date_key, product_key, store_key,
            channel_key, promotion_key, quantity, unit_price_sale,
            gross_sales, net_sales, discount_amount, cost_amount, gross_profit
        ))

    print(f"TRANSFORM: {len(fact_records)} líneas de venta transformadas "
          f"(surrogate keys resueltas en memoria + métricas calculadas).")

    return fact_records


def transform_all(cleaned_reference_data, cleaned_sales_rows):
    """
    Orquesta la transformación completa: dimensiones primero (para poder
    asignarles su surrogate key), luego la tabla de hechos (que depende de
    esas claves). Retorna un diccionario con todas las estructuras listas
    para ser validadas y, si pasan, cargadas.
    """
    print("\n" + "=" * 70)
    print("TRANSFORMACIÓN DE DATOS (Transform)")
    print("=" * 70)

    dim_products = transform_dim_products(cleaned_reference_data.get('products', []))
    dim_stores = transform_dim_stores(cleaned_reference_data.get('stores', []))
    dim_channels = transform_dim_channels(cleaned_reference_data.get('channels', []))
    dim_promotions = transform_dim_promotions(cleaned_reference_data.get('promotions', []))
    dim_dates = transform_dim_dates(cleaned_sales_rows)

    print(f"TRANSFORM: dimensiones construidas -> "
          f"{len(dim_products)} productos, {len(dim_stores)} tiendas, "
          f"{len(dim_channels)} canales, {len(dim_promotions)} promociones, "
          f"{len(dim_dates)} fechas.")

    fact_records = transform_fact_rows(
        cleaned_sales_rows, dim_dates, dim_stores, dim_channels, dim_promotions, dim_products
    )

    return {
        'dim_products': dim_products,
        'dim_stores': dim_stores,
        'dim_channels': dim_channels,
        'dim_promotions': dim_promotions,
        'dim_dates': dim_dates,
        'fact_records': fact_records,
    }
