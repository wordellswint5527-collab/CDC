"""
Script thiết lập và kiểm tra database cho dự án Data Warehouse
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from sqlalchemy import text
from config.database_config import get_oltp_engine, get_dwh_engine

def wait_for_database(engine, max_attempts=30):
    """Chờ database khởi động"""
    print("⏳ Chờ database khởi động...")

    for attempt in range(max_attempts):
        try:
            with engine.connect():
                pass
            print("✅ Database đã sẵn sàng!")
            return True
        except Exception as e:
            if attempt < max_attempts - 1:
                print(f"   ⏳ Lần thử {attempt + 1}/{max_attempts}: {e}")
                time.sleep(2)
            else:
                print(f"❌ Không thể kết nối database sau {max_attempts} lần thử")
                return False

    return False

def check_oltp_tables(engine):
    """Kiểm tra các bảng trong OLTP database"""
    print("\n📊 Kiểm tra bảng trong OLTP database...")

    expected_tables = ['users', 'categories', 'brands', 'products', 'orders', 'order_items']

    for table in expected_tables:
        try:
            with engine.connect() as conn:
                result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = result.fetchone()[0]
            print(f"   ✅ {table}: {count:,} bản ghi")
        except Exception as e:
            print(f"   ❌ {table}: Lỗi - {e}")

def check_dwh_tables(engine):
    """Kiểm tra các bảng trong DWH database"""
    print("\n📊 Kiểm tra bảng trong DWH database...")

    expected_tables = ['dim_date', 'dim_customer', 'dim_product', 'fact_sales', 'etl_log', 'cdc_tracking']

    for table in expected_tables:
        try:
            with engine.connect() as conn:
                result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = result.fetchone()[0]
            print(f"   ✅ {table}: {count:,} bản ghi")
        except Exception as e:
            print(f"   ❌ {table}: Lỗi - {e}")

def run_sample_queries(dwh_engine):
    """Chạy một số câu query mẫu để kiểm tra dữ liệu"""
    print("\n🔍 Chạy câu query mẫu...")

    queries = [
        {
            'name': 'Tổng doanh thu theo tháng',
            'sql': """
                SELECT
                    d.year, d.month, d.month_name,
                    SUM(f.total_amount) as total_revenue,
                    COUNT(DISTINCT f.order_id) as total_orders
                FROM fact_sales f
                JOIN dim_date d ON f.order_date_key = d.date_key
                GROUP BY d.year, d.month, d.month_name
                ORDER BY d.year DESC, d.month DESC
                LIMIT 12
            """
        },
        {
            'name': 'Top 5 sản phẩm bán chạy nhất',
            'sql': """
                SELECT
                    p.product_name,
                    p.category_name,
                    p.brand_name,
                    SUM(f.quantity_sold) as total_quantity,
                    SUM(f.total_amount) as total_revenue
                FROM fact_sales f
                JOIN dim_product p ON f.product_key = p.product_key
                GROUP BY p.product_key, p.product_name, p.category_name, p.brand_name
                ORDER BY total_quantity DESC
                LIMIT 5
            """
        },
        {
            'name': 'Top 5 khách hàng mua nhiều nhất',
            'sql': """
                SELECT
                    c.customer_name,
                    c.city,
                    c.state,
                    COUNT(DISTINCT f.order_id) as total_orders,
                    SUM(f.total_amount) as total_spent
                FROM fact_sales f
                JOIN dim_customer c ON f.customer_key = c.customer_key
                GROUP BY c.customer_key, c.customer_name, c.city, c.state
                ORDER BY total_spent DESC
                LIMIT 5
            """
        },
        {
            'name': 'Doanh thu theo thành phố',
            'sql': """
                SELECT
                    c.city,
                    c.state,
                    COUNT(DISTINCT f.order_id) as total_orders,
                    SUM(f.total_amount) as total_revenue
                FROM fact_sales f
                JOIN dim_customer c ON f.customer_key = c.customer_key
                GROUP BY c.city, c.state
                ORDER BY total_revenue DESC
                LIMIT 10
            """
        }
    ]

    for query_info in queries:
        try:
            print(f"\n📈 {query_info['name']}:")
            with dwh_engine.connect() as conn:
                result = conn.execute(text(query_info['sql']))
                rows = result.fetchall()
                columns = result.keys()

            if rows:
                # In header
                header = " | ".join(str(col) for col in columns)
                print("   " + "-" * len(header))
                print("   " + header)
                print("   " + "-" * len(header))

                # In data
                for row in rows[:5]:  # Chỉ in 5 dòng đầu
                    data = " | ".join(str(val) for val in row)
                    print("   " + data)

                if len(rows) > 5:
                    print(f"   ... và {len(rows) - 5} dòng khác")
            else:
                print("   ℹ️ Không có dữ liệu")

        except Exception as e:
            print(f"   ❌ Lỗi: {e}")

def main():
    """Hàm chính"""
    print("🚀 Thiết lập và kiểm tra Database Data Warehouse")
    print("=" * 60)

    # Kiểm tra OLTP database
    print("\n1️⃣ Kiểm tra OLTP database...")
    oltp_engine = get_oltp_engine()

    if not wait_for_database(oltp_engine):
        print("❌ Không thể kết nối OLTP database")
        return

    check_oltp_tables(oltp_engine)

    # Kiểm tra DWH database
    print("\n2️⃣ Kiểm tra DWH database...")
    dwh_engine = get_dwh_engine()

    if not wait_for_database(dwh_engine):
        print("❌ Không thể kết nối DWH database")
        return

    check_dwh_tables(dwh_engine)

    # Chạy câu query mẫu
    print("\n3️⃣ Chạy câu query mẫu...")
    run_sample_queries(dwh_engine)

    print("\n" + "=" * 60)
    print("✅ Hoàn thành kiểm tra database!")
    print("\n📋 Hướng dẫn tiếp theo:")
    print("   1. Nếu dữ liệu chưa có, chạy: python scripts/generate_mock_data.py")
    print("   2. Chạy ETL pipeline: python scripts/etl_pipeline.py")
    print("   3. Truy cập Metabase: http://localhost:3000")

    # Đóng kết nối
    oltp_engine.dispose()
    dwh_engine.dispose()

if __name__ == "__main__":
    main()

