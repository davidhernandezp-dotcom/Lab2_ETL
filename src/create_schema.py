"""
Script: create_schema.py
Descripción: Crea la base de datos retail_dw.db y todas las tablas del 
esquema en estrella (dimensiones y tabla de hechos) para el Lab 2.
"""
import sqlite3
import os

def get_db_path():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, 'database', 'retail_dw.db')


def create_database():
    # Asegurar que el directorio database exista en la raíz del proyecto
    db_path = get_db_path()
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    # Conectar a la base de datos SQLite (si no existe, la crea físicamente)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Habilitar el soporte para claves foráneas (por defecto en SQLite viene apagado)
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Eliminar tablas si ya existen. Esto se hace en orden inverso para no violar 
    # las restricciones de clave foránea al borrar. Hace que el script sea seguro de ejecutar múltiples veces.
    cursor.executescript("""
        DROP TABLE IF EXISTS Fact_Sales;
        DROP TABLE IF EXISTS Dim_Date;
        DROP TABLE IF EXISTS Dim_Product;
        DROP TABLE IF EXISTS Dim_Store;
        DROP TABLE IF EXISTS Dim_Channel;
        DROP TABLE IF EXISTS Dim_Promotion;
    """)

    # ==========================================
    # --- CREACIÓN DE TABLAS DE DIMENSIONES ---
    # ==========================================
    # Todas las dimensiones usan una Clave Subrogada (Surrogate Key) de tipo INTEGER PRIMARY KEY AUTOINCREMENT.
    # Esto es una buena práctica en Data Warehousing para independizar la base de datos de los IDs del sistema origen.
    
    # 1. Dimensión Fecha (Contexto de Cuándo ocurrió la venta)
    cursor.execute("""
        CREATE TABLE Dim_Date (
            date_key INTEGER PRIMARY KEY AUTOINCREMENT, -- Clave subrogada interna
            full_date TEXT UNIQUE NOT NULL,             -- Fecha real (ej: '2026-01-01')
            year INTEGER NOT NULL,                      -- Año (ej: 2026)
            month INTEGER NOT NULL,                     -- Mes numérico (1 a 12)
            month_name TEXT NOT NULL,                   -- Nombre del mes (January)
            day INTEGER NOT NULL,                       -- Día del mes (1 a 31)
            day_name TEXT NOT NULL,                     -- Nombre del día (Monday)
            quarter INTEGER NOT NULL                    -- Trimestre (1 a 4)
        )
    """)

    # 2. Dimensión Producto (Contexto de Qué se vendió)
    cursor.execute("""
        CREATE TABLE Dim_Product (
            product_key INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id TEXT UNIQUE NOT NULL, -- Clave natural original (ej. 'P001')
            product_name TEXT NOT NULL,      -- Nombre del producto
            category TEXT NOT NULL,          -- Categoría (ej. 'Computers')
            brand TEXT NOT NULL,             -- Marca (ej. 'NovaTech')
            list_price REAL NOT NULL,        -- Precio de catálogo
            unit_cost REAL NOT NULL          -- Costo de fabricación/compra
        )
    """)

    # 3. Dimensión Tienda (Contexto de Dónde ocurrió físicamente la venta)
    cursor.execute("""
        CREATE TABLE Dim_Store (
            store_key INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id TEXT UNIQUE NOT NULL, -- Clave natural (ej. 'S01')
            store_name TEXT NOT NULL,      -- Nombre local
            city TEXT NOT NULL,            -- Ciudad
            region TEXT NOT NULL           -- Región geográfica
        )
    """)

    # 4. Dimensión Canal (Contexto de Cómo se vendió)
    cursor.execute("""
        CREATE TABLE Dim_Channel (
            channel_key INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_id TEXT UNIQUE NOT NULL, -- Clave natural (ej. 'C01')
            channel_name TEXT NOT NULL       -- Físico u Online
        )
    """)

    # 5. Dimensión Promoción (Contexto de Bajo qué condiciones comerciales se vendió)
    cursor.execute("""
        CREATE TABLE Dim_Promotion (
            promotion_key INTEGER PRIMARY KEY AUTOINCREMENT,
            promotion_id TEXT UNIQUE NOT NULL, -- Clave natural (ej. 'PR10')
            promotion_name TEXT NOT NULL,      -- Nombre (ej. 'Descuento Navideño')
            discount_pct REAL NOT NULL         -- Porcentaje de descuento (ej. 10.0)
        )
    """)

    # ==========================================
    # --- CREACIÓN DE LA TABLA DE HECHOS ---
    # ==========================================
    
    # Tabla de Ventas (Fact_Sales)
    # Su "grano" es a nivel de línea de venta individual.
    # Contiene solo claves numéricas para conectar con las dimensiones, y los montos matemáticos.
    cursor.execute("""
        CREATE TABLE Fact_Sales (
            sales_key INTEGER PRIMARY KEY AUTOINCREMENT, -- Identificador único interno de la tabla
            
            -- Claves degeneradas (Degenerate Dimensions): Datos del sistema original que no necesitan una dimensión
            sale_line_id TEXT NOT NULL,      
            transaction_id TEXT NOT NULL,    
            
            -- Claves foráneas (Foreign Keys) que conectan con las tablas de dimensiones
            date_key INTEGER NOT NULL,
            product_key INTEGER NOT NULL,
            store_key INTEGER NOT NULL,
            channel_key INTEGER NOT NULL,
            promotion_key INTEGER NOT NULL,
            
            -- Hechos / Métricas Aditivas (Se pueden sumar o promediar)
            quantity INTEGER NOT NULL,           -- Unidades vendidas
            unit_price_sale REAL NOT NULL,       -- Precio final al que se vendió
            gross_sales REAL NOT NULL,           -- Ventas brutas (Cantidad * Precio Lista)
            net_sales REAL NOT NULL,             -- Ventas netas (Cantidad * Precio Final)
            discount_amount REAL NOT NULL,       -- Dinero total descontado (Bruto - Neto)
            cost_amount REAL NOT NULL,           -- Costo total (Cantidad * Costo Unitario)
            gross_profit REAL NOT NULL,          -- Ganancia o Utilidad (Neto - Costo total)
            
            -- Definición estricta de las relaciones para garantizar integridad referencial
            FOREIGN KEY (date_key) REFERENCES Dim_Date(date_key),
            FOREIGN KEY (product_key) REFERENCES Dim_Product(product_key),
            FOREIGN KEY (store_key) REFERENCES Dim_Store(store_key),
            FOREIGN KEY (channel_key) REFERENCES Dim_Channel(channel_key),
            FOREIGN KEY (promotion_key) REFERENCES Dim_Promotion(promotion_key)
        )
    """)

    # Guardar cambios y cerrar la conexión
    conn.commit()
    conn.close()
    print(f"[OK] Base de datos y esquema dimensional creados exitosamente en: {db_path}")

if __name__ == "__main__":
    create_database()
