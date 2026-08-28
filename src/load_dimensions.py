"""
Script: load_dimensions.py
Descripción: Lee los archivos originales (JSON y CSV) para llenar las tablas de 
dimensiones (nuestro contexto: Producto, Tienda, Canal, Promoción y Fecha).
Además, deja que SQLite genere automáticamente las Claves Subrogadas (los IDs numéricos).
"""
import sqlite3
import json
import csv
import os
from datetime import datetime

def get_paths():
    # Encuentra automáticamente la carpeta principal del proyecto
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # Rutas absolutas a los archivos que vamos a leer o modificar
    db_path = os.path.join(base_dir, 'database', 'retail_dw.db')
    json_path = os.path.join(base_dir, 'data', 'reference_data.json')
    csv_path = os.path.join(base_dir, 'data', 'sales_transactions.csv')
    return db_path, json_path, csv_path

def load_dimensions():
    db_path, json_path, csv_path = get_paths()
    
    # Nos conectamos a la base de datos que creamos en el paso anterior
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # ==========================================
    # 1. Cargar datos desde el archivo JSON
    # ==========================================
    # Abrimos el archivo que contiene los catálogos de la empresa
    with open(json_path, 'r', encoding='utf-8') as f:
        ref_data = json.load(f)

    # --- Dimensión Producto ---
    # Extraemos los productos del JSON y armamos una lista de tuplas
    products = [(p['product_id'], p['product_name'], p['category'], p['brand'], p['list_price'], p['unit_cost'])
                for p in ref_data.get('products', [])]
    
    # Los insertamos en la base de datos. Usamos INSERT OR IGNORE por si corremos el script dos veces,
    # así no se duplican los datos ni da error.
    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Product (product_id, product_name, category, brand, list_price, unit_cost)
        VALUES (?, ?, ?, ?, ?, ?)
    """, products)

    # --- Dimensión Tienda ---
    stores = [(s['store_id'], s['store_name'], s['city'], s['region'])
              for s in ref_data.get('stores', [])]
    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Store (store_id, store_name, city, region)
        VALUES (?, ?, ?, ?)
    """, stores)

    # --- Dimensión Canal ---
    channels = [(c['channel_id'], c['channel_name'])
                for c in ref_data.get('channels', [])]
    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Channel (channel_id, channel_name)
        VALUES (?, ?)
    """, channels)

    # --- Dimensión Promoción ---
    promotions = [(p['promotion_id'], p['promotion_name'], p['discount_pct'])
                  for p in ref_data.get('promotions', [])]
    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Promotion (promotion_id, promotion_name, discount_pct)
        VALUES (?, ?, ?)
    """, promotions)

    # ==========================================
    # 2. Cargar dimensión Fecha desde el archivo CSV
    # ==========================================
    # El archivo JSON no tiene fechas, así que leemos las facturas (CSV) para ver en qué días
    # operó realmente la tienda. Usamos un "set" para que no haya fechas repetidas.
    unique_dates = set()
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            unique_dates.add(row['sale_date'].strip())

    # Ahora convertimos esas fechas de texto ("2026-01-01") a sus distintos componentes (año, mes, día, trimestre)
    date_records = []
    for date_str in sorted(unique_dates):
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        quarter = (dt.month - 1) // 3 + 1
        date_records.append((
            date_str, dt.year, dt.month, dt.strftime("%B"), dt.day, dt.strftime("%A"), quarter
        ))

    # Insertamos las fechas desglosadas en su propia dimensión
    cursor.executemany("""
        INSERT OR IGNORE INTO Dim_Date (full_date, year, month, month_name, day, day_name, quarter)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, date_records)

    # Guardamos los cambios en la base de datos y cerramos la conexión
    conn.commit()
    conn.close()
    print("✅ Dimensiones cargadas exitosamente (Claves Subrogadas generadas).")

if __name__ == "__main__":
    load_dimensions()
