"""
Script: profile.py
Descripción: Capa de PERFILAMIENTO (Data Profiling) del pipeline ETL.

Corre inmediatamente después de Extract y antes de Clean. Su objetivo es
"entender" los datos crudos antes de decidir qué reglas de limpieza
aplicar: cuenta registros, detecta nulos, duplicados, valores fuera de
rango y referencias rotas entre el CSV y el JSON. No modifica nada, solo
diagnostica e imprime/retorna un reporte que justifica las decisiones que
luego toma clean.py.
"""


REQUIRED_PRODUCT_FIELDS = ['product_id', 'product_name', 'category', 'brand', 'list_price', 'unit_cost']
REQUIRED_STORE_FIELDS = ['store_id', 'store_name', 'city', 'region']
REQUIRED_CHANNEL_FIELDS = ['channel_id', 'channel_name']
REQUIRED_PROMOTION_FIELDS = ['promotion_id', 'promotion_name', 'discount_pct']
REQUIRED_SALES_FIELDS = [
    'sale_line_id', 'transaction_id', 'sale_date', 'store_id', 'product_id',
    'channel_id', 'promotion_id', 'quantity', 'unit_price_sale'
]


def _count_missing(records, required_fields):
    missing = 0
    for r in records:
        if any(r.get(f) in (None, '') for f in required_fields):
            missing += 1
    return missing


def _count_duplicates(records, key_field):
    keys = [r[key_field] for r in records]
    return len(keys) - len(set(keys))


def _numeric_stats(records, field):
    values = []
    for r in records:
        try:
            values.append(float(r[field]))
        except (ValueError, TypeError, KeyError):
            continue
    if not values:
        return None
    return {'min': min(values), 'max': max(values), 'avg': sum(values) / len(values)}


def profile_reference_data(raw_reference_data):
    """Perfila las 4 colecciones del JSON: conteos, nulos, duplicados, rangos."""
    print("\n" + "=" * 70)
    print("PERFILAMIENTO — reference_data.json")
    print("=" * 70)

    report = {}
    collections = {
        'products': (raw_reference_data.get('products', []), REQUIRED_PRODUCT_FIELDS, 'product_id'),
        'stores': (raw_reference_data.get('stores', []), REQUIRED_STORE_FIELDS, 'store_id'),
        'channels': (raw_reference_data.get('channels', []), REQUIRED_CHANNEL_FIELDS, 'channel_id'),
        'promotions': (raw_reference_data.get('promotions', []), REQUIRED_PROMOTION_FIELDS, 'promotion_id'),
    }

    for name, (records, required_fields, key_field) in collections.items():
        missing = _count_missing(records, required_fields)
        duplicates = _count_duplicates(records, key_field)
        print(f"{name}: {len(records)} registros | {missing} con campos vacíos | "
              f"{duplicates} claves naturales duplicadas")
        report[name] = {'count': len(records), 'missing': missing, 'duplicates': duplicates}

    price_stats = _numeric_stats(raw_reference_data.get('products', []), 'list_price')
    cost_stats = _numeric_stats(raw_reference_data.get('products', []), 'unit_cost')
    if price_stats:
        print(f"products.list_price: min={price_stats['min']:.0f} "
              f"max={price_stats['max']:.0f} avg={price_stats['avg']:.0f}")
    if cost_stats:
        print(f"products.unit_cost: min={cost_stats['min']:.0f} "
              f"max={cost_stats['max']:.0f} avg={cost_stats['avg']:.0f}")

    report['list_price_stats'] = price_stats
    report['unit_cost_stats'] = cost_stats
    return report


def profile_sales_transactions(raw_sales_rows, raw_reference_data):
    """Perfila sales_transactions.csv: nulos, duplicados, tipos, rangos y referencias rotas."""
    print("\n" + "=" * 70)
    print("PERFILAMIENTO — sales_transactions.csv")
    print("=" * 70)

    total = len(raw_sales_rows)
    missing = _count_missing(raw_sales_rows, REQUIRED_SALES_FIELDS)
    duplicates = _count_duplicates(raw_sales_rows, 'sale_line_id')
    print(f"Total de líneas de venta: {total}")
    print(f"Filas con campos obligatorios vacíos: {missing}")
    print(f"sale_line_id duplicados: {duplicates}")

    # Tipos: cuántas filas fallarían al castear quantity/unit_price_sale
    bad_quantity = 0
    bad_price = 0
    negative_or_zero_qty = 0
    negative_price = 0
    for row in raw_sales_rows:
        try:
            q = int(row['quantity'])
            if q <= 0:
                negative_or_zero_qty += 1
        except (ValueError, TypeError, KeyError):
            bad_quantity += 1
        try:
            p = float(row['unit_price_sale'])
            if p < 0:
                negative_price += 1
        except (ValueError, TypeError, KeyError):
            bad_price += 1

    print(f"quantity no numérico: {bad_quantity} | quantity <= 0: {negative_or_zero_qty}")
    print(f"unit_price_sale no numérico: {bad_price} | unit_price_sale < 0: {negative_price}")

    # Referencias rotas: IDs del CSV que no existen en el JSON
    valid_products = {p['product_id'] for p in raw_reference_data.get('products', [])}
    valid_stores = {s['store_id'] for s in raw_reference_data.get('stores', [])}
    valid_channels = {c['channel_id'] for c in raw_reference_data.get('channels', [])}
    valid_promotions = {pr['promotion_id'] for pr in raw_reference_data.get('promotions', [])}

    orphan_products = sum(1 for r in raw_sales_rows if r.get('product_id') not in valid_products)
    orphan_stores = sum(1 for r in raw_sales_rows if r.get('store_id') not in valid_stores)
    orphan_channels = sum(1 for r in raw_sales_rows if r.get('channel_id') not in valid_channels)
    orphan_promotions = sum(1 for r in raw_sales_rows if r.get('promotion_id') not in valid_promotions)

    print(f"Referencias rotas -> product_id: {orphan_products}, store_id: {orphan_stores}, "
          f"channel_id: {orphan_channels}, promotion_id: {orphan_promotions}")

    # Anomalía de negocio conocida: precio de venta por encima del precio de catálogo
    product_price_map = {p['product_id']: float(p['list_price']) for p in raw_reference_data.get('products', [])}
    price_above_list = 0
    for row in raw_sales_rows:
        list_price = product_price_map.get(row.get('product_id'))
        try:
            sale_price = float(row['unit_price_sale'])
        except (ValueError, TypeError):
            continue
        if list_price is not None and sale_price > list_price:
            price_above_list += 1
    print(f"Líneas con unit_price_sale > list_price del catálogo: {price_above_list} "
          f"(variación de precio en punto de venta; no es un error de formato)")

    return {
        'total': total, 'missing': missing, 'duplicates': duplicates,
        'bad_quantity': bad_quantity, 'bad_price': bad_price,
        'negative_or_zero_qty': negative_or_zero_qty, 'negative_price': negative_price,
        'orphan_products': orphan_products, 'orphan_stores': orphan_stores,
        'orphan_channels': orphan_channels, 'orphan_promotions': orphan_promotions,
        'price_above_list': price_above_list,
    }


def profile_all(raw_reference_data, raw_sales_rows):
    ref_report = profile_reference_data(raw_reference_data)
    sales_report = profile_sales_transactions(raw_sales_rows, raw_reference_data)
    return {'reference_data': ref_report, 'sales_transactions': sales_report}
