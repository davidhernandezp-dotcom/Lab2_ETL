"""
Script: extract.py
Descripción: Capa de EXTRACCIÓN (Extract) del pipeline ETL.

Responsabilidad única de este módulo: leer los archivos fuente crudos
(sales_transactions.csv y reference_data.json) y devolverlos en memoria
TAL CUAL vienen del origen, sin calcular nada, sin castear tipos de datos
de negocio y sin tocar la base de datos.

Por qué se separa de la transformación:
- Así podemos probar/depurar la lectura de archivos de forma aislada.
- Si mañana la fuente cambia (por ejemplo, de CSV a una API o a otra base
  de datos), solo se modifica este archivo; transform.py y load*.py no
  se enteran del cambio.
- Cumple con el principio ETL de que cada etapa (E, T, L) tenga una
  responsabilidad claramente separada.
"""
import json
import csv
import os


def get_data_paths():
    """Resuelve las rutas absolutas a los archivos fuente en /data."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    json_path = os.path.join(base_dir, 'data', 'reference_data.json')
    csv_path = os.path.join(base_dir, 'data', 'sales_transactions.csv')
    return json_path, csv_path


def extract_reference_data(json_path=None):
    """
    Extrae el archivo reference_data.json y lo retorna como diccionario
    crudo, con sus 4 colecciones: products, stores, channels, promotions.
    No se transforma ni se valida nada aquí, solo se lee.
    """
    if json_path is None:
        json_path, _ = get_data_paths()

    with open(json_path, 'r', encoding='utf-8') as f:
        raw_reference_data = json.load(f)

    print(f"EXTRACT: {len(raw_reference_data.get('products', []))} productos, "
          f"{len(raw_reference_data.get('stores', []))} tiendas, "
          f"{len(raw_reference_data.get('channels', []))} canales, "
          f"{len(raw_reference_data.get('promotions', []))} promociones "
          f"leídos desde {os.path.basename(json_path)}")

    return raw_reference_data


def extract_sales_transactions(csv_path=None):
    """
    Extrae sales_transactions.csv y lo retorna como una lista de
    diccionarios (una entrada por línea de venta), con todos los valores
    en formato TEXTO/crudo, exactamente como vienen del archivo origen.
    El casteo a int/float es responsabilidad de la etapa de Transformación.
    """
    if csv_path is None:
        _, csv_path = get_data_paths()

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        raw_rows = [row for row in reader]

    print(f"EXTRACT: {len(raw_rows)} líneas de venta leídas desde "
          f"{os.path.basename(csv_path)}")

    return raw_rows


def extract_all():
    """Punto de entrada único: extrae ambas fuentes y las retorna juntas."""
    json_path, csv_path = get_data_paths()
    raw_reference_data = extract_reference_data(json_path)
    raw_sales_rows = extract_sales_transactions(csv_path)
    return raw_reference_data, raw_sales_rows


if __name__ == "__main__":
    extract_all()
