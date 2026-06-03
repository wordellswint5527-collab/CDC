"""
Script tạo dữ liệu mẫu cho database OLTP
Tạo dữ liệu giả lập cho users, categories, brands, products, orders
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
from sqlalchemy import text
from config.database_config import get_oltp_engine

def generate_mock_data():
    """Tạo dữ liệu mẫu cho tất cả các bảng"""

    print("🚀 Bắt đầu tạo dữ liệu mẫu...")

    # Kết nối database
    engine = get_oltp_engine()

    try:
        with engine.begin() as conn:
            # 1. Tạo dữ liệu categories
            print("📁 Tạo dữ liệu categories...")
            categories_data = [
                {'name': 'Điện tử', 'description': 'Thiết bị điện tử và công nghệ'},
                {'name': 'Thời trang', 'description': 'Quần áo, giày dép, phụ kiện'},
                {'name': 'Nhà cửa', 'description': 'Đồ gia dụng, nội thất'},
                {'name': 'Sách', 'description': 'Sách văn học, giáo khoa, truyện'},
                {'name': 'Thể thao', 'description': 'Dụng cụ thể thao, quần áo thể thao'},
                {'name': 'Làm đẹp', 'description': 'Mỹ phẩm, dược phẩm'},
                {'name': 'Đồ chơi', 'description': 'Đồ chơi trẻ em, game'},
                {'name': 'Thực phẩm', 'description': 'Đồ ăn, thức uống, gia vị'}
            ]

            for cat in categories_data:
                conn.execute(text("""
                    INSERT INTO categories (name, description)
                    VALUES (:name, :description)
                """), cat)

            # 2. Tạo dữ liệu brands
            print("🏷️ Tạo dữ liệu brands...")
            brands_data = [
                {'name': 'Apple', 'description': 'Thương hiệu công nghệ hàng đầu'},
                {'name': 'Samsung', 'description': 'Tập đoàn công nghệ Hàn Quốc'},
                {'name': 'Nike', 'description': 'Thương hiệu thể thao quốc tế'},
                {'name': 'Adidas', 'description': 'Thương hiệu thể thao Đức'},
                {'name': 'Zara', 'description': 'Thương hiệu thời trang Tây Ban Nha'},
                {'name': 'H&M', 'description': 'Thương hiệu thời trang Thụy Điển'},
                {'name': 'IKEA', 'description': 'Thương hiệu nội thất Thụy Điển'},
                {'name': 'Unilever', 'description': 'Tập đoàn hàng tiêu dùng'},
                {'name': 'Nestle', 'description': 'Tập đoàn thực phẩm Thụy Sĩ'},
                {'name': 'Coca-Cola', 'description': 'Thương hiệu nước giải khát'}
            ]

            for brand in brands_data:
                conn.execute(text("""
                    INSERT INTO brands (name, description)
                    VALUES (:name, :description)
                """), brand)

            # 3. Tạo dữ liệu users (khách hàng)
            print("👥 Tạo dữ liệu users...")
            cities = ['Hà Nội', 'TP.HCM', 'Đà Nẵng', 'Hải Phòng', 'Cần Thơ', 'Nha Trang', 'Huế', 'Vũng Tàu']
            states = ['Miền Bắc', 'Miền Nam', 'Miền Trung']

            users_data = []
            for i in range(1000):
                user = {
                    'username': f'user_{i+1:04d}',
                    'email': f'user_{i+1:04d}@example.com',
                    'first_name': f'Nguyễn_{i+1}',
                    'last_name': f'Văn_{i+1}',
                    'city': random.choice(cities),
                    'state': random.choice(states),
                    'country': 'Vietnam'
                }
                users_data.append(user)

            # Insert users theo batch
            for i in range(0, len(users_data), 100):
                batch = users_data[i:i+100]
                for user in batch:
                    conn.execute(text("""
                        INSERT INTO users (username, email, first_name, last_name, city, state, country)
                        VALUES (:username, :email, :first_name, :last_name, :city, :state, :country)
                    """), user)

            # 4. Tạo dữ liệu products
            print("📦 Tạo dữ liệu products...")
            products_data = []

            # Lấy categories và brands đã tạo
            categories = pd.read_sql(text("SELECT id, name FROM categories"), conn)
            brands = pd.read_sql(text("SELECT id, name FROM brands"), conn)

            product_names = [
                'Laptop Gaming', 'Smartphone', 'Tai nghe Bluetooth', 'Đồng hồ thông minh',
                'Áo thun nam', 'Quần jean nữ', 'Giày thể thao', 'Túi xách',
                'Bàn làm việc', 'Ghế văn phòng', 'Đèn bàn', 'Tủ quần áo',
                'Sách tiếng Việt', 'Sách tiếng Anh', 'Truyện tranh', 'Từ điển',
                'Bóng đá', 'Vợt tennis', 'Xe đạp', 'Dụng cụ gym',
                'Kem dưỡng ẩm', 'Son môi', 'Nước hoa', 'Sữa rửa mặt',
                'Robot đồ chơi', 'Lego', 'Game board', 'Búp bê',
                'Cà phê', 'Trà', 'Bánh kẹo', 'Nước mắm'
            ]

            for i in range(500):
                category = categories.sample(1).iloc[0]
                brand = brands.sample(1).iloc[0]

                product = {
                    'name': f"{product_names[i % len(product_names)]} {i+1}",
                    'description': f"Mô tả chi tiết cho {product_names[i % len(product_names)]} {i+1}",
                    'category_id': int(category['id']),
                    'brand_id': int(brand['id']),
                    'price': round(random.uniform(10000, 50000000), 2),
                    'stock_quantity': random.randint(0, 1000)
                }
                products_data.append(product)

            # Insert products theo batch
            for i in range(0, len(products_data), 100):
                batch = products_data[i:i+100]
                for product in batch:
                    conn.execute(text("""
                        INSERT INTO products (name, description, category_id, brand_id, price, stock_quantity)
                        VALUES (:name, :description, :category_id, :brand_id, :price, :stock_quantity)
                    """), product)

            # 5. Tạo dữ liệu orders và order_items
            print("🛒 Tạo dữ liệu orders và order_items...")

            # Lấy users và products đã tạo
            users = pd.read_sql(text("SELECT id FROM users"), conn)
            products = pd.read_sql(text("SELECT id, price FROM products"), conn)

            # Tạo orders trong 2 năm gần đây
            start_date = datetime.now() - timedelta(days=730)
            end_date = datetime.now()

            orders_data = []
            order_items_data = []

            for i in range(5000):
                # Tạo order
                user_id = int(users.sample(1).iloc[0]['id'])
                order_date = start_date + timedelta(
                    days=random.randint(0, (end_date - start_date).days)
                )

                # Tạo 1-5 items cho mỗi order
                num_items = random.randint(1, 5)
                order_total = 0

                for j in range(num_items):
                    product = products.sample(1).iloc[0]
                    quantity = random.randint(1, 5)
                    price_per_unit = float(product['price'])
                    total_price = price_per_unit * quantity
                    order_total += total_price

                    order_items_data.append({
                        'order_id': i + 1,
                        'product_id': int(product['id']),
                        'quantity': quantity,
                        'price_per_unit': price_per_unit,
                        'total_price': total_price
                    })

                orders_data.append({
                    'user_id': user_id,
                    'order_date': order_date,
                    'total_amount': order_total,
                    'status': random.choice(['completed', 'pending', 'cancelled', 'shipped']),
                    'shipping_address': f'Địa chỉ giao hàng cho order {i+1}'
                })

            # Insert orders
            for i in range(0, len(orders_data), 100):
                batch = orders_data[i:i+100]
                for order in batch:
                    conn.execute(text("""
                        INSERT INTO orders (user_id, order_date, total_amount, status, shipping_address)
                        VALUES (:user_id, :order_date, :total_amount, :status, :shipping_address)
                    """), order)

            # Insert order_items
            for i in range(0, len(order_items_data), 100):
                batch = order_items_data[i:i+100]
                for item in batch:
                    conn.execute(text("""
                        INSERT INTO order_items (order_id, product_id, quantity, price_per_unit, total_price)
                        VALUES (:order_id, :product_id, :quantity, :price_per_unit, :total_price)
                    """), item)

            print("✅ Hoàn thành tạo dữ liệu mẫu!")
            print(f"📊 Thống kê dữ liệu đã tạo:")
            print(f"   - Categories: {len(categories_data)}")
            print(f"   - Brands: {len(brands_data)}")
            print(f"   - Users: {len(users_data)}")
            print(f"   - Products: {len(products_data)}")
            print(f"   - Orders: {len(orders_data)}")
            print(f"   - Order Items: {len(order_items_data)}")

    except Exception as e:
        print(f"❌ Lỗi: {e}")
        raise
    finally:
        engine.dispose()

if __name__ == "__main__":
    generate_mock_data()

