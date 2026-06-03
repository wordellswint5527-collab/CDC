"""
Cấu hình kết nối database cho dự án Data Warehouse Gemini Store
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Cấu hình database OLTP (nguồn)
OLTP_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'gemini_store_oltp',
    'username': 'postgres',
    'password': 'postgres123',
    'schema': 'public'
}

# Cấu hình database DWH (kho dữ liệu)
DWH_CONFIG = {
    'host': 'localhost',
    'port': 5433,
    'database': 'gemini_store_dwh',
    'username': 'postgres',
    'password': 'postgres123',
    'schema': 'public'
}

def get_oltp_connection_string():
    """Tạo connection string cho database OLTP"""
    config = OLTP_CONFIG
    return f"postgresql://{config['username']}:{config['password']}@{config['host']}:{config['port']}/{config['database']}"

def get_dwh_connection_string():
    """Tạo connection string cho database DWH"""
    config = DWH_CONFIG
    return f"postgresql://{config['username']}:{config['password']}@{config['host']}:{config['port']}/{config['database']}"

def get_oltp_engine():
    """Tạo SQLAlchemy engine cho database OLTP"""
    connection_string = get_oltp_connection_string()
    return create_engine(connection_string, echo=False)

def get_dwh_engine():
    """Tạo SQLAlchemy engine cho database DWH"""
    connection_string = get_dwh_connection_string()
    return create_engine(connection_string, echo=False)

def get_oltp_session():
    """Tạo session cho database OLTP"""
    engine = get_oltp_engine()
    Session = sessionmaker(bind=engine)
    return Session()

def get_dwh_session():
    """Tạo session cho database DWH"""
    engine = get_dwh_engine()
    Session = sessionmaker(bind=engine)
    return Session()

# Test connection
if __name__ == "__main__":
    try:
        oltp_engine = get_oltp_engine()
        with oltp_engine.connect():
            pass
        print("✅ Kết nối OLTP thành công!")
        oltp_engine.dispose()

        dwh_engine = get_dwh_engine()
        with dwh_engine.connect():
            pass
        print("✅ Kết nối DWH thành công!")
        dwh_engine.dispose()

    except Exception as e:
        print(f"❌ Lỗi kết nối: {e}")
        print("Hãy đảm bảo Docker containers đang chạy: docker-compose up -d")

