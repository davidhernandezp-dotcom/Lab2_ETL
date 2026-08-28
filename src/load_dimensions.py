"""
Script: load_dimensions.py
Descripción: Capa de CARGA (Load) de las dimensiones.

Corre AL FINAL del pipeline, después de que Validate ya aprobó los datos.
Ya no lee archivos, ni transforma, ni genera claves: solo recibe las
tuplas de dimensión ya construidas por transform.py (con su surrogate key
incluida) y las inserta tal cual en SQLite.
"""
import sqlite3
import os


def get_db_path():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, 'database', 'retail_dw.db')


def load_dimensions(conn, transformed):
    cursor = conn.cursor()

    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Product (product_key, product_id, product_name, category, brand, list_price, unit_cost)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, transformed['dim_products'])

    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Store (store_key, store_id, store_name, city, region)
        VALUES (?, ?, ?, ?, ?)
    """, transformed['dim_stores'])

    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Channel (channel_key, channel_id, channel_name)
        VALUES (?, ?, ?)
    """, transformed['dim_channels'])

    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Promotion (promotion_key, promotion_id, promotion_name, discount_pct)
        VALUES (?, ?, ?, ?)
    """, transformed['dim_promotions'])

    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Date (date_key, full_date, year, month, month_name, day, day_name, quarter)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, transformed['dim_dates'])

    conn.commit()
    print("LOAD: Dimensiones cargadas exitosamente (surrogate keys ya venían asignadas de Transform).")


if __name__ == "__main__":
    from extract import extract_all
    from clean import clean_all
    from transform import transform_all
    from validate import run_all_validations

    raw_reference_data, raw_sales_rows = extract_all()
    cleaned_reference_data, cleaned_sales_rows, _ = clean_all(raw_reference_data, raw_sales_rows)
    transformed = transform_all(cleaned_reference_data, cleaned_sales_rows)

    if run_all_validations(transformed, cleaned_sales_rows):
        conn = sqlite3.connect(get_db_path())
        load_dimensions(conn, transformed)
        conn.close()
    else:
        print("Load cancelado: la validación encontró errores bloqueantes.")
