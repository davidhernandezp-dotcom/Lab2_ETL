"""
Script: main.py
Descripción: Orquestador del pipeline completo del Laboratorio 2.

Ejecuta, en este orden, TODAS las etapas del sistema ETL:

    0. create_schema -> crea la base de datos y el Star Schema (vacío)
    1. EXTRACT         -> lee sales_transactions.csv y reference_data.json crudos
    2. PROFILE           -> perfila los datos crudos (nulos, duplicados, rangos,
                          referencias rotas) SIN modificarlos
    3. CLEAN               -> corrige lo detectado en el perfilamiento (recorta
                          espacios, elimina duplicados/huérfanos/fuera de rango)
    4. TRANSFORM             -> genera Dim_Date, calcula métricas de negocio y
                          asigna las claves subrogadas en memoria
    5. VALIDATE                -> valida integridad y reglas de negocio SOBRE LOS
                          DATOS YA TRANSFORMADOS, ANTES de tocar la base de datos
    6. LOAD                      -> si Validate aprueba, inserta dimensiones y
                          luego Fact_Sales en SQLite
    7. QUERY                       -> ejecuta las 5 consultas de negocio R1-R5
    8. VISUALIZE                     -> genera las 2 visualizaciones analíticas

Este orden (Extract -> Profile -> Clean -> Transform -> Validate -> Load)
sigue la buena práctica de nunca insertar datos en el Data Warehouse sin
haberlos validado primero: si Validate encuentra un error bloqueante, el
pipeline se detiene ANTES del Load y la base de datos nunca se ensucia.

Nota sobre queries.py y visualize.py:
Estos dos módulos todavía no existen en el proyecto (se construyen en la
siguiente fase, después de que el pipeline ETL quede validado). Por eso
NO se importan de forma fija arriba del archivo: se intentan importar en
tiempo de ejecución dentro de run_pipeline(). Si no se encuentran, el
pipeline simplemente informa que esos pasos se omiten y continúa, en vez
de fallar con un ImportError. En cuanto se agreguen queries.py (con una
función run_all_queries()) y visualize.py (con una función
generate_visualizations()), los pasos [7/8] y [8/8] se activan solos sin
tener que tocar este archivo.

Uso:
    python src/main.py
"""
import importlib
import sqlite3

from create_schema import create_database, get_db_path
from extract import extract_all
from profile import profile_all
from clean import clean_all
from transform import transform_all
from validate import run_all_validations
from load_dimensions import load_dimensions
from load_fact import load_fact


def run_pipeline():
    print("\nIniciando pipeline ETL — Lab 2: Dimensional Data Warehouse\n")

    print("--- [0/8] Creando esquema (Dimensiones + Fact_Sales) ---")
    create_database()

    print("\n--- [1/8] EXTRACT: leyendo fuentes crudas ---")
    raw_reference_data, raw_sales_rows = extract_all()

    print("\n--- [2/8] PROFILE: perfilando datos crudos ---")
    profile_all(raw_reference_data, raw_sales_rows)

    print("\n--- [3/8] CLEAN: limpiando datos según hallazgos del perfilamiento ---")
    cleaned_reference_data, cleaned_sales_rows, _ = clean_all(raw_reference_data, raw_sales_rows)

    print("\n--- [4/8] TRANSFORM: calculando métricas y asignando surrogate keys ---")
    transformed = transform_all(cleaned_reference_data, cleaned_sales_rows)

    print("\n--- [5/8] VALIDATE: validando ANTES de cargar a la base de datos ---")
    validation_passed = run_all_validations(transformed, cleaned_sales_rows)

    if not validation_passed:
        print("\nPipeline detenido: la validación encontró errores bloqueantes. "
              "Load, Query y Visualize NO se ejecutarán hasta corregirlos.")
        return

    print("\n--- [6/8] LOAD: insertando dimensiones y Fact_Sales ---")
    conn = sqlite3.connect(get_db_path())
    load_dimensions(conn, transformed)
    load_fact(conn, transformed)
    conn.close()

    print("\n--- [7/8] QUERY: ejecutando consultas de negocio (R1-R5) ---")
    try:
        queries_module = importlib.import_module("queries")
        queries_module.run_all_queries()
    except ModuleNotFoundError:
        print("queries.py todavía no existe: paso [7/8] omitido por ahora.")

    print("\n--- [8/8] VISUALIZE: generando visualizaciones analíticas (Parte G) ---")
    try:
        visualize_module = importlib.import_module("visualize")
        visualize_module.generate_visualizations()
    except ModuleNotFoundError:
        print("visualize.py todavía no existe: paso [8/8] omitido por ahora.")

    print("\nPipeline completo. El Data Warehouse está listo en database/retail_dw.db")


if __name__ == "__main__":
    run_pipeline()
