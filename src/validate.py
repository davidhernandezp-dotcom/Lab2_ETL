"""
Script: validate.py
Descripción: Capa de VALIDACIÓN (Data Quality) del pipeline ETL.

Corre DESPUÉS de Transform y ANTES de Load. Valida las estructuras ya
transformadas (tuplas de dimensiones y de Fact_Sales) directamente en
memoria, usando sets y diccionarios de Python — sin necesitar que la base
de datos exista todavía. Esto es lo que permite bloquear una carga
defectuosa ANTES de que llegue a ensuciar el Data Warehouse, en vez de
descubrir el problema después (como ocurriría si Validate corriera tras
el Load).

Se distinguen dos niveles:
  - ERRORES ([ERROR] bloqueantes): estructurales — integridad referencial rota,
    claves duplicadas, nulos en campos obligatorios, fórmulas que no
    cuadran. Si aparecen, el pipeline debe detener el Load.
  - ADVERTENCIAS ([WARN] no bloqueantes): datos válidos pero atípicos desde el
    punto de vista de negocio (p. ej. una venta con precio final por
    encima del precio de catálogo). Se reportan, pero no impiden cargar.
"""


# ==========================================================
# ERRORES BLOQUEANTES
# ==========================================================
def validate_row_counts(cleaned_sales_rows, fact_records):
    passed = len(cleaned_sales_rows) == len(fact_records)
    status = "[OK]" if passed else "[ERROR]"
    print(f"{status} Conteo de filas: limpias={len(cleaned_sales_rows)} vs. transformadas={len(fact_records)}")
    return passed


def validate_referential_integrity(transformed):
    """Cada FK de Fact_Sales debe existir en el set de surrogate keys de su dimensión."""
    date_keys = {row[0] for row in transformed['dim_dates']}
    product_keys = {row[0] for row in transformed['dim_products']}
    store_keys = {row[0] for row in transformed['dim_stores']}
    channel_keys = {row[0] for row in transformed['dim_channels']}
    promotion_keys = {row[0] for row in transformed['dim_promotions']}

    # Índices de las FK dentro de la tupla de fact_records (ver transform_fact_rows)
    # (sale_line_id, transaction_id, date_key, product_key, store_key, channel_key, promotion_key, ...)
    checks = {
        'date_key -> Dim_Date': (2, date_keys),
        'product_key -> Dim_Product': (3, product_keys),
        'store_key -> Dim_Store': (4, store_keys),
        'channel_key -> Dim_Channel': (5, channel_keys),
        'promotion_key -> Dim_Promotion': (6, promotion_keys),
    }

    all_passed = True
    for label, (idx, valid_keys) in checks.items():
        orphans = sum(1 for row in transformed['fact_records'] if row[idx] not in valid_keys)
        passed = orphans == 0
        all_passed = all_passed and passed
        status = "[OK]" if passed else "[ERROR]"
        print(f"{status} Integridad referencial [{label}]: {orphans} filas huérfanas")

    return all_passed


def validate_not_null(transformed):
    """Ninguna posición de las tuplas de Fact_Sales puede venir en None."""
    fields = [
        'sale_line_id', 'transaction_id', 'date_key', 'product_key', 'store_key',
        'channel_key', 'promotion_key', 'quantity', 'unit_price_sale',
        'gross_sales', 'net_sales', 'discount_amount', 'cost_amount', 'gross_profit'
    ]
    all_passed = True
    for idx, field in enumerate(fields):
        nulls = sum(1 for row in transformed['fact_records'] if row[idx] is None)
        passed = nulls == 0
        all_passed = all_passed and passed
        status = "[OK]" if passed else "[ERROR]"
        print(f"{status} Nulos en Fact_Sales.{field}: {nulls}")
    return all_passed


def validate_no_duplicate_keys(transformed):
    """Verifica unicidad de claves naturales/subrogadas en dimensiones y de sale_line_id en el hecho."""
    checks = {
        'Dim_Product.product_key': [row[0] for row in transformed['dim_products']],
        'Dim_Product.product_id': [row[1] for row in transformed['dim_products']],
        'Dim_Store.store_key': [row[0] for row in transformed['dim_stores']],
        'Dim_Channel.channel_key': [row[0] for row in transformed['dim_channels']],
        'Dim_Promotion.promotion_key': [row[0] for row in transformed['dim_promotions']],
        'Dim_Date.date_key': [row[0] for row in transformed['dim_dates']],
        'Fact_Sales.sale_line_id': [row[0] for row in transformed['fact_records']],
    }
    all_passed = True
    for label, values in checks.items():
        duplicates = len(values) - len(set(values))
        passed = duplicates == 0
        all_passed = all_passed and passed
        status = "[OK]" if passed else "[ERROR]"
        print(f"{status} Duplicados en {label}: {duplicates}")
    return all_passed


def validate_calculations(transformed):
    """
    Reconcilia que las métricas calculadas respeten sus propias fórmulas:
    discount_amount == gross_sales - net_sales
    gross_profit    == net_sales - cost_amount
    """
    tolerance = 0.01
    discount_errors = 0
    profit_errors = 0
    for row in transformed['fact_records']:
        (_, _, _, _, _, _, _, _, _, gross_sales, net_sales,
         discount_amount, cost_amount, gross_profit) = row
        if abs(discount_amount - (gross_sales - net_sales)) > tolerance:
            discount_errors += 1
        if abs(gross_profit - (net_sales - cost_amount)) > tolerance:
            profit_errors += 1

    passed = discount_errors == 0 and profit_errors == 0
    status = "[OK]" if passed else "[ERROR]"
    print(f"{status} Reconciliación de fórmulas: {discount_errors} errores en discount_amount, "
          f"{profit_errors} errores en gross_profit")
    return passed


# ==========================================================
# ADVERTENCIAS NO BLOQUEANTES (atípicos de negocio, no errores)
# ==========================================================
def validate_business_warnings(transformed):
    """
    Datos válidos pero atípicos: no detienen el pipeline, solo se reportan
    para que queden documentados (p. ej. en la reflexión final del README).
    """
    price_above_list = sum(
        1 for row in transformed['fact_records'] if row[10] > row[9]  # net_sales > gross_sales
    )
    if price_above_list > 0:
        print(f"[WARN] Advertencia: {price_above_list} líneas con unit_price_sale > list_price "
              f"del catálogo (variación real de precio en punto de venta, no es un error).")
    else:
        print("[OK] Sin advertencias de negocio: ninguna venta superó el precio de catálogo.")
    return price_above_list


# ==========================================================
# Orquestador
# ==========================================================
def run_all_validations(transformed, cleaned_sales_rows):
    print("\n" + "=" * 70)
    print("VALIDACIÓN DE CALIDAD DE DATOS (antes de Load)")
    print("=" * 70)

    error_checks = [
        validate_row_counts(cleaned_sales_rows, transformed['fact_records']),
        validate_referential_integrity(transformed),
        validate_not_null(transformed),
        validate_no_duplicate_keys(transformed),
        validate_calculations(transformed),
    ]

    print("-" * 70)
    validate_business_warnings(transformed)

    no_errors = all(error_checks)
    print("-" * 70)
    if no_errors:
        print("[OK] VALIDACIÓN EXITOSA: no hay errores bloqueantes. Se procede a Load.")
    else:
        print("[ERROR] VALIDACIÓN FALLIDA: hay errores estructurales. Load NO debe ejecutarse.")

    return no_errors


if __name__ == "__main__":
    from extract import extract_all
    from clean import clean_all
    from transform import transform_all

    raw_reference_data, raw_sales_rows = extract_all()
    cleaned_reference_data, cleaned_sales_rows, _ = clean_all(raw_reference_data, raw_sales_rows)
    transformed = transform_all(cleaned_reference_data, cleaned_sales_rows)
    run_all_validations(transformed, cleaned_sales_rows)
