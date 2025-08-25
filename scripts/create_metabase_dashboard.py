"""
Script tạo dashboard Metabase cho Data Warehouse Gemini Store
Sử dụng Metabase API để tạo các câu hỏi và dashboard
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import json
import time
from datetime import datetime

class MetabaseDashboardCreator:
    def __init__(self):
        self.base_url = "http://localhost:3000"
        self.api_url = f"{self.base_url}/api"
        self.session = requests.Session()
        self.session_id = None
        self.database_id = None
        
    def login(self, email, password):
        """Đăng nhập vào Metabase"""
        print("🔐 Đăng nhập vào Metabase...")
        
        try:
            response = self.session.post(f"{self.base_url}/api/session", json={
                "username": email,
                "password": password
            })
            
            if response.status_code == 200:
                self.session_id = response.json().get("id")
                print("✅ Đăng nhập thành công!")
                return True
            else:
                print(f"❌ Đăng nhập thất bại: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Lỗi đăng nhập: {e}")
            return False
    
    def get_databases(self):
        """Lấy danh sách database"""
        print("📊 Lấy danh sách database...")
        
        try:
            response = self.session.get(f"{self.api_url}/database")
            
            if response.status_code == 200:
                databases = response.json()
                for db in databases:
                    if db.get("name") == "gemini_store_dwh":
                        self.database_id = db.get("id")
                        print(f"✅ Tìm thấy database DWH: {self.database_id}")
                        return True
                
                print("❌ Không tìm thấy database gemini_store_dwh")
                return False
            else:
                print(f"❌ Không thể lấy danh sách database: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Lỗi lấy database: {e}")
            return False
    
    def create_question(self, name, description, query, visualization_type="table"):
        """Tạo câu hỏi trong Metabase"""
        print(f"📝 Tạo câu hỏi: {name}")
        
        try:
            question_data = {
                "name": name,
                "description": description,
                "type": "native",
                "native": {
                    "query": query
                },
                "visualization_settings": {},
                "display": visualization_type,
                "database_id": self.database_id
            }
            
            response = self.session.post(f"{self.api_url}/card", json=question_data)
            
            if response.status_code == 200:
                question_id = response.json().get("id")
                print(f"   ✅ Tạo thành công với ID: {question_id}")
                return question_id
            else:
                print(f"   ❌ Lỗi tạo câu hỏi: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"   ❌ Lỗi: {e}")
            return None
    
    def create_dashboard(self, name, description, question_ids):
        """Tạo dashboard"""
        print(f"📊 Tạo dashboard: {name}")
        
        try:
            dashboard_data = {
                "name": name,
                "description": description,
                "parameters": [],
                "collection_id": None
            }
            
            response = self.session.post(f"{self.api_url}/dashboard", json=dashboard_data)
            
            if response.status_code == 200:
                dashboard_id = response.json().get("id")
                print(f"   ✅ Tạo dashboard thành công với ID: {dashboard_id}")
                
                # Thêm các câu hỏi vào dashboard
                self.add_cards_to_dashboard(dashboard_id, question_ids)
                
                return dashboard_id
            else:
                print(f"   ❌ Lỗi tạo dashboard: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"   ❌ Lỗi: {e}")
            return None
    
    def add_cards_to_dashboard(self, dashboard_id, question_ids):
        """Thêm các câu hỏi vào dashboard"""
        print(f"   🔗 Thêm {len(question_ids)} câu hỏi vào dashboard...")
        
        try:
            # Lấy thông tin dashboard hiện tại
            response = self.session.get(f"{self.api_url}/dashboard/{dashboard_id}")
            
            if response.status_code == 200:
                dashboard = response.json()
                
                # Tạo layout cho các câu hỏi
                cards = []
                for i, question_id in enumerate(question_ids):
                    card = {
                        "id": question_id,
                        "card_id": question_id,
                        "row": i // 2,  # 2 cột
                        "col": (i % 2) * 6,  # Mỗi câu hỏi chiếm 6 cột
                        "sizeX": 6,
                        "sizeY": 4
                    }
                    cards.append(card)
                
                # Cập nhật dashboard
                update_data = {
                    "cards": cards,
                    "parameters": dashboard.get("parameters", [])
                }
                
                response = self.session.put(f"{self.api_url}/dashboard/{dashboard_id}/cards", json=update_data)
                
                if response.status_code == 200:
                    print(f"   ✅ Đã thêm {len(question_ids)} câu hỏi vào dashboard")
                else:
                    print(f"   ❌ Lỗi cập nhật dashboard: {response.status_code}")
                    
        except Exception as e:
            print(f"   ❌ Lỗi thêm câu hỏi: {e}")
    
    def create_all_questions(self):
        """Tạo tất cả các câu hỏi cần thiết"""
        print("\n📝 Tạo các câu hỏi phân tích...")
        
        questions = [
            {
                "name": "Tổng doanh thu theo tháng",
                "description": "Biểu đồ doanh thu theo tháng trong năm",
                "query": """
                    SELECT 
                        d.year,
                        d.month,
                        d.month_name,
                        SUM(f.total_amount) as total_revenue,
                        COUNT(DISTINCT f.order_id) as total_orders
                    FROM fact_sales f
                    JOIN dim_date d ON f.order_date_key = d.date_key
                    GROUP BY d.year, d.month, d.month_name
                    ORDER BY d.year DESC, d.month DESC
                """,
                "visualization": "line"
            },
            {
                "name": "Top 10 sản phẩm bán chạy nhất",
                "description": "Danh sách 10 sản phẩm có số lượng bán cao nhất",
                "query": """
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
                    LIMIT 10
                """,
                "visualization": "table"
            },
            {
                "name": "Top 10 khách hàng mua nhiều nhất",
                "description": "Danh sách 10 khách hàng có tổng chi tiêu cao nhất",
                "query": """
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
                    LIMIT 10
                """,
                "visualization": "table"
            },
            {
                "name": "Doanh thu theo thành phố",
                "description": "Biểu đồ doanh thu theo từng thành phố",
                "query": """
                    SELECT 
                        c.city,
                        c.state,
                        COUNT(DISTINCT f.order_id) as total_orders,
                        SUM(f.total_amount) as total_revenue
                    FROM fact_sales f
                    JOIN dim_customer c ON f.customer_key = c.customer_key
                    GROUP BY c.city, c.state
                    ORDER BY total_revenue DESC
                    LIMIT 15
                """,
                "visualization": "bar"
            },
            {
                "name": "Doanh thu theo danh mục sản phẩm",
                "description": "Biểu đồ tròn doanh thu theo danh mục",
                "query": """
                    SELECT 
                        p.category_name,
                        SUM(f.total_amount) as total_revenue,
                        COUNT(DISTINCT f.order_id) as total_orders
                    FROM fact_sales f
                    JOIN dim_product p ON f.product_key = p.product_key
                    GROUP BY p.category_name
                    ORDER BY total_revenue DESC
                """,
                "visualization": "pie"
            },
            {
                "name": "Tăng trưởng doanh thu theo quý",
                "description": "So sánh doanh thu giữa các quý",
                "query": """
                    SELECT 
                        d.year,
                        d.quarter,
                        d.quarter_name,
                        SUM(f.total_amount) as total_revenue,
                        COUNT(DISTINCT f.order_id) as total_orders
                    FROM fact_sales f
                    JOIN dim_date d ON f.order_date_key = d.date_key
                    GROUP BY d.year, d.quarter, d.quarter_name
                    ORDER BY d.year DESC, d.quarter DESC
                """,
                "visualization": "bar"
            }
        ]
        
        question_ids = []
        
        for question in questions:
            question_id = self.create_question(
                question["name"],
                question["description"],
                question["query"],
                question["visualization"]
            )
            
            if question_id:
                question_ids.append(question_id)
            
            time.sleep(1)  # Tránh spam API
        
        return question_ids
    
    def run(self):
        """Chạy toàn bộ quá trình tạo dashboard"""
        print("🚀 Tạo Dashboard Metabase cho Data Warehouse Gemini Store")
        print("=" * 70)
        
        # Đăng nhập
        if not self.login("admin@example.com", "admin123"):
            print("\n❌ Không thể đăng nhập. Hãy:")
            print("   1. Đảm bảo Metabase đang chạy: docker-compose up -d")
            print("   2. Truy cập http://localhost:3000 để thiết lập tài khoản admin")
            print("   3. Cập nhật email/password trong script này")
            return
        
        # Lấy database
        if not self.get_databases():
            print("\n❌ Không thể kết nối database DWH")
            return
        
        # Tạo các câu hỏi
        question_ids = self.create_all_questions()
        
        if not question_ids:
            print("\n❌ Không thể tạo câu hỏi")
            return
        
        # Tạo dashboard chính
        print(f"\n📊 Tạo dashboard chính...")
        dashboard_id = self.create_dashboard(
            "Gemini Store - Dashboard Phân tích Doanh thu",
            "Dashboard tổng quan về hoạt động kinh doanh của Gemini Store",
            question_ids
        )
        
        if dashboard_id:
            print(f"\n🎉 Hoàn thành tạo dashboard!")
            print(f"📱 Truy cập dashboard: http://localhost:3000/dashboard/{dashboard_id}")
            print(f"🏠 Trang chủ Metabase: http://localhost:3000")
        else:
            print("\n❌ Không thể tạo dashboard")

if __name__ == "__main__":
    creator = MetabaseDashboardCreator()
    creator.run()

