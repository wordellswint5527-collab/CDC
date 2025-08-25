#!/bin/bash

echo "========================================"
echo "    Data Warehouse Gemini Store"
echo "========================================"
echo

echo "[1/6] Khoi dong Docker containers..."
docker-compose up -d
if [ $? -ne 0 ]; then
    echo "❌ Loi khoi dong Docker containers"
    read -p "Nhan Enter de thoat..."
    exit 1
fi
echo "✅ Docker containers da khoi dong"
echo

echo "[2/6] Cho database khoi dong (30 giay)..."
sleep 30
echo "✅ Da cho xong"
echo

echo "[3/6] Kiem tra ket noi database..."
python3 config/database_config.py
if [ $? -ne 0 ]; then
    echo "❌ Loi ket noi database"
    echo "Hay kiem tra Docker containers co dang chay khong"
    read -p "Nhan Enter de thoat..."
    exit 1
fi
echo "✅ Ket noi database thanh cong"
echo

echo "[4/6] Thiet lap database..."
python3 scripts/setup_database.py
if [ $? -ne 0 ]; then
    echo "❌ Loi thiet lap database"
    read -p "Nhan Enter de thoat..."
    exit 1
fi
echo "✅ Thiet lap database thanh cong"
echo

echo "[5/6] Tao du lieu mau..."
python3 scripts/generate_mock_data.py
if [ $? -ne 0 ]; then
    echo "❌ Loi tao du lieu mau"
    read -p "Nhan Enter de thoat..."
    exit 1
fi
echo "✅ Tao du lieu mau thanh cong"
echo

echo "[6/6] Chay ETL pipeline..."
python3 scripts/etl_pipeline.py
if [ $? -ne 0 ]; then
    echo "❌ Loi ETL pipeline"
    read -p "Nhan Enter de thoat..."
    exit 1
fi
echo "✅ ETL pipeline thanh cong"
echo

echo "========================================"
echo "🎉 Du an da san sang!"
echo "========================================"
echo
echo "📊 Truy cap Metabase: http://localhost:3000"
echo "📚 Xem huong dan: docs/HUONG_DAN_CHI_TIET.md"
echo
echo "💡 De tao dashboard tu dong, chay:"
echo "   python3 scripts/create_metabase_dashboard.py"
echo
read -p "Nhan Enter de thoat..."

