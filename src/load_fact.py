"""
Script: load_fact.py
Descripción: Procesa las ventas del archivo CSV, mapea las claves naturales
hacia las claves subrogadas de las dimensiones, calcula las métricas
y carga los datos en la tabla Fact_Sales.
"""
import sqlite3
import csv
import os

def get_paths():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = os.path.join(base_dir, 'database', 'retail_dw.db')
    csv_path = os.path.join(base_dir, 'data', 'sales_transactions.csv')
    return db_path, csv_path

def load_fact():
    db_path, csv_path = get_paths()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Cargar mapas de claves naturales (NK) a claves subrogadas (SK)
    # y datos de costos/precios de lista para calcular métricas
    
    cursor.execute("SELECT full_date, date_key FROM Dim_Date")
    date_map = {row[0]: row[1] for row in cursor.fetchall()}

    cursor.execute("SELECT store_id, store_key FROM Dim_Store")
    store_map = {row[0]: row[1] for row in cursor.fetchall()}

    cursor.execute("SELECT channel_id, channel_key FROM Dim_Channel")
    channel_map = {row[0]: row[1] for row in cursor.fetchall()}

    cursor.execute("SELECT promotion_id, promotion_key FROM Dim_Promotion")
    promotion_map = {row[0]: row[1] for row in cursor.fetchall()}

    cursor.execute("SELECT product_id, product_key, list_price, unit_cost FROM Dim_Product")
    product_map = {row[0]: (row[1], row[2], row[3]) for row in cursor.fetchall()}

    # 2. Leer archivo transaccional, calcular y preparar registros para Fact_Sales
    fact_records = []
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Obtener NKs del CSV
            sale_line_id = row['sale_line_id']
            transaction_id = row['transaction_id']
            sale_date = row['sale_date']
            store_id = row['store_id']
            product_id = row['product_id']
            channel_id = row['channel_id']
            promotion_id = row['promotion_id']
            
            quantity = int(row['quantity'])
            unit_price_sale = float(row['unit_price_sale'])
            
            # Buscar SKs en los diccionarios (Mapeo)
            date_key = date_map[sale_date]
            store_key = store_map[store_id]
            channel_key = channel_map[channel_id]
            promotion_key = promotion_map[promotion_id]
            product_key, list_price, unit_cost = product_map[product_id]
            
            # Cálculos de Métricas Aditivas (Matemáticas del negocio)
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

    # 3. Cargar Fact_Sales
    cursor.execute("DELETE FROM Fact_Sales;") # Limpiar la tabla por si se ejecuta doble
    cursor.executemany("""
        INSERT INTO Fact_Sales (
            sale_line_id, transaction_id, date_key, product_key, store_key,
            channel_key, promotion_key, quantity, unit_price_sale,
            gross_sales, net_sales, discount_amount, cost_amount, gross_profit
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, fact_records)

    conn.commit()
    conn.close()
    
    print(f"✅ Tabla Fact_Sales cargada exitosamente con {len(fact_records)} registros (Hechos y Métricas calculadas).")

if __name__ == "__main__":
    load_fact()
