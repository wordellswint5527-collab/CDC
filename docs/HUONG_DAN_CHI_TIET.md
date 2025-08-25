# Hướng dẫn chi tiết - Data Warehouse Gemini Store

## 🎯 Mục tiêu dự án
Xây dựng một hệ thống Data Warehouse hoàn chỉnh để phân tích doanh thu cho cửa hàng E-commerce Gemini Store, giúp đội ngũ kinh doanh có thể dễ dàng phân tích tình hình hoạt động mà không ảnh hưởng đến hệ thống chính.

## 🏗️ Kiến trúc hệ thống

### 1. Nguồn dữ liệu (Source)
- **Database**: `gemini_store_oltp` (PostgreSQL)
- **Port**: 5432
- **Mô tả**: Mô phỏng hệ thống nguồn với các bảng:
  - `users`: Thông tin khách hàng
  - `categories`: Danh mục sản phẩm
  - `brands`: Thương hiệu
  - `products`: Sản phẩm
  - `orders`: Đơn hàng
  - `order_items`: Chi tiết đơn hàng

### 2. Data Warehouse
- **Database**: `gemini_store_dwh` (PostgreSQL)
- **Port**: 5433
- **Mô hình**: Star Schema với:
  - **Fact Table**: `fact_sales` (doanh số bán hàng)
  - **Dimension Tables**:
    - `dim_customer`: Thông tin khách hàng
    - `dim_product`: Thông tin sản phẩm
    - `dim_date`: Thông tin thời gian

### 3. BI Tool
- **Metabase**: Port 3000
- **Mục đích**: Trực quan hóa dữ liệu và tạo báo cáo

## 🚀 Hướng dẫn triển khai

### Bước 1: Khởi động hệ thống
```bash
# Khởi động tất cả services
docker-compose up -d

# Kiểm tra trạng thái
docker-compose ps
```

### Bước 2: Thiết lập môi trường Python
```bash
# Cài đặt dependencies
pip install -r requirements.txt

# Kiểm tra kết nối database
python config/database_config.py
```

### Bước 3: Thiết lập database
```bash
# Kiểm tra và thiết lập database
python scripts/setup_database.py
```

### Bước 4: Tạo dữ liệu mẫu
```bash
# Tạo dữ liệu giả lập cho OLTP
python scripts/generate_mock_data.py
```

### Bước 5: Chạy ETL Pipeline
```bash
# Chạy pipeline chuyển dữ liệu từ OLTP sang DWH
python scripts/etl_pipeline.py
```

### Bước 6: Thiết lập Metabase
1. Truy cập http://localhost:3000
2. Thiết lập tài khoản admin
3. Kết nối database `gemini_store_dwh`
4. Chạy script tạo dashboard:
```bash
python scripts/create_metabase_dashboard.py
```

## 📊 Các câu hỏi kinh doanh được trả lời

### 1. Tổng doanh thu theo tháng, quý, năm
- **Query**: Phân tích doanh thu theo thời gian
- **Visualization**: Biểu đồ đường
- **Insight**: Theo dõi xu hướng tăng trưởng

### 2. Top 10 sản phẩm bán chạy nhất
- **Query**: Sắp xếp theo số lượng bán
- **Visualization**: Bảng dữ liệu
- **Insight**: Xác định sản phẩm hot

### 3. Khách hàng mua sắm nhiều nhất
- **Query**: Sắp xếp theo tổng chi tiêu
- **Visualization**: Bảng dữ liệu
- **Insight**: Xác định khách hàng VIP

### 4. Doanh thu theo thành phố/khu vực
- **Query**: Nhóm theo địa lý
- **Visualization**: Biểu đồ cột
- **Insight**: Phân tích thị trường

### 5. Doanh thu theo danh mục sản phẩm
- **Query**: Nhóm theo category
- **Visualization**: Biểu đồ tròn
- **Insight**: Cân bằng danh mục

## 🔄 ETL Pipeline

### Quy trình ETL
1. **Extract**: Trích xuất dữ liệu từ OLTP
2. **Transform**: Biến đổi và làm sạch dữ liệu
3. **Load**: Tải dữ liệu vào DWH

### CDC (Change Data Capture)
- Sử dụng timestamp-based CDC
- Chỉ xử lý dữ liệu thay đổi
- Theo dõi qua bảng `cdc_tracking`

### Logging và Monitoring
- Bảng `etl_log` ghi lại quá trình ETL
- Theo dõi số lượng bản ghi xử lý
- Ghi log lỗi nếu có

## 📈 Dashboard Metabase

### Cấu trúc Dashboard
- **6 câu hỏi chính** trả lời các vấn đề kinh doanh
- **Layout 2 cột** để dễ theo dõi
- **Tự động cập nhật** khi có dữ liệu mới

### Truy cập Dashboard
- **URL**: http://localhost:3000
- **Database**: gemini_store_dwh
- **Port**: 3000

## 🛠️ Bảo trì và vận hành

### Chạy ETL định kỳ
```bash
# Chạy thủ công
python scripts/etl_pipeline.py

# Tự động hóa (cron job)
0 2 * * * cd /path/to/project && python scripts/etl_pipeline.py
```

### Kiểm tra trạng thái
```bash
# Kiểm tra database
python scripts/setup_database.py

# Kiểm tra containers
docker-compose ps
docker-compose logs [service_name]
```

### Backup và Restore
```bash
# Backup OLTP
docker exec gemini-store-oltp pg_dump -U postgres gemini_store_oltp > backup_oltp.sql

# Backup DWH
docker exec gemini-store-dwh pg_dump -U postgres gemini_store_dwh > backup_dwh.sql
```

## 🔍 Troubleshooting

### Lỗi kết nối database
- Kiểm tra Docker containers đang chạy
- Kiểm tra ports không bị conflict
- Kiểm tra credentials trong config

### Lỗi ETL
- Kiểm tra log trong bảng `etl_log`
- Kiểm tra kết nối database
- Kiểm tra quyền truy cập

### Lỗi Metabase
- Kiểm tra container Metabase đang chạy
- Kiểm tra kết nối database DWH
- Restart container nếu cần

## 📚 Tài liệu tham khảo

### Kiến trúc Data Warehouse
- Kimball Methodology
- Star Schema Design
- ETL Best Practices

### Công nghệ sử dụng
- PostgreSQL Documentation
- SQLAlchemy Documentation
- Metabase Documentation
- Docker Documentation

## 🎉 Kết luận

Dự án Data Warehouse Gemini Store cung cấp một giải pháp hoàn chỉnh để:
- Tách biệt dữ liệu phân tích khỏi hệ thống giao dịch
- Cung cấp insights kinh doanh nhanh chóng
- Hỗ trợ ra quyết định dựa trên dữ liệu
- Mở rộng và bảo trì dễ dàng

Hệ thống được thiết kế để có thể mở rộng và tích hợp với các công cụ khác trong tương lai.

