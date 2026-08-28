"""
Script: clean.py
Descripción: Capa de LIMPIEZA (Clean) del pipeline ETL.

Corre después de profile.py y antes de transform.py. Aplica correcciones
concretas sobre los hallazgos detectados en el perfilamiento:
  - Recorta espacios en blanco en campos de texto.
  - Elimina duplicados exactos por clave natural (se queda con la primera
    ocurrencia).
  - Descarta filas con campos obligatorios vacíos.
  - Descarta líneas de venta cuyo product_id/store_id/channel_id/
    promotion_id no exista en las tablas de referencia (referencia rota),
    ya que no se pueden mapear a una clave subrogada válida.
  - Descarta líneas con quantity <= 0 o unit_price_sale < 0 (violaciones
    de rango que impedirían calcular métricas coherentes).

Importante: la anomalía de negocio "unit_price_sale > list_price" NO se
limpia ni se descarta aquí, porque es una variación real de precio en
punto de venta (dato válido), no un error de formato. Esa observación
queda documentada por profile.py y se reporta como advertencia en
validate.py, no como una fila corrupta a eliminar.
"""


def _strip_strings(record):
    return {k: (v.strip() if isinstance(v, str) else v) for k, v in record.items()}


def _dedupe_by_key(records, key_field):
    seen = set()
    deduped = []
    for r in records:
        key = r[key_field]
        if key not in seen:
            seen.add(key)
            deduped.append(r)
    return deduped, len(records) - len(deduped)


def _drop_missing_required(records, required_fields):
    kept, dropped = [], 0
    for r in records:
        if any(r.get(f) in (None, '') for f in required_fields):
            dropped += 1
        else:
            kept.append(r)
    return kept, dropped


def clean_reference_data(raw_reference_data):
    """Limpia las 4 colecciones de reference_data.json."""
    report = {}
    cleaned = {}

    specs = {
        'products': (['product_id', 'product_name', 'category', 'brand', 'list_price', 'unit_cost'], 'product_id'),
        'stores': (['store_id', 'store_name', 'city', 'region'], 'store_id'),
        'channels': (['channel_id', 'channel_name'], 'channel_id'),
        'promotions': (['promotion_id', 'promotion_name', 'discount_pct'], 'promotion_id'),
    }

    for name, (required_fields, key_field) in specs.items():
        records = [_strip_strings(r) for r in raw_reference_data.get(name, [])]
        records, dropped_missing = _drop_missing_required(records, required_fields)
        records, dropped_dupes = _dedupe_by_key(records, key_field)
        cleaned[name] = records
        report[name] = {'dropped_missing': dropped_missing, 'dropped_duplicates': dropped_dupes}
        print(f"CLEAN [{name}]: {dropped_missing} filas descartadas por campos vacíos, "
              f"{dropped_dupes} duplicados eliminados -> {len(records)} registros limpios")

    return cleaned, report


def clean_sales_transactions(raw_sales_rows, cleaned_reference_data):
    """Limpia sales_transactions.csv usando las referencias ya limpias como fuente de verdad."""
    required_fields = [
        'sale_line_id', 'transaction_id', 'sale_date', 'store_id', 'product_id',
        'channel_id', 'promotion_id', 'quantity', 'unit_price_sale'
    ]

    valid_products = {p['product_id'] for p in cleaned_reference_data.get('products', [])}
    valid_stores = {s['store_id'] for s in cleaned_reference_data.get('stores', [])}
    valid_channels = {c['channel_id'] for c in cleaned_reference_data.get('channels', [])}
    valid_promotions = {pr['promotion_id'] for pr in cleaned_reference_data.get('promotions', [])}

    rows = [_strip_strings(r) for r in raw_sales_rows]

    rows, dropped_missing = _drop_missing_required(rows, required_fields)
    rows, dropped_duplicates = _dedupe_by_key(rows, 'sale_line_id')

    kept = []
    dropped_orphan = 0
    dropped_range = 0
    for r in rows:
        if (r['product_id'] not in valid_products or r['store_id'] not in valid_stores or
                r['channel_id'] not in valid_channels or r['promotion_id'] not in valid_promotions):
            dropped_orphan += 1
            continue
        try:
            quantity = int(r['quantity'])
            unit_price_sale = float(r['unit_price_sale'])
        except (ValueError, TypeError):
            dropped_range += 1
            continue
        if quantity <= 0 or unit_price_sale < 0:
            dropped_range += 1
            continue
        kept.append(r)

    print(f"CLEAN [sales_transactions]: {dropped_missing} campos vacíos, "
          f"{dropped_duplicates} duplicados, {dropped_orphan} referencias rotas, "
          f"{dropped_range} fuera de rango -> {len(kept)} filas limpias de {len(raw_sales_rows)} originales")

    report = {
        'dropped_missing': dropped_missing, 'dropped_duplicates': dropped_duplicates,
        'dropped_orphan': dropped_orphan, 'dropped_range': dropped_range,
        'kept': len(kept), 'original': len(raw_sales_rows)
    }
    return kept, report


def clean_all(raw_reference_data, raw_sales_rows):
    print("\n" + "=" * 70)
    print("LIMPIEZA DE DATOS (Clean)")
    print("=" * 70)
    cleaned_reference_data, ref_report = clean_reference_data(raw_reference_data)
    cleaned_sales_rows, sales_report = clean_sales_transactions(raw_sales_rows, cleaned_reference_data)
    return cleaned_reference_data, cleaned_sales_rows, {'reference_data': ref_report, 'sales_transactions': sales_report}
