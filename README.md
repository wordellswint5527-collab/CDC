# Data Warehouse Phân tích Doanh thu - Gemini Store

## Tổng quan dự án
Dự án xây dựng Data Warehouse để phân tích doanh thu cho cửa hàng E-commerce Gemini Store, giúp đội ngũ kinh doanh phân tích tình hình hoạt động mà không ảnh hưởng đến hệ thống chính.

## Kiến trúc hệ thống
- **Source**: PostgreSQL database (gemini_store_oltp) - giả lập hệ thống nguồn
- **Data Warehouse**: PostgreSQL database (gemini_store_dwh) - kho dữ liệu đã xử lý
- **ETL/ELT**: Python scripts với Pandas, SQLAlchemy
- **BI Tool**: Metabase để trực quan hóa dữ liệu

## Mô hình dữ liệu (Star Schema)
- **Fact Table**: fact_sales (doanh số bán hàng)
- **Dimension Tables**: 
  - dim_product (sản phẩm)
  - dim_customer (khách hàng)
  - dim_date (thời gian)

## Các câu hỏi kinh doanh
1. Tổng doanh thu theo tháng, quý, năm
2. Top 10 sản phẩm bán chạy nhất
3. Khách hàng mua sắm nhiều nhất
4. Thành phố/khu vực có doanh thu cao nhất
5. Tỷ lệ tăng trưởng doanh thu so với tháng trước

## Cấu trúc dự án
```
CDC/
├── docker-compose.yml          # Cấu hình PostgreSQL và Metabase
├── scripts/                    # Scripts Python cho ETL
├── sql/                       # SQL scripts cho thiết lập database
├── data/                      # Dữ liệu mẫu và mock data
├── config/                    # Cấu hình kết nối database
└── docs/                      # Tài liệu hướng dẫn
```

## Hướng dẫn chạy dự án
1. Khởi động PostgreSQL và Metabase: `docker-compose up -d`
2. Thiết lập database: `python scripts/setup_database.py`
3. Tạo dữ liệu mẫu: `python scripts/generate_mock_data.py`
4. Chạy ETL pipeline: `python scripts/etl_pipeline.py`
5. Truy cập Metabase: http://localhost:3000

## Yêu cầu hệ thống
- Docker và Docker Compose
- Python 3.8+
- PostgreSQL 13+

