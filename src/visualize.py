"""
Script: visualize.py
Descripción: Capa de VISUALIZACIÓN (Parte G del laboratorio) del pipeline.

Corre después de queries.py, al final del pipeline. Genera únicamente
las 2 visualizaciones pedidas por el laboratorio:

  1. Visualización temporal  -> soporta R1 (tendencia mensual de ventas
     netas). Gráfico de línea.
  2. Visualización comparativa -> soporta R2 (comparación de tiendas y
     canales). Gráfico de barras agrupadas.

Importante: los datos de ambos gráficos se obtienen reutilizando las
funciones query_rX(conn) de queries.py, que consultan directamente el
Data Warehouse (Fact_Sales + dimensiones). Ningún gráfico lee el CSV ni
el JSON originales: así se valida que el propio Star Schema, ya cargado
en SQLite, es capaz de soportar los requerimientos de negocio.

Las imágenes se guardan en docs/ (hermano de src/, data/ y database/)
para poder insertarse directamente en el README.
"""
import os

import matplotlib
matplotlib.use("Agg")  # backend sin interfaz gráfica: solo genera archivos de imagen
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from queries import get_connection, query_r1_monthly_net_sales, query_r2_sales_by_store_channel_totals


def get_docs_path():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    docs_dir = os.path.join(base_dir, 'docs')
    os.makedirs(docs_dir, exist_ok=True)
    return docs_dir


# ==========================================================
# Visualización 1 (temporal) — soporta R1
# ==========================================================
def plot_monthly_net_sales_trend(conn, docs_dir):
    """Línea de tendencia de ventas netas mes a mes (enero-junio 2026)."""
    rows = query_r1_monthly_net_sales(conn)

    labels = [f"{month_name[:3]} {year}" for year, month, month_name, net_sales, growth_pct in rows]
    values = [net_sales for year, month, month_name, net_sales, growth_pct in rows]

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(labels, values, marker='o', linewidth=2, color='#2E5EAA')
    for x, y in zip(labels, values):
        ax.annotate(f"{y:,.0f}", (x, y), textcoords="offset points", xytext=(0, 8), ha='center', fontsize=8)

    ax.set_title("R1 - Tendencia mensual de ventas netas (Ene-Jun 2026)")
    ax.set_xlabel("Mes")
    ax.set_ylabel("Ventas netas (COP)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    fig.tight_layout()

    output_path = os.path.join(docs_dir, "viz1_monthly_net_sales_trend.png")
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    print(f"Visualización 1 guardada en: {output_path}")
    return output_path


# ==========================================================
# Visualización 2 (comparativa) — soporta R2
# ==========================================================
def plot_sales_by_store_channel(conn, docs_dir):
    """Barras de ventas netas totales por tienda, identificando su canal."""
    rows = query_r2_sales_by_store_channel_totals(conn)

    store_labels = [f"{store_name}\n({channel_name})" for store_name, channel_name, net_sales in rows]
    values = [net_sales for store_name, channel_name, net_sales in rows]
    colors = ['#2E5EAA' if channel_name == 'Physical Store' else '#E07A28'
              for store_name, channel_name, net_sales in rows]

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(store_labels, values, color=colors)
    for bar, value in zip(bars, values):
        ax.annotate(f"{value:,.0f}", (bar.get_x() + bar.get_width() / 2, value),
                    textcoords="offset points", xytext=(0, 6), ha='center', fontsize=9)

    ax.set_title("R2 - Ventas netas totales por tienda y canal")
    ax.set_xlabel("Tienda (canal)")
    ax.set_ylabel("Ventas netas (COP)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    fig.tight_layout()

    output_path = os.path.join(docs_dir, "viz2_sales_by_store_channel.png")
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    print(f"Visualización 2 guardada en: {output_path}")
    return output_path


# ==========================================================
# Orquestador
# ==========================================================
def generate_visualizations():
    conn = get_connection()
    docs_dir = get_docs_path()
    try:
        print("\n" + "=" * 70)
        print("VISUALIZACIONES ANALÍTICAS (Parte G)")
        print("=" * 70)
        plot_monthly_net_sales_trend(conn, docs_dir)
        plot_sales_by_store_channel(conn, docs_dir)
    finally:
        conn.close()


if __name__ == "__main__":
    generate_visualizations()
