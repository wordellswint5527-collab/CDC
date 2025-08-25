"""
ETL Pipeline chính cho Data Warehouse Gemini Store
Chuyển dữ liệu từ OLTP sang Data Warehouse sử dụng Star Schema
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import uuid
from sqlalchemy import text
from config.database_config import get_oltp_engine, get_dwh_engine

class ETLPipeline:
    def __init__(self):
        self.run_id = str(uuid.uuid4())
        self.oltp_engine = get_oltp_engine()
        self.dwh_engine = get_dwh_engine()
        self.start_time = datetime.now()
        
    def log_etl_start(self, table_name):
        """Ghi log bắt đầu ETL cho bảng"""
        try:
            self.dwh_engine.execute(text("""
                INSERT INTO etl_log (run_id, start_time, status, source_table)
                VALUES (:run_id, :start_time, 'running', :table_name)
            """), {
                'run_id': self.run_id,
                'start_time': self.start_time,
                'table_name': table_name
            })
        except Exception as e:
            print(f"⚠️ Không thể ghi log ETL: {e}")
    
    def log_etl_complete(self, table_name, records_processed, records_inserted, records_updated=0):
        """Ghi log hoàn thành ETL cho bảng"""
        try:
            self.dwh_engine.execute(text("""
                UPDATE etl_log 
                SET end_time = :end_time, status = 'completed', 
                    records_processed = :records_processed,
                    records_inserted = :records_inserted,
                    records_updated = :records_updated
                WHERE run_id = :run_id AND source_table = :table_name
            """), {
                'end_time': datetime.now(),
                'records_processed': records_processed,
                'records_inserted': records_inserted,
                'records_updated': records_updated,
                'run_id': self.run_id,
                'table_name': table_name
            })
        except Exception as e:
            print(f"⚠️ Không thể cập nhật log ETL: {e}")
    
    def log_etl_error(self, table_name, error_message):
        """Ghi log lỗi ETL cho bảng"""
        try:
            self.dwh_engine.execute(text("""
                UPDATE etl_log 
                SET end_time = :end_time, status = 'error', error_message = :error_message
                WHERE run_id = :run_id AND source_table = :table_name
            """), {
                'end_time': datetime.now(),
                'error_message': str(error_message),
                'run_id': self.run_id,
                'table_name': table_name
            })
        except Exception as e:
            print(f"⚠️ Không thể ghi log lỗi ETL: {e}")
    
    def get_last_extract_time(self, table_name):
        """Lấy thời gian extract cuối cùng cho bảng"""
        try:
            result = self.dwh_engine.execute(text("""
                SELECT last_extract_time FROM cdc_tracking 
                WHERE table_name = :table_name
            """), {'table_name': table_name})
            
            row = result.fetchone()
            return row[0] if row else datetime(1970, 1, 1)
        except Exception as e:
            print(f"⚠️ Không thể lấy thời gian extract cuối: {e}")
            return datetime(1970, 1, 1)
    
    def update_cdc_tracking(self, table_name, last_extract_time, records_processed):
        """Cập nhật thông tin CDC tracking"""
        try:
            self.dwh_engine.execute(text("""
                UPDATE cdc_tracking 
                SET last_extract_time = :last_extract_time, 
                    records_processed = :records_processed,
                    updated_at = CURRENT_TIMESTAMP
                WHERE table_name = :table_name
            """), {
                'last_extract_time': last_extract_time,
                'records_processed': records_processed,
                'table_name': table_name
            })
        except Exception as e:
            print(f"⚠️ Không thể cập nhật CDC tracking: {e}")
    
    def extract_dim_customer(self):
        """Extract dữ liệu khách hàng từ OLTP"""
        print("👥 Extract dữ liệu khách hàng...")
        
        try:
            # Lấy thời gian extract cuối
            last_extract = self.get_last_extract_time('users')
            
            # Query dữ liệu mới hoặc thay đổi
            query = """
                SELECT u.id, u.username, u.email, u.first_name, u.last_name,
                       u.city, u.state, u.country, u.updated_at
                FROM users u
                WHERE u.updated_at > :last_extract
                ORDER BY u.id
            """
            
            df = pd.read_sql(query, self.oltp_engine, params={'last_extract': last_extract})
            
            if df.empty:
                print("   ℹ️ Không có dữ liệu mới cho khách hàng")
                return 0
            
            print(f"   📊 Tìm thấy {len(df)} khách hàng mới/cập nhật")
            return df
            
        except Exception as e:
            print(f"   ❌ Lỗi extract khách hàng: {e}")
            raise
    
    def transform_dim_customer(self, df):
        """Transform dữ liệu khách hàng"""
        print("   🔄 Transform dữ liệu khách hàng...")
        
        try:
            # Tạo customer_name từ first_name và last_name
            df['customer_name'] = df['first_name'] + ' ' + df['last_name']
            
            # Phân vùng địa lý
            df['region'] = df['state'].apply(lambda x: x if pd.notna(x) else 'Không xác định')
            
            # Phân khúc khách hàng (giả lập)
            df['customer_segment'] = 'Regular'
            
            # Xử lý email null
            df['email'] = df['email'].fillna('N/A')
            
            # Xử lý city null
            df['city'] = df['city'].fillna('Không xác định')
            
            return df
            
        except Exception as e:
            print(f"   ❌ Lỗi transform khách hàng: {e}")
            raise
    
    def load_dim_customer(self, df):
        """Load dữ liệu khách hàng vào DWH"""
        print("   💾 Load dữ liệu khách hàng...")
        
        try:
            records_inserted = 0
            
            for _, row in df.iterrows():
                # Kiểm tra xem customer đã tồn tại chưa
                existing = self.dwh_engine.execute(text("""
                    SELECT customer_key FROM dim_customer 
                    WHERE customer_id = :customer_id AND current_flag = TRUE
                """), {'customer_id': row['id']}).fetchone()
                
                if existing:
                    # Cập nhật bản ghi cũ
                    self.dwh_engine.execute(text("""
                        UPDATE dim_customer 
                        SET current_flag = FALSE, valid_to = :valid_to
                        WHERE customer_key = :customer_key
                    """), {
                        'valid_to': row['updated_at'],
                        'customer_key': existing[0]
                    })
                
                # Thêm bản ghi mới
                self.dwh_engine.execute(text("""
                    INSERT INTO dim_customer (
                        customer_id, customer_name, email, city, state, country,
                        region, customer_segment, valid_from, valid_to, current_flag
                    ) VALUES (
                        :customer_id, :customer_name, :email, :city, :state, :country,
                        :region, :customer_segment, :valid_from, :valid_to, :current_flag
                    )
                """), {
                    'customer_id': row['id'],
                    'customer_name': row['customer_name'],
                    'email': row['email'],
                    'city': row['city'],
                    'state': row['state'],
                    'country': row['country'],
                    'region': row['region'],
                    'customer_segment': row['customer_segment'],
                    'valid_from': row['updated_at'],
                    'valid_to': '9999-12-31 23:59:59',
                    'current_flag': True
                })
                
                records_inserted += 1
            
            print(f"   ✅ Đã load {records_inserted} khách hàng")
            return records_inserted
            
        except Exception as e:
            print(f"   ❌ Lỗi load khách hàng: {e}")
            raise
    
    def extract_dim_product(self):
        """Extract dữ liệu sản phẩm từ OLTP"""
        print("📦 Extract dữ liệu sản phẩm...")
        
        try:
            last_extract = self.get_last_extract_time('products')
            
            query = """
                SELECT p.id, p.name, p.description, p.price, p.updated_at,
                       c.name as category_name, b.name as brand_name
                FROM products p
                LEFT JOIN categories c ON p.category_id = c.id
                LEFT JOIN brands b ON p.brand_id = b.id
                WHERE p.updated_at > :last_extract
                ORDER BY p.id
            """
            
            df = pd.read_sql(query, self.oltp_engine, params={'last_extract': last_extract})
            
            if df.empty:
                print("   ℹ️ Không có dữ liệu mới cho sản phẩm")
                return 0
            
            print(f"   📊 Tìm thấy {len(df)} sản phẩm mới/cập nhật")
            return df
            
        except Exception as e:
            print(f"   ❌ Lỗi extract sản phẩm: {e}")
            raise
    
    def transform_dim_product(self, df):
        """Transform dữ liệu sản phẩm"""
        print("   🔄 Transform dữ liệu sản phẩm...")
        
        try:
            # Xử lý description null
            df['product_description'] = df['description'].fillna('Không có mô tả')
            
            # Xử lý category_name null
            df['category_name'] = df['category_name'].fillna('Không phân loại')
            
            # Xử lý brand_name null
            df['brand_name'] = df['brand_name'].fillna('Không có thương hiệu')
            
            # Phân loại giá
            def get_price_range(price):
                if price < 100000:
                    return 'low'
                elif price < 1000000:
                    return 'medium'
                else:
                    return 'high'
            
            df['price_range'] = df['price'].apply(get_price_range)
            
            return df
            
        except Exception as e:
            print(f"   ❌ Lỗi transform sản phẩm: {e}")
            raise
    
    def load_dim_product(self, df):
        """Load dữ liệu sản phẩm vào DWH"""
        print("   💾 Load dữ liệu sản phẩm...")
        
        try:
            records_inserted = 0
            
            for _, row in df.iterrows():
                # Kiểm tra xem product đã tồn tại chưa
                existing = self.dwh_engine.execute(text("""
                    SELECT product_key FROM dim_product 
                    WHERE product_id = :product_id AND current_flag = TRUE
                """), {'product_id': row['id']}).fetchone()
                
                if existing:
                    # Cập nhật bản ghi cũ
                    self.dwh_engine.execute(text("""
                        UPDATE dim_product 
                        SET current_flag = FALSE, valid_to = :valid_to
                        WHERE product_key = :product_key
                    """), {
                        'valid_to': row['updated_at'],
                        'product_key': existing[0]
                    })
                
                # Thêm bản ghi mới
                self.dwh_engine.execute(text("""
                    INSERT INTO dim_product (
                        product_id, product_name, product_description, category_name,
                        brand_name, price_range, valid_from, valid_to, current_flag
                    ) VALUES (
                        :product_id, :product_name, :product_description, :category_name,
                        :brand_name, :price_range, :valid_from, :valid_to, :current_flag
                    )
                """), {
                    'product_id': row['id'],
                    'product_name': row['name'],
                    'product_description': row['product_description'],
                    'category_name': row['category_name'],
                    'brand_name': row['brand_name'],
                    'price_range': row['price_range'],
                    'valid_from': row['updated_at'],
                    'valid_to': '9999-12-31 23:59:59',
                    'current_flag': True
                })
                
                records_inserted += 1
            
            print(f"   ✅ Đã load {records_inserted} sản phẩm")
            return records_inserted
            
        except Exception as e:
            print(f"   ❌ Lỗi load sản phẩm: {e}")
            raise
    
    def extract_fact_sales(self):
        """Extract dữ liệu bán hàng từ OLTP"""
        print("🛒 Extract dữ liệu bán hàng...")
        
        try:
            last_extract = self.get_last_extract_time('orders')
            
            query = """
                SELECT o.id as order_id, o.order_date, o.total_amount, o.status,
                       oi.product_id, oi.quantity, oi.price_per_unit, oi.total_price,
                       o.user_id, o.updated_at
                FROM orders o
                JOIN order_items oi ON o.id = oi.order_id
                WHERE o.updated_at > :last_extract
                ORDER BY o.id, oi.id
            """
            
            df = pd.read_sql(query, self.oltp_engine, params={'last_extract': last_extract})
            
            if df.empty:
                print("   ℹ️ Không có dữ liệu mới cho bán hàng")
                return 0
            
            print(f"   📊 Tìm thấy {len(df)} giao dịch bán hàng mới/cập nhật")
            return df
            
        except Exception as e:
            print(f"   ❌ Lỗi extract bán hàng: {e}")
            raise
    
    def transform_fact_sales(self, df):
        """Transform dữ liệu bán hàng"""
        print("   🔄 Transform dữ liệu bán hàng...")
        
        try:
            # Tạo date_key từ order_date
            df['date_key'] = df['order_date'].dt.strftime('%Y%m%d').astype(int)
            
            # Tính toán net_amount
            df['net_amount'] = df['total_price']
            df['discount_amount'] = 0
            df['shipping_cost'] = 0
            
            # Thêm thông tin ETL
            df['etl_run_id'] = self.run_id
            df['source_system'] = 'OLTP'
            
            return df
            
        except Exception as e:
            print(f"   ❌ Lỗi transform bán hàng: {e}")
            raise
    
    def load_fact_sales(self, df):
        """Load dữ liệu bán hàng vào DWH"""
        print("   💾 Load dữ liệu bán hàng...")
        
        try:
            records_inserted = 0
            
            for _, row in df.iterrows():
                # Lấy customer_key
                customer_result = self.dwh_engine.execute(text("""
                    SELECT customer_key FROM dim_customer 
                    WHERE customer_id = :customer_id AND current_flag = TRUE
                """), {'customer_id': row['user_id']}).fetchone()
                
                if not customer_result:
                    print(f"   ⚠️ Không tìm thấy customer_key cho user_id {row['user_id']}")
                    continue
                
                customer_key = customer_result[0]
                
                # Lấy product_key
                product_result = self.dwh_engine.execute(text("""
                    SELECT product_key FROM dim_product 
                    WHERE product_id = :product_id AND current_flag = TRUE
                """), {'product_id': row['product_id']}).fetchone()
                
                if not product_result:
                    print(f"   ⚠️ Không tìm thấy product_key cho product_id {row['product_id']}")
                    continue
                
                product_key = product_result[0]
                
                # Kiểm tra xem fact đã tồn tại chưa
                existing = self.dwh_engine.execute(text("""
                    SELECT id FROM fact_sales 
                    WHERE order_id = :order_id AND product_key = :product_key
                """), {
                    'order_id': row['order_id'],
                    'product_key': product_key
                }).fetchone()
                
                if existing:
                    # Cập nhật bản ghi cũ
                    self.dwh_engine.execute(text("""
                        UPDATE fact_sales 
                        SET quantity_sold = :quantity, price_per_unit = :price_per_unit,
                            total_amount = :total_amount, net_amount = :net_amount,
                            order_status = :status, etl_run_id = :etl_run_id
                        WHERE id = :id
                    """), {
                        'quantity': row['quantity'],
                        'price_per_unit': row['price_per_unit'],
                        'total_amount': row['total_price'],
                        'net_amount': row['net_amount'],
                        'status': row['status'],
                        'etl_run_id': self.run_id,
                        'id': existing[0]
                    })
                else:
                    # Thêm bản ghi mới
                    self.dwh_engine.execute(text("""
                        INSERT INTO fact_sales (
                            order_id, order_date_key, customer_key, product_key,
                            quantity_sold, price_per_unit, total_amount, net_amount,
                            order_status, etl_run_id, source_system
                        ) VALUES (
                            :order_id, :date_key, :customer_key, :product_key,
                            :quantity, :price_per_unit, :total_amount, :net_amount,
                            :status, :etl_run_id, :source_system
                        )
                    """), {
                        'order_id': row['order_id'],
                        'date_key': row['date_key'],
                        'customer_key': customer_key,
                        'product_key': product_key,
                        'quantity': row['quantity'],
                        'price_per_unit': row['price_per_unit'],
                        'total_amount': row['total_price'],
                        'net_amount': row['net_amount'],
                        'status': row['status'],
                        'etl_run_id': self.run_id,
                        'source_system': row['source_system']
                    })
                
                records_inserted += 1
            
            print(f"   ✅ Đã load {records_inserted} giao dịch bán hàng")
            return records_inserted
            
        except Exception as e:
            print(f"   ❌ Lỗi load bán hàng: {e}")
            raise
    
    def run_pipeline(self):
        """Chạy toàn bộ ETL pipeline"""
        print("🚀 Bắt đầu ETL Pipeline...")
        print(f"📋 Run ID: {self.run_id}")
        
        try:
            # 1. Extract, Transform, Load dim_customer
            print("\n" + "="*50)
            self.log_etl_start('users')
            
            df_customer = self.extract_dim_customer()
            if isinstance(df_customer, pd.DataFrame) and not df_customer.empty:
                df_customer = self.transform_dim_customer(df_customer)
                records_inserted = self.load_dim_customer(df_customer)
                self.log_etl_complete('users', len(df_customer), records_inserted)
                
                # Cập nhật CDC tracking
                if not df_customer.empty:
                    max_updated = df_customer['updated_at'].max()
                    self.update_cdc_tracking('users', max_updated, len(df_customer))
            
            # 2. Extract, Transform, Load dim_product
            print("\n" + "="*50)
            self.log_etl_start('products')
            
            df_product = self.extract_dim_product()
            if isinstance(df_product, pd.DataFrame) and not df_product.empty:
                df_product = self.transform_dim_product(df_product)
                records_inserted = self.load_dim_product(df_product)
                self.log_etl_complete('products', len(df_product), records_inserted)
                
                # Cập nhật CDC tracking
                if not df_product.empty:
                    max_updated = df_product['updated_at'].max()
                    self.update_cdc_tracking('products', max_updated, len(df_product))
            
            # 3. Extract, Transform, Load fact_sales
            print("\n" + "="*50)
            self.log_etl_start('orders')
            
            df_sales = self.extract_fact_sales()
            if isinstance(df_sales, pd.DataFrame) and not df_sales.empty:
                df_sales = self.transform_fact_sales(df_sales)
                records_inserted = self.load_fact_sales(df_sales)
                self.log_etl_complete('orders', len(df_sales), records_inserted)
                
                # Cập nhật CDC tracking
                if not df_sales.empty:
                    max_updated = df_sales['updated_at'].max()
                    self.update_cdc_tracking('orders', max_updated, len(df_sales))
            
            print("\n" + "="*50)
            print("✅ ETL Pipeline hoàn thành thành công!")
            print(f"⏱️ Thời gian thực hiện: {datetime.now() - self.start_time}")
            
        except Exception as e:
            print(f"\n❌ ETL Pipeline thất bại: {e}")
            raise
        finally:
            self.oltp_engine.dispose()
            self.dwh_engine.dispose()

if __name__ == "__main__":
    pipeline = ETLPipeline()
    pipeline.run_pipeline()

