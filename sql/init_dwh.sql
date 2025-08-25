-- Database: gemini_store_dwh
-- Data Warehouse sử dụng Star Schema

-- Tạo bảng dim_date (dimension thời gian)
CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,  -- Format: YYYYMMDD
    full_date DATE NOT NULL,
    day_of_week VARCHAR(20) NOT NULL,
    day_of_month INTEGER NOT NULL,
    day_of_year INTEGER NOT NULL,
    week_of_year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    quarter INTEGER NOT NULL,
    quarter_name VARCHAR(10) NOT NULL,
    year INTEGER NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    is_holiday BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tạo bảng dim_customer (dimension khách hàng)
CREATE TABLE dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL,  -- ID từ hệ thống nguồn
    customer_name VARCHAR(100) NOT NULL,
    email VARCHAR(100),
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100),
    region VARCHAR(50),  -- Phân vùng địa lý
    customer_segment VARCHAR(50),  -- Phân khúc khách hàng
    is_active BOOLEAN DEFAULT TRUE,
    valid_from TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    valid_to TIMESTAMP DEFAULT '9999-12-31 23:59:59',
    current_flag BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tạo bảng dim_product (dimension sản phẩm)
CREATE TABLE dim_product (
    product_key SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL,  -- ID từ hệ thống nguồn
    product_name VARCHAR(200) NOT NULL,
    product_description TEXT,
    category_name VARCHAR(100),
    brand_name VARCHAR(100),
    price_range VARCHAR(20),  -- low, medium, high
    is_active BOOLEAN DEFAULT TRUE,
    valid_from TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    valid_to TIMESTAMP DEFAULT '9999-12-31 23:59:59',
    current_flag BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tạo bảng fact_sales (bảng fact trung tâm)
CREATE TABLE fact_sales (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL,
    order_date_key INTEGER REFERENCES dim_date(date_key),
    customer_key INTEGER REFERENCES dim_customer(customer_key),
    product_key INTEGER REFERENCES dim_product(product_key),
    quantity_sold INTEGER NOT NULL,
    price_per_unit DECIMAL(10,2) NOT NULL,
    total_amount DECIMAL(12,2) NOT NULL,
    discount_amount DECIMAL(10,2) DEFAULT 0,
    shipping_cost DECIMAL(10,2) DEFAULT 0,
    net_amount DECIMAL(12,2) NOT NULL,  -- total_amount - discount + shipping
    order_status VARCHAR(20),
    source_system VARCHAR(50) DEFAULT 'OLTP',
    etl_run_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tạo bảng etl_log để theo dõi quá trình ETL
CREATE TABLE etl_log (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(50) UNIQUE NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    status VARCHAR(20) DEFAULT 'running',
    source_table VARCHAR(100),
    records_processed INTEGER DEFAULT 0,
    records_inserted INTEGER DEFAULT 0,
    records_updated INTEGER DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tạo bảng cdc_tracking để theo dõi thay đổi dữ liệu
CREATE TABLE cdc_tracking (
    id SERIAL PRIMARY KEY,
    table_name VARCHAR(100) NOT NULL,
    last_extract_time TIMESTAMP NOT NULL,
    last_extract_id INTEGER,
    records_processed INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tạo indexes để tối ưu hiệu suất truy vấn
CREATE INDEX idx_fact_sales_date ON fact_sales(order_date_key);
CREATE INDEX idx_fact_sales_customer ON fact_sales(customer_key);
CREATE INDEX idx_fact_sales_product ON fact_sales(product_key);
CREATE INDEX idx_fact_sales_order ON fact_sales(order_id);
CREATE INDEX idx_dim_customer_id ON dim_customer(customer_id);
CREATE INDEX idx_dim_product_id ON dim_product(product_id);
CREATE INDEX idx_dim_date_full ON dim_date(full_date);

-- Tạo trigger để tự động cập nhật updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_cdc_tracking_updated_at BEFORE UPDATE ON cdc_tracking
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Khởi tạo dữ liệu cho dim_date (3 năm gần nhất)
INSERT INTO dim_date (date_key, full_date, day_of_week, day_of_month, day_of_year, 
                     week_of_year, month, month_name, quarter, quarter_name, year, is_weekend)
SELECT 
    CAST(TO_CHAR(date_series, 'YYYYMMDD') AS INTEGER) as date_key,
    date_series as full_date,
    TO_CHAR(date_series, 'Day') as day_of_week,
    EXTRACT(DAY FROM date_series) as day_of_month,
    EXTRACT(DOY FROM date_series) as day_of_year,
    EXTRACT(WEEK FROM date_series) as week_of_year,
    EXTRACT(MONTH FROM date_series) as month,
    TO_CHAR(date_series, 'Month') as month_name,
    EXTRACT(QUARTER FROM date_series) as quarter,
    'Q' || EXTRACT(QUARTER FROM date_series) as quarter_name,
    EXTRACT(YEAR FROM date_series) as year,
    EXTRACT(DOW FROM date_series) IN (0, 6) as is_weekend
FROM generate_series(
    CURRENT_DATE - INTERVAL '3 years',
    CURRENT_DATE + INTERVAL '1 year',
    INTERVAL '1 day'
) as date_series;

-- Khởi tạo cdc_tracking
INSERT INTO cdc_tracking (table_name, last_extract_time, last_extract_id, records_processed)
VALUES 
    ('users', '1970-01-01 00:00:00', 0, 0),
    ('products', '1970-01-01 00:00:00', 0, 0),
    ('orders', '1970-01-01 00:00:00', 0, 0),
    ('order_items', '1970-01-01 00:00:00', 0, 0);

