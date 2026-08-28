"""
Script: load_dimensions.py
Descripción: Carga las dimensiones a partir de los datos origen y genera
las claves subrogadas (autoincrementales) en la base de datos SQLite.
"""
import sqlite3
import json
import csv
import os
from datetime import datetime

def get_paths():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = os.path.join(base_dir, 'database', 'retail_dw.db')
    json_path = os.path.join(base_dir, 'data', 'reference_data.json')
    csv_path = os.path.join(base_dir, 'data', 'sales_transactions.csv')
    return db_path, json_path, csv_path

def load_dimensions():
    db_path, json_path, csv_path = get_paths()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Cargar datos de referencia (JSON)
    with open(json_path, 'r', encoding='utf-8') as f:
        ref_data = json.load(f)

    # Dim_Product
    products = [(p['product_id'], p['product_name'], p['category'], p['brand'], p['list_price'], p['unit_cost'])
                for p in ref_data.get('products', [])]
    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Product (product_id, product_name, category, brand, list_price, unit_cost)
        VALUES (?, ?, ?, ?, ?, ?)
    """, products)

    # Dim_Store
    stores = [(s['store_id'], s['store_name'], s['city'], s['region'])
              for s in ref_data.get('stores', [])]
    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Store (store_id, store_name, city, region)
        VALUES (?, ?, ?, ?)
    """, stores)

    # Dim_Channel
    channels = [(c['channel_id'], c['channel_name'])
                for c in ref_data.get('channels', [])]
    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Channel (channel_id, channel_name)
        VALUES (?, ?)
    """, channels)

    # Dim_Promotion
    promotions = [(p['promotion_id'], p['promotion_name'], p['discount_pct'])
                  for p in ref_data.get('promotions', [])]
    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Promotion (promotion_id, promotion_name, discount_pct)
        VALUES (?, ?, ?)
    """, promotions)

    # 2. Cargar dimensión de tiempo (Dim_Date) a partir de sales_transactions.csv
    unique_dates = set()
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            unique_dates.add(row['sale_date'].strip())

    date_records = []
    for date_str in sorted(unique_dates):
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        quarter = (dt.month - 1) // 3 + 1
        date_records.append((
            date_str, dt.year, dt.month, dt.strftime("%B"), dt.day, dt.strftime("%A"), quarter
        ))

    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Date (full_date, year, month, month_name, day, day_name, quarter)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, date_records)

    conn.commit()
    conn.close()
    print("✅ Dimensiones cargadas exitosamente (Claves Subrogadas generadas).")

if __name__ == "__main__":
    load_dimensions()
