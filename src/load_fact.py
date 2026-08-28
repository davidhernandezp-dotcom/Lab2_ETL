"""
Script: load_fact.py
Descripción: Capa de CARGA (Load) de la tabla de hechos Fact_Sales.

Corre después de load_dimensions() dentro de la misma etapa de Load
(las dimensiones deben insertarse primero por integridad referencial en
SQLite), y siempre después de que Validate haya aprobado los datos. Ya no
lee el CSV, ni calcula métricas, ni resuelve claves: eso ya lo hizo
transform.py. Aquí solo se inserta.
"""
import sqlite3
import os


def get_db_path():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, 'database', 'retail_dw.db')


def load_fact(conn, transformed):
    cursor = conn.cursor()

    # Se vacía por si el pipeline se corre más de una vez sobre la misma BD.
    cursor.execute("DELETE FROM Fact_Sales;")

    cursor.executemany("""
        INSERT INTO Fact_Sales (
            sale_line_id, transaction_id, date_key, product_key, store_key,
            channel_key, promotion_key, quantity, unit_price_sale,
            gross_sales, net_sales, discount_amount, cost_amount, gross_profit
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, transformed['fact_records'])

    conn.commit()
    print(f"LOAD: Fact_Sales cargada exitosamente con {len(transformed['fact_records'])} registros.")


if __name__ == "__main__":
    from extract import extract_all
    from clean import clean_all
    from transform import transform_all
    from validate import run_all_validations
    from load_dimensions import load_dimensions

    raw_reference_data, raw_sales_rows = extract_all()
    cleaned_reference_data, cleaned_sales_rows, _ = clean_all(raw_reference_data, raw_sales_rows)
    transformed = transform_all(cleaned_reference_data, cleaned_sales_rows)

    if run_all_validations(transformed, cleaned_sales_rows):
        conn = sqlite3.connect(get_db_path())
        load_dimensions(conn, transformed)
        load_fact(conn, transformed)
        conn.close()
    else:
        print("Load cancelado: la validación encontró errores bloqueantes.")
