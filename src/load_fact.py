"""
Script: load_fact.py
Descripción: Este script es el corazón del ETL. Lee las facturas reales (CSV), 
busca a qué Clave Subrogada (ID interno) corresponde cada dato, calcula la parte matemática
(utilidad, ventas brutas, etc.) y finalmente guarda todo en la gran tabla central (Fact_Sales).
"""
import sqlite3
import csv
import os

def get_paths():
    # Encuentra la carpeta principal del proyecto
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = os.path.join(base_dir, 'database', 'retail_dw.db')
    csv_path = os.path.join(base_dir, 'data', 'sales_transactions.csv')
    return db_path, csv_path

def load_fact():
    db_path, csv_path = get_paths()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # ==========================================
    # 1. Crear diccionarios (Mapeo de Claves)
    # ==========================================
    # Necesitamos cambiar los IDs feos del sistema original (ej. 'P001') por los
    # números enteros bonitos (Claves Subrogadas) que acabamos de generar en la base de datos (ej. 1).
    # Para eso, traemos esos IDs desde la base de datos y los guardamos en memoria (diccionarios de Python).
    
    cursor.execute("SELECT full_date, date_key FROM Dim_Date")
    date_map = {row[0]: row[1] for row in cursor.fetchall()}

    cursor.execute("SELECT store_id, store_key FROM Dim_Store")
    store_map = {row[0]: row[1] for row in cursor.fetchall()}

    cursor.execute("SELECT channel_id, channel_key FROM Dim_Channel")
    channel_map = {row[0]: row[1] for row in cursor.fetchall()}

    cursor.execute("SELECT promotion_id, promotion_key FROM Dim_Promotion")
    promotion_map = {row[0]: row[1] for row in cursor.fetchall()}

    # En el caso del producto, además del ID interno (product_key), nos traemos el precio 
    # y el costo porque los necesitamos para hacer la matemática más adelante.
    cursor.execute("SELECT product_id, product_key, list_price, unit_cost FROM Dim_Product")
    product_map = {row[0]: (row[1], row[2], row[3]) for row in cursor.fetchall()}

    # ==========================================
    # 2. Leer las facturas y hacer los cálculos
    # ==========================================
    fact_records = []
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # a) Obtenemos las claves naturales (los IDs crudos del CSV)
            sale_line_id = row['sale_line_id']
            transaction_id = row['transaction_id']
            sale_date = row['sale_date']
            store_id = row['store_id']
            product_id = row['product_id']
            channel_id = row['channel_id']
            promotion_id = row['promotion_id']
            
            quantity = int(row['quantity'])
            unit_price_sale = float(row['unit_price_sale'])
            
            # b) Buscamos en nuestros diccionarios a qué número (Clave Subrogada) corresponden
            date_key = date_map[sale_date]
            store_key = store_map[store_id]
            channel_key = channel_map[channel_id]
            promotion_key = promotion_map[promotion_id]
            product_key, list_price, unit_cost = product_map[product_id]
            
            # c) Matemáticas del negocio (Cálculo de las métricas aditivas)
            # Todo el dinero generado y los costos se calculan aquí multiplicando por la cantidad vendida.
            gross_sales = quantity * list_price            # Ventas brutas (Precio normal * cantidad)
            net_sales = quantity * unit_price_sale         # Ventas netas (Precio real pagado * cantidad)
            discount_amount = gross_sales - net_sales      # Dinero total descontado
            cost_amount = quantity * unit_cost             # Cuánto nos costó a nosotros como tienda
            gross_profit = net_sales - cost_amount         # Utilidad o ganancia real que nos queda
            
            # Guardamos toda la fila lista (Puros números) en nuestra lista de registros
            fact_records.append((
                sale_line_id, transaction_id, date_key, product_key, store_key,
                channel_key, promotion_key, quantity, unit_price_sale,
                gross_sales, net_sales, discount_amount, cost_amount, gross_profit
            ))

    # ==========================================
    # 3. Guardar en la base de datos
    # ==========================================
    # Por si alguien corre el script dos veces seguidas, primero vaciamos la tabla
    cursor.execute("DELETE FROM Fact_Sales;") 
    
    # Insertamos los 1,000 registros procesados de golpe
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
